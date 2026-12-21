"""Optional QA of locally generated synthetic HTML. Browser mode executes the embedded UI."""
import argparse
import json
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent

# Exercise the actual buttons on each complete view including restoration.
INTERACT = """() => {
  const original = JSON.parse(document.getElementById('data').textContent)
  const states = [original, ...Object.values(original.withdrawals)]
  const controls = [...document.querySelectorAll('#options button')]
  const assert = (ok, reason) => { if (!ok) throw Error(reason) }
  assert(controls.length === states.length, 'controls')
  let clicks = 0
  const text = id => document.getElementById(id).textContent
  const visible = id => !document.getElementById(id).classList.contains('hide')
  for (const [i,b] of controls.entries()) {
    b.click()
    const state = states[i], r = state.report
    const ev = new Map(r.evidence.map(e => [e.record.id,e.record]))
    assert(b.getAttribute('aria-pressed') === 'true', 'selection')
    assert(text('cause') === (r.root_cause || r.finding).statement, 'headline')
    assert(text('verdict').toLowerCase() === r.verdict.replaceAll('_',' '), 'verdict')
    assert(visible('experiment') === !!state.experiment, 'replay')
    assert(!!text('bars') === !!state.experiment, 'stale replay')
    assert(visible('timeline') === !!r.episodes.length, 'timeline')
    assert(document.querySelectorAll('#episodes .rule').length === r.episodes.length, 'episode count')
    assert(document.querySelectorAll('#steps .step').length === r.chain.length+1+Number(!!r.root_cause), 'chain')
    assert(document.querySelectorAll('#grades .rule').length === r.confidence_detail.factors.length+2, 'confidence')
    assert(document.querySelectorAll('#actions .rule').length === r.actions.length+state.usage.decisions.length, 'decisions')
    assert(document.querySelectorAll('#alternatives .rule').length === r.hypotheses.length+r.alternatives.length, 'ranking')
    assert(ev.has(JSON.parse(text('record')).id), 'selected evidence')
    if (b.innerText === 'Hide job runs') assert(!text('steps').includes('Linked retry'), 'retry without runs')
    for(const cite of document.querySelectorAll('button[data-key]')){
      cite.click()
      assert(JSON.stringify(ev.get(cite.dataset.key),null,2) === text('record'), 'citation')
      clicks++
    }
  }
  controls[0].click()
  assert(text('cause') === (original.report.root_cause || original.report.finding).statement, 'restore')
  return clicks
}"""


def validate(bundle, schema=None):
    views = [("Original", bundle), *bundle["withdrawals"].items()]
    for hidden, view in views:
        r = view["report"]
        if schema:
            schema.validate(r)
        assert all(e["source"] != hidden for e in r["evidence"])
        ids = {e["record"]["id"] for e in r["evidence"]}
        assert len(ids) == len(r["evidence"])
        grades = r["confidence_detail"]
        for item in [r["finding"], r["root_cause"], r["diagnosis"], view["experiment"],
                     grades["incident"], grades["root_cause"], *grades["factors"],
                     *r["chain"], *r["episodes"], *r["alternatives"], *r["throughput"]]:
            if item:
                assert set(item["evidence_ids"]) <= ids
                if "replay" in item:
                    assert set(item["replay"]["evidence_ids"]) <= ids
        for h in r["hypotheses"]:
            assert set(h["support"] + h["counterevidence"]) <= ids
        for decision in view["usage"]["decisions"]:
            assert set(decision["revision"]["counterevidence"]) <= ids
            for h in decision["hypotheses"]:
                assert set(h["cited_ids"] + h["counterevidence"]) <= ids
        if hidden != "Original":
            assert not view["usage"]["decisions"] and not view["usage"]["provider_attempts"]
            assert all(a["tool"] != hidden for a in r["actions"])
    return len(views)


def check(files, schema=None, browser=None):
    clicks = views = 0
    for path in files:
        html = path.read_text(encoding="utf8")
        data = json.loads(re.search('<script type="application/json" id="data">(.*?)</script>', html, re.S)[1])
        views += validate(data, schema)
        if browser:
            page = browser.new_page(offline=True, viewport={"width":1280, "height":900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda request: errors.append(request.url))
            page.set_content(html)
            clicks += page.evaluate(INTERACT)
            for width in (1280, 390):
                page.set_viewport_size({"width":width, "height":900})
                assert page.evaluate("document.documentElement.scrollWidth") <= width, path
            page.close()
            assert not errors, (path, errors)
    print(len(files), "reports,", views, "views,", clicks, "browser citation clicks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path, help="Generated HTML files or report directories")
    parser.add_argument("--schema", action="store_true", help="Use installed jsonschema")
    parser.add_argument("--browser", action="store_true", help="Use installed Playwright and Chromium")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without Python optimization so checks are active")
    files = []
    for p in args.files:
        found = sorted(p.glob("*.html")) if p.is_dir() else [p]
        if not found:
            parser.error(f"No generated reports in {p}")
        files.extend(found)
    schema = None
    if args.schema:
        from jsonschema import Draft202012Validator
        definition = json.loads((HERE / "report.schema.json").read_text(encoding="utf8"))
        Draft202012Validator.check_schema(definition)
        schema = Draft202012Validator(definition)
    if args.browser:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, executable_path=shutil.which("chromium"))
            try:
                check(files, schema, browser)
            finally:
                browser.close()
    else:
        check(files, schema)


if __name__ == "__main__":
    main()
