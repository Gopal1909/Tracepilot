"""Read-only checks for a normalized freshness alert. No simulator dependency."""
from __future__ import annotations

from collections import deque
from datetime import datetime
import re
import hashlib
import json
import math

TOOLS = ("metrics", "lineage", "runs", "contracts", "changes")
PURPOSE = {
    "metrics": "Compare the monitor with the latest database write.",
    "lineage": "Identify which components can affect this target.",
    "runs": "Locate the transition from normal flow to blocked or empty output.",
    "contracts": "Compare producer fields with consumer requirements at failure time.",
    "changes": "Test versioned settings against the affected batch."
}


def utc(s):
    if not isinstance(s,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:[.]\d{1,6})?(?:Z|[+]00:00)",s):
        raise ValueError("Expected a normalized UTC timestamp")
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Expected a UTC offset")
    return dt.timestamp()


def identifier(s):
    # The synthetic connector only accepts short structural identifiers.
    if (not isinstance(s, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,47}", s)
        or re.search(r"(?i)(secret|password|private_key|sk-|token|AIza|bearer|\d{7})", s)):
        raise ValueError("Unsupported identifier in telemetry. Redact at the connector.")
    return s


def clean_alert(raw):
    utc(raw["at"])
    if raw["comparator"] != ">=" or raw["metric"] != "reported_lag_minutes":
        raise ValueError("This prototype expects a normalized freshness signal.")
    if not all(type(raw[k]) in (int,float) and math.isfinite(raw[k]) and raw[k]>=0
               for k in ("observed","threshold")) or not raw["threshold"]:
        raise ValueError("Invalid lag threshold")
    return dict(at=raw["at"],target=identifier(raw["target"]),metric=raw["metric"],
                observed=raw["observed"],threshold=raw["threshold"],comparator=">=")


def clean_record(r):
    """Allowlist data types. Never use raw errors, tickets or messages as commands."""
    if not re.fullmatch("E-[0-9a-f]{12}",r["id"]):
        raise ValueError("The lab adapter expects opaque telemetry IDs")
    out = dict(id=r["id"],at=r["at"],component=identifier(r["component"]))
    for k in ("downstream","field"):
        if k in r:
            out[k]=identifier(r[k])
    for k in ("rows_in","rows_out","http_status","current_minutes","previous_minutes"):
        if k in r and type(r[k]) is int and 0<=r[k]<10**9:
            out[k]=r[k]
    if r.get("outcome") in ("success","blocked","failed"):
        out["outcome"]=r["outcome"]
    for k in ("received_fields","fields","required","allowed"):
        if k in r and isinstance(r[k],list):
            out[k]=[identifier(v) for v in r[k]]
    for k in ("last_write_utc","latest_observed_write_utc"):
        if k in r:
            utc(r[k])
            out[k]=r[k]
    if re.fullmatch(r"[0-9a-f]{12}", r.get("applied_filter","")):
        out["applied_filter"]=r["applied_filter"]
    if isinstance(r.get("retry_of"), str) and re.fullmatch("E-[0-9a-f]{12}", r["retry_of"]):
        out["retry_of"] = r["retry_of"]
    if "dimensions" in r:
        if any(type(n) is not int or not 0 <= n < 10**9
               for hist in r["dimensions"].values() for n in hist.values()):
            return out
        out["dimensions"]={identifier(field):{identifier(value):count for value,count in hist.items()
                            if type(count) is int and 0<=count<10**9}
                            for field,hist in r["dimensions"].items()}
    return out


def retrieve(read, source, alert, seen):
    raw=read(source)
    if raw["source"]!=source or utc(raw["as_of"])!=utc(alert["at"]):
        raise ValueError("Evidence snapshots disagree on time or source")
    if raw.get("unavailable_after") and utc(raw["unavailable_after"]) < utc(alert["at"]):
        return []
    rows=[]
    for r in raw["records"]:
        if utc(r["at"])>utc(alert["at"]):
            continue
        row=clean_record(r)
        if row["id"] in seen:
            raise ValueError("Ambiguous evidence ID")
        seen.add(row["id"])
        rows.append(row)
    return sorted(rows,key=lambda r:utc(r["at"]))


def paths(edges,target):
    """Return one shortest upstream path per component, even in cyclic graphs."""
    found={target:[]}
    queue=deque([target])
    while queue:
        curr=queue.popleft()
        for edge in edges:
            node=edge["component"]
            if edge.get("downstream")==curr and node not in found:
                found[node]=[edge]+found[curr]
                queue.append(node)
    return found


