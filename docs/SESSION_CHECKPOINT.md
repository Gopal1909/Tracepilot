# TracePilot development history

The shared branch is `team-progress`. Start with the [quick start](../README.md#quick-start) and [current commands](GUIDE.md). The records below describe earlier milestones. Run module commands from the repository root.

## Repository layout after Phase 3C

Based on `812929f`. The launchers `service.py`, `dashboard.py` and `gemini.ps1` remain at the root. Python modules moved into `tracepilot/`, `evaluation/` and `tests/`. Report templates and the schema are under `web/`. Use `python -B -m evaluation.evaluate_monitor` for the monitoring benchmark. Older file names in historical notes refer to the corresponding modules in these folders.

# Level 1 · Phase 3C continuous monitoring

Starting point `team-progress` at `cd723e4`. Continue on that branch under [AGENTS.md](../AGENTS.md). Keep `phase-2b` as a checkpoint.

## Run the judge demonstration

Start `python -B service.py`, open [the local console](http://127.0.0.1:8766/) on the same computer and choose **Live monitoring**. See [the judge walkthrough](GUIDE.md#judge-walkthrough). The default seeded platform starts running before the browser connects. At 5×, the first two default signals open around 26–27 seconds after startup and clear around 42–43 seconds. Use **Setup** to restart from healthy conditions. The original manual mode and the 11-case recorded gallery remain available. The offline file command is still `python -B dashboard.py`.

## What changed

- `platform_sim.py` models parallel request preconditions, ingestion, transformation, worker scheduling, database checkout and writes, analytics, cached tracking requests and monitoring. The operator can schedule or inject expiring synthetic faults. Only the simulator changes its state.
- `monitoring.py` manages four objective detectors, warm-up, deduplication and recovery. Two offline workers process independently scoped alerts. Up to four jobs may be admitted including running jobs. Overload or a failed investigation is displayed without a diagnosis. A restart isolates the new session from old workers. Reset or shutdown discards the in-memory history.
- `diagnostics.py` extends `investigation.investigate` with normalized operation alerts. It validates read-only envelopes, scopes sources, checks current target counters and follows same-batch waits on time-valid paths. It reuses the temporal, confidence, schema-change, replay and withdrawal machinery. Single and multiple factors are supported. The label generator stays in `evaluate_monitor.py` outside the solver.
- `service.py`, `console.html`, `monitor.html` and `view.html` expose the new mode, counters, linked reports and monitoring controls. The service is local and unauthenticated. Never expose it to a network. The browser polls current state and preserves the actual execution timestamps in reports. The report records evidence at detection. Later recovery belongs to the session history.
- Autonomous investigation never calls a model, including on a server that separately authorizes manual Gemini use. No provider traffic, billing changes, production access or automatic remediation were used for this work.

## Verified from a clean export

- `python -B -S -m unittest -v` passed **206/206** tests on Python 3.12.14. The 186 previous tests remain unchanged. Twenty new tests cover timing, noise, recovery, changed paths, contradictory evidence, ID isolation, concurrent reports, shutdown, restart and the operator boundary.
- `python -B -S -m evaluation.evaluate` and `python -B -S -m evaluation.evaluate --suite robustness` retained exact diagnoses with proof for 9/9 and 44/44 cases under A. D_rules retained 6/9 and 32/44. No live provider arms were run.
- `python -B -S -m evaluation.evaluate_monitor` ran 72 synthetic trials. Detector precision was 60/63 with recall 60/60. All three stale alerts were dismissed. The verifier recovered 54/54 attributable factor sets and withheld a cause on 6/6 unresolved cases. See [the protocol, timings and resource figures](EVALUATION.md#continuous-monitoring).
- A clean startup without generated output, fault commands or manual investigations produced two reports and recovered at sample 43. Ctrl+C exited cleanly. `check_monitor.py` exercised Chromium across 320, 390, 820 and 1440 CSS pixels, including fault propagation, inspection, withdrawal, recovery, restart and concurrent reports. `check_service.py` passed its manual and recorded workflow.
- JSON Schema and browser checks covered 21 monitoring reports plus the gallery and one manual export. Across 170 original and reverified views, 15,599 citation clicks resolved to the expected records. Generated artifacts stay outside Git.

## Open limitations

The synthetic platform uses fixed service objectives, simple lot scheduling, aggregate counters and explicit causal links. Cases cover selected simultaneous faults. A continuing breach of one objective produces one detection-time investigation. A new mechanism during that same open window does not start another investigation. The original changing-cause replay remains available in the existing workflows. Missing traces, partial failures outside the supported counter patterns and unknown mechanisms may require abstention. A normalized snapshot provides a logical boundary within the local process. There is no process sandbox for monitoring. The trials are development checks. Independent evaluation, real connectors, long-duration load, physical phones and authenticated providers remain unverified.

---


# Historical record | Phase 3B local investigations

Baseline `team-progress` at `43d9913`. Continue on this branch following [AGENTS.md](../AGENTS.md). The Phase 2B checkpoint remains on `phase-2b`.

## Run and review

Start with `python -B service.py` and open [the local console](http://127.0.0.1:8766/) on the same computer. See the [walkthrough and snapshot rules](GUIDE.md#run-a-fresh-investigation). The original `python -B dashboard.py` still builds the portable 11-case gallery. No runtime packages, credentials or external AI calls are required.

- The service launches a separate randomized lab process or accepts one strictly normalized public JSON snapshot. No category, evaluation answer or case ID is passed to the investigator. The read-only connector, verifier, attribution and confidence algorithms are unchanged.
- The investigator's optional event callback exposes completed reads, verification, decisions, revisions, supported replays and final results. The console streams timestamped events and retains them in the original report. Withdrawal uses the verifier's separate result and hides original-only exports and execution events until restoration.
- Each run has its own planner, source, ID, event list and report. Exports are self-contained HTML and JSON bundles with sanitized observations. The server has no saved run history. Downloading a report retains the full original evidence, even when using withdrawal later.
- Gemini is opt-in on server startup and per synthetic run. The session cap is one or two attempts. Uploaded snapshots are always offline. See [Gemini console setup](GUIDE.md#optional-gemini-console).

## Verification

A clean export of the staged files with no output directory passed all 186 tests on Python 3.12 using `python -B -S -m unittest -v`. All 171 previous tests remain. The 15 new tests cover source variation, observer equivalence, malformed data, budgets, early streaming before metrics return, concurrent run refusal, missing evidence, retries after service failure, isolation including reused record IDs and mocked Gemini success, timeout, cap and credential boundaries.

The default startup command served the loopback page and completed a randomized investigation. `python -B -m tests.check_service` exercised Chromium at 320, 390, 820 and 1380 CSS pixels. It checked the live stream, graph citation, replay, withdrawal, restoration, recorded cases, malformed and valid uploads, changing causes and offline reopening of an HTML export matching its JSON. `check_reports.py` with schema and browser checks validated the gallery and a fresh export across 63 views with 3,645 citation clicks. Screenshots, downloads and logs stay outside Git.

In one fresh four-read joint run, output went from 62 to zero. The previous input under the new filter yielded 11, and the new input under the old filter yielded 51. Hiding changes removed replay. The unknown-fault sample confirmed a delay and withheld the cause. These are development examples. Rerunning the randomized lab changes the observations.

## Boundaries

Local, single-investigation use on a trusted machine only. Loopback checks do not authenticate other local users. The lab varies known synthetic mechanisms. Imported snapshots use a small normalized schema. Real telemetry, independent evaluation, physical mobile devices and authenticated Gemini remain unverified. Browser tests used local Chromium. No external AI requests, billing changes or remediation were performed.

---

# Historical record | Phase 3A dashboard

The starting point was the GitHub `team-progress` branch at `c7c586f`, also preserved on `phase-2b`. The earlier local commit `4aa8371` has the same file tree. Use `team-progress` for continuing development. [AGENTS.md](../AGENTS.md) records the verified publication workflow, no-reply metadata, exclusions and branch protections.

## Run and review

Run `python -B dashboard.py` from the repository root and open `output/dashboard.html` in a current browser with JavaScript enabled. The generated file includes 11 synthetic recordings with one scenario selector. Ten use offline rules. One explicitly uses the scripted planner. The [judge walkthrough](GUIDE.md#what-to-show-a-judge) covers the recommended interactions.

- `view.html` supplies the responsive dashboard for single investigations and the gallery. It includes a time-selectable SVG dependency map, timeline, ranking revisions, matrix inspection, before-and-after withdrawals, evidence search, playback and read-only usage details.
- `dashboard.py` chooses public inputs for display. Scenario names are navigation labels. The investigator receives only read access to a snapshot.
- `investigation.py` can retain the sanitized reads separately from cited proof with `record=True`. The option defaults to off. Each evidence withdrawal records its own trimmed observations, verifier output and replay. `demo.py`, `stub_demo.py` and the report exporter in `evaluate.py` opt in. The verifier, replay mathematics, confidence criteria, provider transport and benchmark logic are unchanged.
- `check_reports.py` exercises dashboard sections, record navigation, scenario changes, playback and evidence withdrawals in an optional offline browser session. `test_dashboard.py` covers generation, evidence boundaries and consistency without browser dependencies.

## Verification

The clean export ran `python -B -S dashboard.py` first, with no existing output directory, followed by the scripted demo, the loopback joint demo and both test suites. All 165 original tests and six new tests passed on Python 3.12 and 3.13, including a run without third-party site packages.

At the five-read cap the deterministic replay arm matched 9/9 original and 44/44 expanded diagnoses with proof. The equivalent no-replay arm matched 6/9 and 32/44. These are known development examples. No live AI calls, credentials, billing changes or Level 2 actions were needed.

The final offline Chromium and JSON Schema run checked 56 HTML files, 342 original and reverified views, and 12,708 record and citation clicks. It covered the gallery, 53 development reports and two stand-alone demonstrations. All six sections across all 11 gallery scenarios passed layout checks at 320, 390, 768, 1024 and 1366 CSS pixels. Animated playback also passed a separate browser run.

The browser review covered the overview, event-time links, switching episodes, recorded playback, precise citations, keyboard controls, search and withdrawal comparisons. Iterations made the replay matrix easier to see on laptop screens, improved narrow navigation, corrected the recovered edge color and separated verdict confidence from factor confidence. Generated dashboards, screenshots, logs and evaluation files remain outside source control.

## Boundaries

This dashboard plays saved investigations at an illustrative pace. Each withdrawal excludes one category for verification. It leaves the underlying recording in the HTML. Protect the complete file accordingly. Graph reachability does not establish delivery. The application is designed for compact normalized histories. Large graphs can scroll locally. Chromium viewport checks do not certify physical devices, other browsers or screen readers. Some mobile file previewers disable JavaScript.

---


# Historical record | Phase 2B before publication

The Cloud implementation builds on audited commit `590f105` on local branch `work`. No GitHub branch was pushed or merged. No live inference, billing change or external AI request was made. The work stays at Level 1.

## Implementation and changed files

| Area | Files | Result |
| --- | --- | --- |
| Verification | `engine.py`, `temporal.py` | Event-time paths, effective contract versions, observed throughput, ordered episodes, refusal pairing, recovery, explicit uncertainty and per-claim confidence |
| Investigation | `investigation.py`, `planner.py` | Separate read and verification decisions, structured evidence updates, counterevidence, revised rankings, exploratory unfamiliar mechanisms and full evidence withdrawals |
| Reports | `view.html`, `report.schema.json`, `check_reports.py` | v0.3 reports, complete view replacement, evidence checks, optional schema and offline Chromium tests |
| Experiments | `benchmark.py`, `evaluate.py`, `scorecard.py`, `single_prompt.py`, `robustness.py` | Configurable budgets, consistent source eligibility, separate suites, external JSONL, p95, fallback frequency and relative timestamps for edge expiry |
| Operator workflow | `demo.py`, `stub_demo.py`, `smoke.py`, `gemini.ps1` | Clean startup, explicit attempt limits, structured smoke output and controlled comparisons using the existing provider transport |
| Tests | `test_phase2b.py`, `test_robustness.py` | Six initial regression tests, 44 named controls and 25 further tests covering semantics, safety, scoring and mocked providers |
| Documentation | `README.md`, `AUDIT.md`, `EVALUATION.md`, `SESSION_CHECKPOINT.md` | Setup, regression evidence, evaluation contract, results and boundaries |

The existing attribution mathematics, simulator, allowlisted probe and provider transport are retained. A proposal may ask for a discriminating observation. It cannot create a diagnosis. The planner’s `throughput` and `unclassified` candidates are for exploration. Extend `PREDICTIONS` for another permitted check. Before exposing any new verified class, define its proof and rejection conditions in the verifier, update the schema and scorer vocabulary, and add positive and negative controls.

## What was verified

- The original 90 tests passed before implementation. [All six audit regressions](AUDIT.md) failed as expected before their fixes and passed afterward. No original test was edited.
- A clean export without generated output ran the scripted demo first. The full 165-test suite passed on Python 3.12.14 and Python 3.13.5. The second run disabled third-party site packages. Both used loopback sockets for local HTTP tests.
- All nine simulator cases, seeded blind selection, joint without replay, the scripted planner and a separate lab/probe/attach cycle ran successfully. Available JSON sidecars matched the embedded reports.
- The nine original and 44 expanded A reports plus the 13 demonstration reports yielded **66 HTML files, 339 views and 4,426 citation clicks**. Draft 2020-12 checks and scripted Chromium interactions passed, including restoration and widths of 390 and 1,280 pixels. Chromium loaded trusted generated HTML in memory with networking offline.
- Both offline arms ran through the JSONL prediction and grading CLIs on both suites at all three budgets. At budget five, exporter and standalone summaries matched apart from timing. The external Q7 format example passed. Raw local logs and scores are ignored under `output/phase2b`.
- Gemini requests were mocked at the planner and HTTPS transport boundaries. The mocked demo exercised request formatting, ranking revision and usage reporting. PowerShell was unavailable in Cloud, so the Windows wrapper and real Gemini compatibility are unverified.

## Measured results at a five-read cap

These are single runs on known development data. A is deterministic with replay. D_rules is deterministic without replay. No provider arm was measured.

| Measure | Original A | Original D_rules | Robustness A | Robustness D_rules |
| --- | ---: | ---: | ---: | ---: |
| Supported verdicts | 9/9 | 9/9 | 44/44 | 44/44 |
| Incident precision, recall, F1 | 1, 1, 1 | 1, 1, 1 | 1, 1, 1 | 1, 1, 1 |
| Confirmed incidents | 7/7 | 7/7 | 38/38 | 38/38 |
| Correct false alarms | 2/2 | 2/2 | 3/3 | 3/3 |
| Exact diagnosis with proof | 9/9 | 6/9 | 44/44 | 32/44 |
| Root-cause accuracy on single-cause truth | 5/5 | 3/5 | 12/12 | 4/12 |
| Multi-cause contributors | 2/2 | 0/2 | 12/12 | 4/12 |
| Multi-cause F1 | 1 | 0 | 1 | 0.50 |
| Appropriate abstention | 1/1 | 1/1 | 23/23 | 23/23 |
| Cases with false blame | 0/9 | 0/9 | 0/44 | 0/44 |
| Valid citations and relevant citations | 48/48 | 34/34 | 192/192 | 131/131 |
| Evidence reads plus alert reads | 33 + 9 | 36 + 9 | 182 + 44 | 194 + 44 |
| Median latency, ms | 1.47 | 1.34 | 0.68 | 0.78 |
| p95 latency, ms | 4.75 | 5.25 | 0.99 | 1.15 |
| Provider attempts, fallbacks, tokens | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |

The expanded set has 38 incidents, three false alarms and three undetermined signals. The binary detection denominator is 41. Twenty-three cases merit abstention, including the three undetermined signals. Correct abstention is part of the exact score when the diagnosis kind matches. Sample p95 uses nearest rank. These in-memory timings exclude startup, rendering and grading and vary between runs.

| Read cap | Original A | Original D_rules | Robustness A | Robustness D_rules |
| --- | --- | --- | --- | --- |
| 3 | 5/9 in 27 reads | 5/9 in 27 | 28/44 in 126 | 28/44 in 126 |
| 4 | 9/9 in 32 reads | 6/9 in 32 | 44/44 in 162 | 32/44 in 162 |
| 5 | 9/9 in 33 reads | 6/9 in 36 | 44/44 in 182 | 32/44 in 194 |

The table shows exact diagnoses and total evidence reads without the one signal per case. A three-read budget can leave the investigator without change or contract history. Four reads were enough here. Keep the five-read default pending independent validation.

## Demonstration and remaining work

Run `python -B -m evaluation.evaluate --suite robustness --export-dev --reports`. Open `output/robustness/reports/obs001.html` and trace the filter change, restoration and input shift. Hide change history and then metrics. Restore the original evidence. Follow the [judge walkthrough](GUIDE.md#what-to-show-a-judge) for the joint 35/85 split, recovery and throughput controls. B, C and D have no measured live results.

### Optional local Gemini evaluation

Use these commands individually from the repository root in an authorized PowerShell process with a preconfigured credential. Stop on a failed smoke check. The configured default is `gemini-3.5-flash-lite`. Override it with `-Model`. The caps apply separately and can incur costs. [The evaluation guide](EVALUATION.md#gemini-evaluation) explains the other arms and usage fields.

```powershell
.\gemini.ps1 -Step Smoke -AuthorizeAttempts 1
.\gemini.ps1 -Step Demo -ToolBudget 4 -AuthorizeAttempts 2
.\gemini.ps1 -Step Compare -Arm C -Count 3 -ToolBudget 4 -AuthorizeAttempts 6
```

The comparison runs A and C with the same four-read cap on the first three original development cases. Inspect the prediction files and usage records in `output/comparison-*`. A fallback can yield a correct diagnosis even when the provider never returned a usable ranking.

### Level 1 assessment

**Readiness.** The synthetic Level 1 investigation is demonstrable. A successful benchmark answers questions about these authored proofs only. The scorer checks the structured result, while tests separately check timeline roles, withdrawals and UI behavior. The next milestone is an independently authored, frozen blind comparison and verification against the official organizer interface and scoring rules.

The direct watermark and input provenance remain trusted assumptions. Changing paths need explicit history. The engine cannot prove propagation from reachability or simultaneous timestamps. Its stable-yield check needs comparable batches. Replay covers deterministic membership filters and can miss hidden transformations. Confidence is uncalibrated. Sensitive data must be removed upstream. The system never offers a repair action.

---

<details>
<summary>Historical Phase 2A checkpoint at 590f105</summary>

# TracePilot | Phase 2A complete

The working project is `D:\Projects\TracePilot` on local branch `main`. Baseline `c182bd9` contains the 45-test Level 1 prototype. The Phase 2A implementation, tests and documentation are in the commit containing this checkpoint. Run `git log -2 --oneline` to see both IDs. No remote or publication is needed.

## Current scope

- The simulator is the only component that writes to the synthetic pipeline. The investigator consumes a normalized alert and up to five read-only sources. No repair actions or Level 2 operations are available.
- [AUDIT.md](AUDIT.md) records failure cases, function references and the two-factor derivation. [EVALUATION.md](EVALUATION.md) defines public cases, private proofs, metrics and budgets. [README.md](../README.md) contains setup, offline demonstrations and the separate one-request Gemini procedure for a later authorized session.
- Codex assisted with engineering, regression testing and documentation. Runtime tests used deterministic rules, mocked transports, scripted replies and loopback HTTP. No live API credentials, external inference, paid evaluation, billing setup, production data or independent holdout were used.

## Verification record

All generated commands, demos and scores used the installed Python 3.13.12 interpreter with bytecode disabled and temporary paths on D:. The standard-library test suite requires no pip install. The original files `test_investigator.py`, `test_lab.py` and `test_revision.py` are unchanged against the baseline.

| Check | Result |
| --- | --- |
| Baseline before Phase 2A | 45/45 tests passed |
| Initial audit on baseline | 11 probes, 7 failures, 3 errors, 1 pass |
| Original suite after changes | 45/45 passed |
| Complete suite after changes | 90/90 passed in 1.125 s |
| Additional final regression | Malformed histogram previously bypassed failed-run validation. Reproduced and fixed. |
| Offline demonstrations | All nine named cases, seeded blind, joint without replay and the scripted ranking example |
| Generated artifacts | 12 reports checked for required fields, data consistency and citation resolution. Zero provider attempts. |
| Local JavaScript harness | 62 views and 240 citation links exercised. No visual browser review. |
| Prediction and scoring CLIs | Both offline arms matched the in-process comparison apart from measured time. The external example in EVALUATION.md also passed. |

Baseline logs are in `output/phase2a`. Final logs are in `output/phase2a/final`, including `suite.txt`, `original.txt`, `histogram-before.txt`, `compare.json`, separate A and D_rules predictions and scorecards, demo paths, `ui-check.log` and `reports.log`. Generated artifacts stay outside version control. The latest `output/index.html` shows joint attribution. The scripted demonstration is in `output/scripted/index.html`.

### Results on the nine known development fixtures

The original evaluation scored 9/9 supported verdicts, 5/5 known single causes and 4/4 abstentions. Its abstention denominator included two false alarms and one supported joint case. The current scorer separates these categories, so the old and new abstention rates answer different questions.

| Measure | A, deterministic with replay | D_rules, deterministic without replay |
| --- | ---: | ---: |
| Detection precision, recall, F1 | 1.00, 1.00, 1.00 | 1.00, 1.00, 1.00 |
| True positives, false positives, false negatives | 7, 0, 0 | 7, 0, 0 |
| Correct false alarms | 2/2 | 2/2 |
| Supported verdicts | 9/9 | 9/9 |
| Exact diagnoses with proof | 9/9 | 6/9 |
| Supported single causes | 5/5 | 3/5 |
| Multi-cause precision, recall, F1 | 1.00, 1.00, 1.00 | undefined, 0, 0 |
| Joint contributors in one case | 2/2 | 0/2 |
| Valid citations / relevant citations | 48/48 and 48/48 | 34/34 and 34/34 |
| False blame | 0/9 | 0/9 |
| Appropriate abstention on insufficient evidence | 1/1 | 1/1 |
| Evidence reads plus alert reads | 33 + 9 | 36 + 9 |
| Median in-memory time per case | 0.82 ms | 0.63 ms |
| Provider attempts, tokens, estimated cost | 0, 0, USD 0 | 0, 0, USD 0 |

The comparison used seed 17 and alert time 2026-12-17T12:00:00Z. The original in-memory median was 0.85 ms. These short runs vary between executions and exclude startup, rendering and grading. They cannot establish a speedup. B, C and D have no live results. D_rules isolates replay from A and cannot estimate model benefit.

## Contributions and findings

- `engine.py` and `attribution.py` check temporal paths, competing failures, contradictory telemetry and replay consistency. The joint matrix gives 35 lost rows for input and 85 for configuration, with zero interaction. No unique operational cause was established.
- `investigation.py`, `planner.py`, `providers.py`, `probe.py`, `demo.py` and `smoke.py` implement the read budget, structured proposals and revision, temporary aliases, validation, independent review, request limits and explicit fallback. A four-read scripted test showed that a poorly chosen read can prevent diagnosis. The scripted drift example changed its initial configuration guess to input shift when the filter fingerprint stayed constant.
- `benchmark.py`, `single_prompt.py`, `scorecard.py` and `evaluate.py` separate prediction and grading. A real blind evaluation requires keeping the answer file off the prediction machine. `report.schema.json` and `view.html` expose typed diagnoses and quantified replay without a frontend redesign.
- New coverage is in `test_attribution.py`, `test_audit.py`, `test_providers.py` and `test_benchmark.py`. The source and artifact pattern scan found the original synthetic redaction sentinel in a test. No real credential was identified. Pattern scanning cannot guarantee absence of every secret.

## Next phase

Freeze independent sanitized cases and gold proof sets under separate custody. Include partial losses, concurrent faults, time-varying graphs and noisy measurements. Run A and D_rules first. After explicit authorization, use the one-attempt smoke procedure, then predeclare model comparison budgets and rerun B, C and D. Measure failure and fallback rates separately. Confidence remains heuristic, graph reachability does not prove delivery, and replay assumes a complete, deterministic categorical filter.

## Historical context

The earlier prototype grew from 28 to 45 tests. That session added joint and retry controls, independent alert and read adapters, evidence withdrawal, a bounded ranking protocol and the first development scorer. It also renamed the existing folder in place to TracePilot. Older offline results remain under `output/verification`. No official organizer interface was present during either review.

</details>
