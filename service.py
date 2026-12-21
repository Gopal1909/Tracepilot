"""Loopback-only, read-only investigation console. Start with python -B service.py."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
from pathlib import Path
import secrets
import threading
from time import perf_counter
from types import SimpleNamespace

import dashboard
from tracepilot import demo
from tracepilot import probe
from tracepilot.investigation import investigate
from tracepilot.lab import VARIANTS
from tracepilot.monitoring import Monitor
from tracepilot.platform_sim import FAULTS
from tracepilot.planner import Planner
from tracepilot.providers import settings, strict_json
from tracepilot.snapshots import MAX_UPLOAD, parse_snapshot, require, samples

HERE = Path(__file__).resolve().parent
MAX_BODY = MAX_UPLOAD * 2 + 1024


def parse_request(raw):
    body = strict_json(raw.decode("utf8"))
    require(isinstance(body, dict))
    budget = body["budget"]
    require(type(budget) is int and budget in (3, 4, 5))
    if set(body) == {"external", "budget"}:
        return budget, None, parse_snapshot(body["external"]), False
    require(set(body) == {"category", "budget", "gemini"})
    require(body["category"] in ("blind", *VARIANTS) and type(body["gemini"]) is bool)
    return budget, body["category"], None, body["gemini"]


@contextmanager
def reader(category, snapshot):
    if snapshot is not None:
        yield snapshot.__getitem__
    else:
        # Only this operator chooses a scenario. The child receives no provider environment.
        args = SimpleNamespace(case=category, seed=secrets.randbits(32), at=None,
                               attach=None, vary=True)
        with demo.source(args) as port:
            def read(source):
                return probe.read(source, port)
            yield read


def execute(options, planner, send):
    budget, category, snapshot, _ = options
    run_id = secrets.token_hex(8)
    start = perf_counter()
    events = []

    def record(stage, detail, **fields):
        event = dict(run_id=run_id, sequence=len(events)+1, stage=stage, detail=detail,
                     at=datetime.now(timezone.utc).isoformat(timespec="microseconds"),
                     elapsed_ms=round((perf_counter()-start)*1000, 3), **fields)
        events.append(event)
        send(dict(event=event))

    with reader(category, snapshot) as read:
        bundle = investigate(read, planner, record=True, tool_budget=budget, on_event=record)
    usage = bundle["usage"]
    # Keep structured decisions and accounting. Neither prompts nor provider payloads are exports.
    usage.pop("system_prompt", None)
    for attempt in usage["calls"]:
        attempt.pop("input", None)
    if snapshot is None:
        usage["simulation_source"] = "Randomized synthetic lab"
    else:
        usage["data_origin"] = "External JSON snapshot"
    bundle.update(run_id=run_id, events=events)
    return bundle


def console(enabled):
    # Only the service shell gets a same-origin connection. Exported HTML remains offline.
    page = demo.render(dashboard.build()).replace("connect-src 'none'", "connect-src 'self'", 1)
    controls = (HERE / "web" / "console.html").read_text(encoding="utf8")
    controls = controls.replace("__MODEL_ENABLED__", json.dumps(enabled))
    live = (HERE / "web" / "monitor.html").read_text(encoding="utf8")
    live = live.replace("__FAULTS__", json.dumps(FAULTS))
    return page.replace("</body>", controls+live+"\n</body>").encode()


class Console(ThreadingHTTPServer):
    def __init__(self, port=8766, attempts=0):
        if attempts not in (0, 1, 2):
            raise ValueError("Invalid request cap")
        if attempts:
            model = settings("gemini")
            key = os.getenv("GEMINI_API_KEY")
            if not key or key in model:
                raise ValueError("Gemini is not safely configured")
        self.remaining = attempts
        self.lock = threading.Lock()
        self.files = samples()
        self.files["/"] = console(bool(attempts))
        super().__init__(("127.0.0.1", port), Handler)
        self.monitor = Monitor()
        self.hosts = {f"127.0.0.1:{self.server_port}", f"localhost:{self.server_port}"}

    def server_close(self):
        if hasattr(self, "monitor"):
            self.monitor.close()
        super().server_close()


class Handler(BaseHTTPRequestHandler):
    # HTTP/1.0 connection close delimits the NDJSON response. No client-controlled paths.
    timeout = 12

    def log_message(self, *args):
        pass

    def headers_for(self, status, mime, size=None):
        self.send_response(status)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        if size is not None:
            self.send_header("Content-Length", str(size))

    def fail(self, status, message):
        body = json.dumps({"error": message}).encode()
        self.headers_for(status, "application/json", len(body))
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        return (len(self.headers.get_all("Host", [])) == 1 and
                self.headers["Host"] in self.server.hosts)

    def respond(self, data, mime="application/json"):
        wire = (json.dumps(data, allow_nan=False) if mime == "application/json" else data).encode()
        self.headers_for(200, mime, len(wire))
        self.end_headers()
        self.wfile.write(wire)

    def do_GET(self):
        if not self.local():
            return self.fail(404, "Unknown endpoint.")
        if self.path == "/monitor":
            return self.respond(self.server.monitor.state())
        match = re.fullmatch(r"/incidents/([0-9a-f]{16})[.](html|json)", self.path)
        if match:
            bundle = self.server.monitor.report(match[1])
            if not bundle:
                return self.fail(404, "Report unavailable or expired.")
            if match[2] == "html":
                return self.respond(demo.render(bundle), "text/html")
            return self.respond(bundle)
        if self.path not in self.server.files:
            return self.fail(404, "Unknown endpoint.")
        page = self.server.files[self.path]
        self.headers_for(200, "text/html" if self.path == "/" else "application/json", len(page))
        if self.path != "/":
            self.send_header("Content-Disposition", "attachment; filename="+self.path.split("/")[-1])
        self.end_headers()
        self.wfile.write(page)

    def stream(self, message):
        line = json.dumps(message, allow_nan=False, separators=(",", ":"))
        key = os.getenv("GEMINI_API_KEY")
        if key and key in line:
            raise ValueError("Unsafe response")
        self.wfile.write((line+"\n").encode())
        self.wfile.flush()

    def simulation(self, raw):
        control = strict_json(raw.decode("utf8"))
        require(isinstance(control, dict))
        if set(control) == {"fault"}:
            require(control["fault"] in FAULTS)
            self.server.monitor.inject(control["fault"])
        else:
            require(set(control) == {"seed", "speed", "automatic"})
            require(type(control["seed"]) is int and 0 <= control["seed"] <= 999999)
            require(type(control["speed"]) is int and control["speed"] in (5, 10, 25))
            require(type(control["automatic"]) is bool)
            self.server.monitor.restart(**control)
        return self.respond({"ok": True})

    def do_POST(self):
        if (not self.local() or self.path not in ("/investigate", "/simulation") or
                self.headers.get_all("Origin") != ["http://"+self.headers["Host"]] or
                self.headers.get("X-TracePilot") != "investigate"):
            return self.fail(403, "Only the local dashboard can start a run.")
        if (self.headers.get_content_type() != "application/json" or
                self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1):
            return self.fail(400, "Expected one JSON request.")
        try:
            size = int(self.headers["Content-Length"])
            require(0 < size <= MAX_BODY)
            raw = self.rfile.read(size)
            require(len(raw) == size)
            if self.path == "/simulation":
                require(size <= 256)
                return self.simulation(raw)
            options = parse_request(raw)
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError, OSError):
            return self.fail(400, "Invalid request. Check the public snapshot format, fields, counts, IDs and UTC times.")
        if not self.server.lock.acquire(blocking=False):
            return self.fail(409, "An investigation is in progress. Try again after it finishes.")
        try:
            if options[3] and not self.server.remaining:
                return self.fail(403, "Gemini is disabled or its session budget is exhausted. Use offline rules.")
            self.headers_for(200, "application/x-ndjson")
            self.end_headers()
            policy = None
            try:
                policy = Planner("gemini", limit=self.server.remaining) if options[3] else Planner()
                bundle = execute(options, policy, self.stream)
                remaining = self.server.remaining - len(policy.calls)
                self.stream(dict(result=bundle, html=demo.render(bundle), remaining=remaining))
            except (BrokenPipeError, ConnectionResetError):
                return
            except Exception:
                # Do not forward raw input, local paths, exceptions or provider error bodies.
                self.stream(dict(error="Investigation failed. Check local lab availability or use offline rules."))
            finally:
                if options[3] and policy:
                    self.server.remaining -= len(policy.calls)
        finally:
            self.server.lock.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--authorize-gemini-attempts", type=int, choices=(1, 2), default=0,
                        help="Session-wide maximum for explicitly selected synthetic runs")
    args = parser.parse_args()
    try:
        with Console(args.port, args.authorize_gemini_attempts) as server:
            print(f"TracePilot · http://127.0.0.1:{server.server_port}/ · Ctrl+C to stop", flush=True)
            print(f"Gemini session cap: {server.remaining}. External snapshots always use offline rules.", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (ValueError, OverflowError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
