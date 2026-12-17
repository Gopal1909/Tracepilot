"""Optional model-guided evidence selection. No shell, raw logs or control-plane access."""
import http.client
import json
import os
import re

from time import perf_counter

REVISION = "rank-2"
SYSTEM = """Rank competing explanations for a confirmed lag. Return JSON with one key,
hypotheses: an ordered list of 2 to 4 distinct hypothesis IDs represented by exact
objects copied from options. Choose the first object's next_tool to distinguish rivals.
Use counts and observations to update the previous order. Put candidates with
counterevidence last. Do not emit commentary or additional keys."""


def settings(mode):
    if mode=="offline":
        return None
    model=os.environ.get("TRACEPILOT_MODEL","").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,100}",model):
        raise ValueError("Set TRACEPILOT_MODEL to a supported model ID locally.")
    if mode=="gemini":
        if not os.environ.get("GEMINI_API_KEY"):
            raise ValueError("Set GEMINI_API_KEY locally. No API call has been made.")
    elif mode=="local":
        if not 1<=int(os.environ.get("TRACEPILOT_LOCAL_PORT","0"))<=65535:
            raise ValueError("Set TRACEPILOT_LOCAL_PORT for an authorized local gateway.")
    else:
        raise ValueError("Unsupported planner")
    return model


def request(mode,body):
    if mode=="gemini":
        conn=http.client.HTTPSConnection("generativelanguage.googleapis.com",timeout=15)
        path="/v1beta/openai/chat/completions"
        key=os.environ["GEMINI_API_KEY"]
    elif mode=="local":
        conn=http.client.HTTPConnection("127.0.0.1",int(os.environ["TRACEPILOT_LOCAL_PORT"]),timeout=15)
        path="/v1/chat/completions"
        key=os.getenv("TRACEPILOT_LOCAL_KEY")
    else:
        raise ValueError("Network disabled")
    headers={"Content-Type":"application/json"}
    if key:
        headers["Authorization"]="Bearer "+key
    try:
        conn.request("POST",path,json.dumps(body).encode(),headers)
        res=conn.getresponse()
        if res.status!=200:
            raise ValueError("Planner HTTP status "+str(res.status))
        payload=res.read(131073)
        if len(payload)>131072:
            raise ValueError("Model response too large")
        return json.loads(payload)
    finally:
        conn.close()


PREDICTIONS = {
    "configuration": {"runs": "changed_filter_empty", "changes": "revised_allowlist"},
    "input_shift": {"runs": "changed_inputs_empty", "changes": "stable_allowlist"},
    "contract": {"runs": "failed_update", "contracts": "required_field_removed"},
    "refusal": {"runs": "refused_request"},
}


def validate(plan, options):
    # Options are minted by the verifier for this observation window only.
    if not isinstance(plan, dict) or set(plan) != {"hypotheses"}:
        return False
    items = plan["hypotheses"]
    if not isinstance(items, list) or not 2 <= len(items) <= 4:
        return False
    if any(item not in options for item in items):
        return False
    if len({item["hypothesis_id"] for item in items}) != len(items):
        return False
    flags = [bool(item["counterevidence"]) for item in items]
    return flags == sorted(flags) and not flags[0]


class Planner:
    def __init__(self, mode="offline", *, transport=None):
        if (mode == "stub") != (transport is not None):
            raise ValueError("Injected transports require explicit stub mode")
        self.mode = mode
        self.transport = transport
        self.model = "scripted" if transport else settings(mode)
        self.calls = []
        self.decisions = []

    def choose(self, facts, remaining, default):
        options = []
        for name, predictions in PREDICTIONS.items():
            for tool, expected in predictions.items():
                if tool in remaining:
                    options.append(dict(hypothesis_id=name, expected_observation=expected,
                                        next_tool=tool, cited_ids=facts["cited_ids"],
                                        counterevidence=facts["against"].get(name, [])))
        ordered = sorted(options, key=lambda h: (bool(h["counterevidence"]), h["next_tool"] != default))
        baseline = {}
        for h in ordered:
            baseline.setdefault(h["hypothesis_id"], h)
        ranked = list(baseline.values())
        tool, by = default, "policy"
        if self.mode != "offline" and len(self.calls) < 2 and len(remaining) > 1 and len(ranked) >= 2:
            if not self.calls or self.calls[-1]["status"] == "accepted":
                context = dict(observations=facts, options=options, remaining=remaining,
                               previous=self.decisions[-1]["hypotheses"] if self.decisions else [])
                response = self.ask(context)
                if response:
                    tool, proposals = response
                    ranked = proposals or ranked
                    by = "stub" if self.transport else "provider"
                    if not proposals:
                        by += " source only"
                else:
                    by = "fallback"
            else:
                by = "fallback"
        self.decisions.append(dict(by=by, tool=tool, hypotheses=ranked))
        return tool, by

    def ask(self, context):
        body = dict(model=self.model, messages=[dict(role="system",content=SYSTEM),
                    dict(role="user",content=json.dumps(context,sort_keys=True))],
                    max_tokens=1024, response_format={"type":"json_object"})
        call = dict(status="unavailable", total_tokens=None, returned_model=None,
                    input=json.loads(body["messages"][1]["content"]))
        self.calls.append(call)
        start = perf_counter()
        try:
            reply = self.transport(body) if self.transport else request(self.mode,body)
            usage = reply.get("usage") or {}
            for k in ("prompt_tokens","completion_tokens","total_tokens"):
                if type(usage.get(k)) is int and usage[k] >= 0:
                    call[k] = usage[k]
            version = reply.get("model")
            if isinstance(version,str) and re.fullmatch(r"[A-Za-z0-9_.:/-]{1,100}",version):
                call["returned_model"] = version
            plan = json.loads(reply["choices"][0]["message"]["content"])
            if validate(plan, context["options"]):
                items = plan["hypotheses"]
                tool = items[0]["next_tool"]
                call.update(status="accepted", tool=tool, kind="ranking")
                return tool, items
            # Compatibility with the original source-only gateway.
            checks = {"runs":"flow","contracts":"schema","changes":"configuration"}
            for tool in context["remaining"]:
                if plan == {"tool":tool,"check":checks[tool]}:
                    call.update(status="accepted",tool=tool,kind="source_only")
                    return tool, None
            call["status"] = "rejected"
        except (OSError,ValueError,KeyError,IndexError,TypeError,AttributeError,
                RecursionError,http.client.HTTPException):
            call["status"] = "request_or_format_error"
        finally:
            call["duration_ms"] = round(1000*(perf_counter()-start),3)

    def summary(self):
        return dict(mode=self.mode, requested_model=self.model, model_calls=len(self.calls),
                    accepted_choices=sum(x["status"]=="accepted" for x in self.calls),
                    total_tokens=sum(x["total_tokens"] for x in self.calls)
                    if all(x["total_tokens"] is not None for x in self.calls) else None,
                    seed=None, prompt_revision=REVISION, decisions=self.decisions,
                    service={"stub":"scripted stub","gemini":"Google Gemini API",
                             "local":"unverified loopback gateway","offline":"none"}[self.mode]
                             if self.calls else "none",
                    system_prompt=SYSTEM if self.calls else None,
                    model_config={"max_tokens":1024,"response_format":"json_object"} if self.calls else {},
                    calls=self.calls)