def ids(*recs):
    return list(dict.fromkeys(r["id"] for r in recs))


def claim(statement,*recs):
    return dict(statement=statement,evidence_ids=ids(*recs))


def alt(hypothesis,assessment,*recs):
    return dict(hypothesis=hypothesis,assessment=assessment,evidence_ids=ids(*recs))


def is_bad(row):
    return (row.get("outcome") in {"blocked","failed"} or row.get("http_status",0)>=400
            or (row.get("rows_in",0)>0 and row.get("rows_out")==0))


def replay(run,good,versions):
    """Count matching rows under two observed allowlists. Never execute SQL or log text."""
    if not good or run.get("outcome")!="success" or run.get("rows_out")!=0:
        return []
    answers = []
    for field, hist in run.get("dimensions", {}).items():
        earlier = good.get("dimensions", {}).get(field)
        if not earlier or not hist or sum(hist.values()) != run.get("rows_in"):
            continue
        if sum(earlier.values()) != good.get("rows_in"):
            continue
        history = [v for v in versions if v["component"] == run["component"]
                   and v.get("field") == field and "allowed" in v]
        rules = []
        for batch in (good, run):
            active = [v for v in history if utc(v["at"]) <= utc(batch["at"])]
            if not active:
                break
            rule = max(active, key=lambda v: utc(v["at"]))
            if any(utc(v["at"]) == utc(rule["at"]) and v["allowed"] != rule["allowed"]
                   for v in active):
                break
            digest = hashlib.sha256(json.dumps(rule["allowed"]).encode()).hexdigest()[:12]
            if digest != batch.get("applied_filter"):
                break
            rules.append(rule)
        if len(rules) != 2:
            continue
        old, new = rules
        matrix = [[sum(n for v,n in batch.items() if v in rule["allowed"])
                   for rule in rules] for batch in (earlier, hist)]
        if matrix[0][0] != good["rows_out"] or matrix[1][1] != run["rows_out"]:
            continue
        same = set(old["allowed"]) == set(new["allowed"])
        mode = "inputs" if same else "filters" if earlier == hist else "joint"
        answers.append((dict(mode=mode, matrix=matrix, field=field, counts=hist,
                             previous_counts=earlier, previous_rows=sum(earlier.values()),
                             rows=sum(hist.values()), previous=old["allowed"], current=new["allowed"],
                             before=matrix[0 if same else 1][0], after=matrix[1][1],
                             at=run["at"], evidence_ids=ids(good,run,old,new)), old, new))
    return answers


def retry_chain(data, target, last):
    runs = data.get("runs", [])
    failed = {r["id"]: r for r in runs if r.get("outcome") == "failed"}
    for row in runs:
        prior = failed.get(row.get("retry_of"))
        if not prior or prior["component"] != row["component"]:
            continue
        if not utc(prior["at"]) < utc(row["at"]) <= last:
            continue
        path = paths([e for e in data.get("lineage", []) if utc(e["at"]) <= utc(prior["at"])],
                     target).get(row["component"])
        if path is not None and row.get("outcome") == "success" and row.get("rows_out", 0) > 0:
            return [claim(f"Update failed at {prior['at'][11:19]} UTC.", prior, *path),
                    claim(f"Linked retry produced {row['rows_out']} rows at {row['at'][11:19]} UTC.",
                          prior, row, *path)]
    return []


def changes_for(contracts,edges,run,runs):
    """Look for an observed breaking producer change on a direct input edge."""
    answers=[]
    if run.get("outcome")!="failed":
        return answers
    when=utc(run["at"])
    for e in edges:
        if e.get("downstream")!=run["component"]:
            continue
        upstream=e["component"]
        required=[c for c in contracts if c["component"]==run["component"] and
                  "required" in c and utc(c["at"])<=when]
        fields=[c for c in contracts if c["component"]==upstream and
                "fields" in c and utc(c["at"])<=when]
        sent=[r for r in runs if r["component"]==upstream and utc(r["at"])==when and
              200<=r.get("http_status",0)<300 and "received_fields" in r]
        if len(fields)<2 or len(sent)!=1 or not required or utc(required[-1]["at"])>utc(fields[-1]["at"]):
            continue
        before,after=fields[-2:]
        if any(utc(c["at"])==utc(required[-1]["at"]) and c["required"]!=required[-1]["required"]
               for c in required):
            continue
        if set(sent[0]["received_fields"]) != set(after["fields"]):
            continue
        removed=(set(required[-1]["required"]) & set(before["fields"])) - set(after["fields"]) - set(sent[-1]["received_fields"])
        if removed and utc(before["at"])<utc(after["at"]):
            answers.append((sorted(removed),[e,required[-1],before,after,sent[-1]]))
    return answers


