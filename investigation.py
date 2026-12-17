"""Choose tools, freeze the retrieved observations and test sensitivity to withdrawal."""
from time import perf_counter
from typing import Protocol
from http.client import HTTPException
from engine import is_bad, ids
from engine import clean_alert,retrieve,verify,paths,PURPOSE,utc,TOOLS
from planner import Planner


def challenge(alert,data):
    """Rerun just the verifier. No model requests, simulator controls or writes."""
    def result(trimmed):
        report,replay=verify(alert,trimmed)
        cause=report["root_cause"]
        return dict(verdict=report["verdict"],domain=report["domain"],confidence=report["confidence"],
                    cause=cause["statement"] if cause else None,missing=report["missing"],
                    finding=report["finding"]["statement"],replay=replay)
    variants={}
    all_paths=paths(data.get("lineage",[]),alert["target"])
    if any(r["component"] not in all_paths for r in data.get("changes",[])):
        relevant=[c for c in data["changes"] if c["component"] in all_paths]
        variants["Unrelated changes"]=result(dict(data,changes=relevant))
    for source in ("changes","runs","contracts","lineage","metrics"):
        if source in data:
            variants[source]=result({k:v for k,v in data.items() if k!=source})
    return variants


class AlertSource(Protocol):
    def __call__(self) -> dict: ...


class ReadSource(Protocol):
    def __call__(self, source: str) -> dict: ...


def observations(alert, data):
    """Only the direct target and a time-valid upstream transition can mint citations."""
    end = utc(alert["at"])
    metric = next(m for m in data["metrics"] if m["component"] == alert["target"]
                  and utc(m["at"]) == end and "last_write_utc" in m)
    last = utc(metric["last_write_utc"])
    facts = dict(cited_ids=ids(metric), against={}, confirmed_lag=True,
                 retrieved=list(data), failed_runs=0, refusals=0, input_without_output=0)
    runs = data.get("runs", [])
    edges = data.get("lineage", [])
    upstream = paths(edges, alert["target"])
    # History-first plans can observe a revision, but cannot infer its effect yet.
    for source, key in (("changes","allowed"), ("contracts","fields")):
        if source in data:
            facts[source + "_updates"] = sum(
                key in row and last < utc(row["at"]) <= end and
                all(utc(e["at"]) <= utc(row["at"]) for e in upstream[row["component"]])
                for row in data[source] if row["component"] in upstream)
    bad = [r for r in runs if r["component"] in upstream and last < utc(r["at"]) <= end and is_bad(r)]
    if not bad:
        return facts
    first = utc(bad[0]["at"])
    graph = paths([e for e in edges if utc(e["at"]) <= first], alert["target"])
    rows = [r for r in bad if utc(r["at"]) == first and r["component"] in graph]
    facts.update(failed_runs=sum(r.get("outcome") == "failed" for r in rows),
                 refusals=sum(r.get("http_status",0) >= 400 for r in rows))
    if len(rows) != 1:
        return facts
    run = rows[0]
    facts["cited_ids"] += ids(run)
    if run.get("outcome") == "failed":
        facts["against"] = {k:ids(run) for k in ("configuration","input_shift")}
    if run.get("outcome") != "success" or run.get("rows_out") != 0 or not run.get("rows_in"):
        return facts
    facts.update(input_without_output=1, rows_in=run["rows_in"], rows_out=0)
    facts["against"]["contract"] = ids(run)
    previous = [r for r in runs if r["component"] == run["component"] and utc(r["at"]) <= last
                and r.get("outcome") == "success" and r.get("rows_out",0)>0]
    if previous:
        good = previous[-1]
        facts["cited_ids"] += ids(good)
        if good.get("applied_filter") and run.get("applied_filter"):
            facts["filter_changed"] = good["applied_filter"] != run["applied_filter"]
            if not facts["filter_changed"]:
                facts["against"]["configuration"] = ids(good,run)
        a,b = good.get("dimensions",{}), run.get("dimensions",{})
        if a and a.keys()==b.keys() and all(sum(h.values())==r.get("rows_in")
                for d,r in ((a,good),(b,run)) for h in d.values()):
            facts["distribution_changed"] = a != b
            if a == b:
                facts["against"]["input_shift"] = ids(good,run)
    return facts


def investigate(read: ReadSource, planner=None, *, alert_source: AlertSource | None=None):
    start=perf_counter()
    policy=planner or Planner()
    if policy.calls or policy.decisions:
        raise ValueError("Use a fresh planner for each alert")
    alert=clean_alert(alert_source() if alert_source else read("alert"))
    data={}
    used=set()
    actions=[]
    def collect(name,by="policy"):
        if name not in TOOLS or name in data:
            raise ValueError("Unauthorized or duplicate inspection")
        unavailable=False
        try:
            rows=retrieve(read,name,alert,used)
        except (OSError, HTTPException, KeyError, TypeError, AttributeError):
            rows=[]
            unavailable=True
        data[name]=rows
        actions.append(dict(tool=name,purpose=PURPOSE[name],
             result=("Unavailable" if unavailable else f"{len(rows)} records at or before the alert")+f" ({by})"))
    collect("metrics")
    report,exp=verify(alert,data)
    if report["verdict"]=="false_alarm":
        collect("lineage")
        collect("runs")
        report,exp=verify(alert,data)
    if report["verdict"]=="incident":
        collect("lineage")

        while True:
            report,exp=verify(alert,data)
            if report["root_cause"] or exp or len(data)>=len(TOOLS):
                break
            remaining=[k for k in ("runs","changes","contracts") if k not in data]
            features=observations(alert,data)
            if "runs" not in data:
                default="runs"
            elif features["failed_runs"] and "contracts" in remaining:
                default="contracts"
            else:
                default=remaining[0]
            tool,by=policy.choose(features,remaining,default)
            collect(tool,by)
    # Preserve the normalized records behind any planner observation, even on abstention.
    cited = {i for d in policy.decisions for h in d["hypotheses"] for i in h["cited_ids"]}
    cited -= {e["record"]["id"] for e in report["evidence"]}
    report["evidence"].extend(dict(source=k, record=r) for k,rows in data.items()
                              for r in rows if r["id"] in cited)
    report["actions"]=actions
    withdrawals=challenge(alert,data)
    totals=policy.summary()
    totals["read_calls_including_alert"]=1+len(actions)
    totals.update(tool_calls=len(actions),signal_reads=1,connector="normalized freshness v3",
                  duration_ms=round((perf_counter()-start)*1000,2))
    return dict(report=report,experiment=exp,withdrawals=withdrawals,usage=totals)
