"""Known development fixtures only. No network, no holdout claims."""
import json
from statistics import median
from investigation import investigate
from lab import Lab, parse_time

# Independent fixture expectations stay outside the investigator.
EXPECTED = {
    "silent": ("incident", "Configuration"),
    "drift": ("incident", "Source data"),
    "schema": ("incident", "Data contract"),
    "denied": ("incident", "Authorization"),
    "throttle": ("incident", "API dependency"),
    "missing": ("incident", None),
    "joint": ("incident", None),
    "monitor": ("false_alarm", None),
    "retry": ("false_alarm", None),
}
AT = "2026-12-17T12:00:00Z"
SEED = 17


def score(name, snapshot, bundle):
    verdict, domain = EXPECTED[name]
    report, usage = bundle["report"], bundle["usage"]
    index = {r["id"]: (src, r) for src, part in snapshot.items() if src != "alert"
             for r in part["records"]}
    published = {e["record"]["id"] for e in report["evidence"]}
    finding = set(report["finding"]["evidence_ids"])
    metric = snapshot["metrics"]["records"][0]
    direct = {"alert",metric["id"]} <= finding <= published
    correct = report["verdict"] == verdict and direct
    cause = report["root_cause"]
    supported = False
    if cause and domain and correct and report["domain"] == domain:
        refs = set(cause["evidence_ids"])
        if refs <= published and refs <= index.keys():
            sources = {index[i][0] for i in refs}
            rows = [index[i][1] for i in refs if index[i][0] == "runs"]
            linked = {"runs","lineage"} <= sources
            if domain in ("Configuration","Source data"):
                replay = bundle["experiment"] or {}
                mode = "filters" if domain == "Configuration" else "inputs"
                supported = (linked and "changes" in sources and replay.get("mode") == mode
                             and set(replay["evidence_ids"]) <= refs
                             and (replay["before"],replay["after"]) == (120,0))
            elif domain == "Data contract":
                supported = linked and "contracts" in sources and any(r.get("outcome")=="failed" for r in rows)
            else:
                status = 403 if domain == "Authorization" else 429
                supported = (linked and any(r.get("http_status")==status for r in rows)
                             and any(r.get("outcome")=="blocked" for r in rows))
    return dict(case=name, supported_verdict=correct, supported_cause=supported if domain else None,
                correct_abstention=(correct and cause is None) if domain is None else None,
                false_blame=bool(cause and not supported), latency_ms=usage["duration_ms"],
                tool_calls=usage["tool_calls"], signal_reads=usage["signal_reads"],
                model_calls=usage["model_calls"])


def evaluate():
    rows = []
    for name in EXPECTED:
        lab = Lab(name, parse_time(AT), SEED)
        try:
            data = lab.snapshot
            rows.append(score(name, data, investigate(data.__getitem__)))
        finally:
            lab.close()
    summary = {}
    for key in ("supported_verdict","supported_cause","correct_abstention","false_blame"):
        values = [r[key] for r in rows if r[key] is not None]
        summary[key] = [sum(values), len(values)]
    for key in ("tool_calls","signal_reads","model_calls"):
        summary[key] = sum(r[key] for r in rows)
    summary["median_latency_ms"] = median(r["latency_ms"] for r in rows)
    return dict(scope="offline development snapshots, in memory", at=AT, seed=SEED,
                summary=summary, results=rows)


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