def verify(alert,data):
    """Recompute a diagnosis using only the supplied evidence. Also used for withdrawals."""
    target=alert["target"]
    end=utc(alert["at"])
    alarm=dict(alert,component=target,id="alert")
    recs={"alert":[alarm], **data}
    observation=claim(f"The monitor reported a {alert['observed']:g}-minute lag.",alarm)
    report=dict(alert=alert,verdict="undetermined",domain="Freshness",severity="unknown",
                finding=observation,root_cause=None,confidence="unresolved",chain=[],
                alternatives=[],missing=[],actions=[],evidence=[])
    experiment=None

    def finish():
        relevant={i for step in [report["finding"],report["root_cause"],*report["chain"],
                                *report["alternatives"]] if step for i in step["evidence_ids"]}
        report["evidence"]=[{"source":src,"record":r} for src,rr in recs.items()
                            for r in rr if r["id"] in relevant]
        if relevant!={x["record"]["id"] for x in report["evidence"]}:
            raise ValueError("A claim lacks retrieved evidence")
        return report,experiment

    direct=[r for r in data.get("metrics",[]) if r["component"]==target and
            utc(r["at"])==end and "last_write_utc" in r]
    if len({r["last_write_utc"] for r in direct})!=1 or utc(direct[0]["last_write_utc"])>end:
        report["missing"]=["Get a consistent direct watermark for the target at alert time."]
        return finish()
    measured=direct[0]
    last=utc(measured["last_write_utc"])
    lag=(end-last)/60
    if lag<alert["threshold"]:
        if alert["observed"]>=alert["threshold"]:
            report.update(chain=retry_chain(data,target,last),verdict="false_alarm",confidence="high",domain="Monitoring",severity="none",
                          finding=claim(f"Direct lag is {lag:g} min, below the {alert['threshold']:g}-minute threshold. The reported lag overstates the delay.",measured,alarm))
        else:
            report["missing"]=["Verify why a below-threshold signal triggered an alert."]
        return finish()
    report.update(verdict="incident",severity="medium" if lag<2*alert["threshold"] else "high",
                  finding=claim(f"Direct lag is {lag:g} min. The last write was at {measured['last_write_utc'][11:16]} UTC.",measured,alarm))
    report["alternatives"].append(alt("A stale monitor alone", "weakened", measured))
    edges=data.get("lineage",[])
    upstream=paths(edges,target)
    runs=[r for r in data.get("runs",[]) if r["component"] in upstream]
    bad=[r for r in runs if last<utc(r["at"])<=end and is_bad(r)]
    if not edges:
        report["missing"].append("Retrieve dependency links for the affected target.")
    if not bad:
        report["missing"].append("Retrieve upstream job outcomes and row counts after the last good write.")
        return finish()
    first=min(utc(r["at"]) for r in bad)
    edges=[e for e in edges if utc(e["at"])<=first]
    upstream=paths(edges,target)
    failing=[r for r in bad if utc(r["at"])==first and r["component"] in upstream]
    # Prefer an upstream failure over its downstream consequences, but do not
    # break ties between independent simultaneous failures by log ordering.
    roots=[r for r in failing if not any(r["component"] in
           [x["downstream"] for x in upstream[a["component"]]] for a in failing if a is not r)]
    if not failing:
        report["missing"]=["Verify the dependency path at the time of failure."]
        return finish()
    if len(roots)!=1:
        report["missing"]=["Separate concurrent failures with per-request dependency traces."]
        return finish()
    run=roots[0]
    node=run["component"]
    path=upstream[node]
    when=run["at"][11:16]
    previous=[r for r in runs if r["component"]==node and utc(r["at"])<=last and
              r.get("outcome")=="success" and r.get("rows_out",0)>0]
    good=previous[-1] if previous else None
    if good and sum(utc(p["at"])==utc(good["at"]) for p in previous)>1:
        good=None
    if any(r["component"]==node and utc(r["at"])>=first and
           (r.get("rows_out",0)>0 or 200<=r.get("http_status",0)<300) and
           not is_bad(r) for r in runs):
        report["missing"]=["The component recovered. Trace the later successful batches to the target."]
        return finish()
    links=[node]+[p["downstream"] for p in path]
    chain=report["chain"]
    cause=None
    domain="Pipeline"
    confidence="medium"
    if run.get("http_status",0)>=400:
        status=run["http_status"]
        name={429:"rate limiting",401:"authentication failure",403:"access refusal"}.get(status,"upstream request failure")
        down=[r for r in failing if r["component"] in links[1:] and r.get("outcome")=="blocked"]
        chain.append(claim(f"{node} returned HTTP {status} at {when} UTC.",run))
        if down:
            domain="Authorization" if status in (401,403) else "API dependency"
            cause=claim(f"{node} returned HTTP {status} ({name}) as the downstream batch was blocked.",run,*down,*path)
            chain.append(claim(f"{down[0]['component']} was blocked in that batch.",*down))
            report["missing"].append("Check provider-side records to explain the refusal itself.")
        else:
            report["missing"].append("Confirm the effect of the HTTP failure on the downstream batch.")
    elif run.get("outcome")=="success" and run.get("rows_in",0)>0 and run.get("rows_out")==0:
        chain.append(claim(f"{node} reported success at {when} UTC, yet {run['rows_in']} input rows produced zero output.",run))
        options=replay(run,good,data.get("changes",[]))
        if len(options)==1:
            experiment,prior,now=options[0]
            if experiment["mode"]=="joint":
                chain.insert(0,claim("Both the incoming distribution and the filter changed.",good,run,prior,now))
                chain.append(claim("The previous filter and previous input together reproduce the productive run. The new pair passes zero rows.",good,run,prior,now))
                report["alternatives"].extend([
                    alt("Filter change","open",prior,now,good,run),
                    alt("Input shift","open",good,run)])
                report["missing"].append("Both factors changed. Obtain independent evidence of the intended input and filter before assigning blame.")
            elif experiment["mode"]=="inputs":
                domain="Source data"
                confidence="high"
                cause=claim(f"The incoming {experiment['field']} values changed. None match the unchanged filter on {node}.",now,good,run,*path)
                chain.insert(0,claim("Both batches recorded the same filter fingerprint.",good,run))
                chain.append(claim(f"That filter admits {experiment['before']} records from the previous batch and zero from the affected one.",now,good,run))
                report["alternatives"].append(alt("A new filter deployment","weakened",good,run,now))
                report["missing"].append("Confirm why the upstream values changed with the producer.")
            else:
                domain="Configuration"
                confidence="high" if experiment["before"]==experiment["rows"] else "medium"
                cause=claim(f"The {experiment['field']} filter on {node} excluded every value in the first empty batch.",
                            prior,now,run,good,*path)
                chain.insert(0,claim(f"The allowed values changed at {now['at'][11:19]} UTC, after the last productive run.",prior,now,good))
                chain.append(claim(f"On the same batch the old filter admits {experiment['before']} rows. The new filter admits {experiment['after']}.",prior,now,run))
            report["alternatives"].append(alt("An empty input batch","weakened",run))
        else:
            report["missing"].append("Get the previous and current filter settings, a successful run and the first empty batch distribution.")
    elif run.get("outcome")=="failed":
        chain.append(claim(f"{node} first failed at {when} UTC after the last write.",run))
        options=changes_for(data.get("contracts",[]),edges,run,runs)
        if len(options)==1 and good and utc(good["at"])<utc(options[0][1][3]["at"]):
            fields,support=options[0]
            domain="Data contract"
            cause=claim(f"The producer dropped a required field used by {node} ({', '.join(fields)}). The first failing input lacks it.",*support,good,run,*path)
            chain.insert(0,claim("The producer contract changed while the consumer still required the old field.",*support))
            report["alternatives"].append(alt("The source refused that request","weakened",support[-1]))
        else:
            report["missing"].append("Compare the delivered fields with versioned contracts and inspect the failure record.")
    else:
        report["missing"].append("Recover the first upstream error and its batch identifier.")
    if path:
        chain.append(claim("The affected path is "+" → ".join(links)+".",*path))
    report["domain"]=domain
    if cause:
        report.update(root_cause=cause,confidence=confidence)
    return finish()
