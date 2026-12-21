# TracePilot | Level 1 · Phase 3C

TracePilot continuously monitors a synthetic shipment platform and investigates detected anomalies with read-only evidence. It also supports manually supplied freshness alerts. It checks whether data is actually late, traces the affected dependencies and tests explanations against observed runs. A successful job with 120 rows in and zero out can reflect a filter change, a shift in the arriving data, or both. The investigator can confirm a delay while withholding a unique explanation. It checks which dependencies existed at each event, distinguishes lower traffic from partial processing loss and reports changes of mechanism over time.

This is a synthetic practice system for the [IIT Madras FedEx SMART Center Hackathon](https://unstop.com/hackathons/shaastra-fedex-hackathon-2027-iit-madras-1866058). It has no access to a FedEx platform or organizer holdout. All default commands run offline with Python 3.10+ and standard-library SQLite. No installation or model key is needed.

[Architecture audit and derivation](AUDIT.md) · [Evaluation and external case format](EVALUATION.md) · [Verification record](SESSION_CHECKPOINT.md)

## Run a fresh investigation

From the root of `team-progress` with Python 3.10+ and standard-library SQLite, run

```text
python -B service.py
```

Open **[http://127.0.0.1:8766/](http://127.0.0.1:8766/)** in a current browser on the same computer. Stop with Ctrl+C. Use `--port 8767` if needed. The service binds to IPv4 loopback, accepts one manual investigation at a time alongside two autonomous workers and runs offline by default. Keep it on a trusted local machine. Other local processes can reach the port. Do not forward it or expose it to a network.

## Live monitoring

Choose **Live monitoring** in the console. The platform clock, detector and investigation workers start with the server and keep running even with no browser connected. Everything here is simulated. Only the operator can change the simulation. The investigator has no write operations or model access.

### Judge walkthrough

1. For a repeatable hands-off run, open **Setup**, enter seed **17**, choose **5×**, enable **Schedule random faults** and select **Restart healthy**. This resets the synthetic session for all tabs. It is also the initial configuration at server startup.
2. Inspect the 11 components and the charts. Click a chart for sample values, or a node for its latest trace and counters. The dashed line represents the median of up to 30 earlier healthy observations. A single high CPU reading with no scheduling delay should not trigger a case.
3. Leave the simulator alone. With this seed the first scheduled disruption affects both the tracking API and database pool. Watch the error and delay objectives accumulate breaches. The detector opens two investigations and the workers independently read the affected snapshots. Investigations can finish between polls. Expand **Execution log** for the recorded steps and actual UTC execution times.
4. Open **Inspect report** on the delivery delay. The lease counter, wait duration, spare server sessions and blocked shipment trace distinguish client pool exhaustion from a server refusal. Open a citation, then withdraw **Operation counters**. The delay remains supported while its attribution disappears. Restore the report.
5. Return to the monitor. After the faults expire, three clear readings move the signals into **Incident history**. The default run reaches this point in about 43 seconds on the test machine. The remaining demo time can be used to review the evidence.
6. For operator control, restart with the random schedule unchecked. Once the platform is healthy, choose **Worker CPU saturation** and click **Inject fault**. Compare the same delivery-delay signal against a different operation trace. Try **Filter change** for the original counterfactual matrix, **Unexplained worker failure** for abstention or **Transient spike** for a negative control. Wait for recovery between isolated trials.

The clock advances five source seconds per sample. Multipliers 5×, 10× and 25× schedule samples about every 1, 0.5 or 0.2 wall seconds. An ordinary injected fault lasts 16 samples. The transient lasts one. Random opportunities start at sample 25 and recur every 54 samples when no fault is active. A seed fixes the synthetic sequence for the same operator inputs at the same ticks. Case IDs and wall times vary.

### What is monitored

The detector watches analytics delivery delay, partial delivery loss, tracking request errors and tracking latency. It uses consecutive samples, a historical latency baseline, a recovery band and deduplication by target and metric. The graph also displays CPU, connection usage, queues, transit time and authentication failures for diagnosis. See [detection rules, limits and development measurements](EVALUATION.md#continuous-monitoring).

The platform models HTTP 5xx, rate limits, authentication and permission refusals, service discovery failure, network timeout and latency, CPU throttling, unavailable database sessions, pool exhaustion, schema removal, input drift, filter changes, partial write rejection and selected simultaneous failures. The engine can support an immediate mechanism without proving why a service was misconfigured or overloaded. Unmatched evidence can leave the mechanism unresolved.

The synthetic session retains 60 samples, 24 events and 12 closed reports in memory. Open reports in a new tab or download JSON from their execution log before a restart or eviction. This history is separate from manual investigations and uploaded snapshots. Monitoring always uses bounded offline rules even when Gemini is authorized for manual runs.

### Manual console

1. In **New investigation**, choose **Synthetic lab** and a random incident or a category. Try **Joint contributors** with four reads, then **Start investigation**. Every synthetic run starts a separate lab with fresh timestamps, names, batch composition and fault parameters. Random selection covers ten known development categories. It provides no independent evaluation or access to production.
2. Follow **Execution log**. The operator receives actual UTC events as Python completes each step. Elapsed time starts before the lab launches. The incident timeline uses source timestamps. A quick run can finish within one browser frame. Rankings, revisions and replay appear only when performed. Three to five source reads are allowed in addition to the alert. Verification can stop early.
3. Select **Inspect diagnosis**. Open **Replay lab** and withdraw change history. Restore the original to export JSON or offline HTML. The full export contains this run's observations, proof, execution events, usage and original plus reverified views. It omits raw input files, case labels, provider prompts and raw responses. The **Safety & usage** duration measures investigation work separately from lab startup. **Play investigation** is recorded playback.
4. Try **Changing root causes**, then **Missing telemetry**. Compare the explanation and confidence. **New run** clears the displayed result. Save any exports you need before starting another run. **Recorded demonstration** switches to the original 11 cases.

### Use a JSON snapshot

Select **External JSON snapshot**. Download one of the three sample files, select it in the file chooser and start the run. **Filter sample** supports a replay. **Throughput** shows unexpectedly low yield. **Unknown fault** demonstrates missing decisive evidence. Uploaded observations always use offline rules, including when server-side Gemini is authorized.

Use one UTF-8 JSON object with `id` and `snapshot` following [Public observations](EVALUATION.md#public-observations). The service accepts up to 256 KiB and 256 records in total. Use only the documented structural fields, unique opaque IDs and consistent UTC times at or before the alert. Omit unavailable sources or declare a gap. The importer rejects extra fields, duplicate keys, answer labels, arbitrary text, unsupported counts and inconsistent envelopes before investigation, even for sources beyond the read budget. It accepts no executable instructions, destination URLs or server file paths. CLI evaluation files with extra free text or multiple JSONL cases need normalization first.

Use de-identified inputs only. Structural validation cannot identify all personal names or sensitive business labels. The service holds a run in memory and writes no history. Exported evidence retains the normalized identifiers that you supply. Keep downloads private as appropriate.

## Offline dashboard

For a portable recorded demonstration, run

```text
python -B dashboard.py
```

Open **`output/dashboard.html`** in a modern browser with JavaScript enabled. The HTML file works offline and can be copied by itself. No build tools, server, credentials or network access are required. On a phone, use a browser that runs JavaScript from saved HTML files. Some file previews only show static content.

The selector in the header switches between 11 recorded synthetic investigations. It resets any previous withdrawal. Pick a section using the navigation bar or the **View** menu on smaller screens. Use Tab to move between controls, Enter or Space to activate buttons, arrow keys in selectors and Escape to dismiss dialogs. The dashboard honors reduced-motion preferences.

### What to show a judge

1. Start in **Joint contributors**. Select the failing component in the dependency map and inspect a cited run. **Replay lab** shows why a successful batch can have no output. Select each off-diagonal cell to see the exact input and filter records used for the calculation.
2. Switch to **Changing root causes**. Move between the initiating and sustaining times on the map and compare the two replay matrices. In **Timeline**, switch between cited events and all observations. The original rule returned, but different input categories kept output at zero.
3. Select **Withdraw evidence** and then **Hide change history**. The delay is still supported. The filter attribution disappears. **Hide metrics** instead to see the verdict become undetermined. **Inspect dashboard** opens that saved recheck. **Restore original** returns to the full investigation.
4. In **False alarm and recovery**, withdraw job runs. The linked retry disappears. The direct watermark still rules out the lag alarm. In **Insufficient evidence**, compare confidence in the delay with confidence in any particular cause.
5. Switch to **Scripted investigation**. **Hypotheses** shows the change of leader after the job read. Use **Play investigation** to step through the recorded decisions. Pause, restart or jump to an individual read. **Safety & usage** distinguishes scripted calls from actual provider attempts.

The timestamp on a node map selects the dependency snapshot. Component status uses observed events through that time. Target status reflects the alert-time verdict. The explorer distinguishes cited records from retrieved context. A withdrawal compares one omitted category with the original. The browser loads results already recomputed by the Python verifier for each variant. It never spends another read. Playback presents saved actions followed by verified episodes and the verdict, with illustrative timing. The portable gallery needs no service. All modes remain read-only with no remediation actions.

### Run individual reports and checks

The simulator and some tests need local loopback sockets. The gallery, in-memory evaluation and scripted demo also run without sockets.

```text
python -B -m unittest -v
python -B stub_demo.py
python -B demo.py --case joint --seed 17 --at 2026-12-17T12:00:00Z
python -B evaluate.py --export-dev --reports
python -B evaluate.py --suite robustness --export-dev --reports
python -B check_reports.py output/dashboard.html output/development/reports output/robustness/reports
```

The simulator writes `output/index.html` and timestamped HTML and JSON sidecars. Each development export puts individual reports under its suite directory. For example, compare `output/robustness/reports/obs008.html` with `obs012.html` for partial loss and lower traffic.

Optional extended validation uses separately installed jsonschema and Playwright with Chromium. Run browser mode only on trusted locally generated files.

```text
python -B check_reports.py output/dashboard.html --schema --browser
python -B check_service.py
python -B check_monitor.py
```

The two walkthroughs start the console on temporary loopback ports and use Chromium. They write screenshots and synthetic examples under `output/live-review/` and `output/monitor-review/`. Run `python -B evaluate_monitor.py` for the standalone monitoring development scorecard.

`investigate(..., record=True)` lets the report builders retain normalized observations from the actual reads, including context outside the proof. The default remains off. The structured v0.3 report and its citations stay separate. Each withdrawal has its own retained snapshot. **Withdrawal changes the displayed evidence only.** The file still contains the original snapshot and all alternatives. Use sanitized synthetic inputs and keep generated reports out of Git.

### Why the joint result matters

| Input distribution | Previous filter | Current filter |
| --- | ---: | ---: |
| Previous | 120 observed | 35 replayed |
| Current | 85 replayed | 0 observed |

With the previous filter held fixed, the input change loses 35 rows. With the current filter held fixed, it also loses 35. The two filter losses are both 85. Averaging each pair gives **35 rows from input and 85 from configuration**. The loss interaction is 120 − 35 − 85 = 0. Changing both factors can produce an additive result.

The two-factor Shapley calculation averages both change orders. If the marginal losses differ, it splits their interaction equally and records the order range. Negative contributions offset loss. A sign reversal makes attribution ambiguous. An incomplete table provides no estimate. These are deterministic calculations on one categorical filter. They do not identify the responsible team or guarantee that a live change would restore delivery.

Read `report.diagnosis.kind` and `report.diagnosis.causes` for the structured result. The joint example has kind `multiple` even though `root_cause` is null and confidence in a unique cause remains unresolved. The experiment includes the matrix, signed shares, interaction, ranges and evidence IDs. See [the derivation](AUDIT.md#mathematical-interpretation).

## Investigation architecture

| Component | Responsibility |
| --- | --- |
| `platform_sim.py` | Advance the continuous synthetic shipment platform, simulate independent service constraints and freeze public observations using the lab's timestamp and record utilities. |
| `monitoring.py` | Run the clock, objective detectors, bounded case history and two investigation workers. |
| `diagnostics.py` | Normalize non-legacy alerts and sources, follow matching batch waits, compare operation counters and reuse existing contract and filter verification. |
| `monitor.html` | Display current readings, health, objectives, execution history and links to the existing report UI. Controls post only to the local simulator. |
| `evaluate_monitor.py` | Run labeled development trials separately from the solver and measure time, reads and resource use. |
| `service.py` and `console.html` | Serve the loopback UI, launch a fresh investigation and stream actual events as newline-delimited JSON. Each request gets a new planner, run ID and evidence store. |
| `snapshots.py` | Validate public JSON, strip the case ID and provide three synthetic input samples. |
| `lab.py` and `demo.py` | The operator selects a synthetic exercise. A separate process owns the in-memory SQLite pipeline and a frozen alert-time snapshot. Only the lab writes to the simulated system. |
| `probe.py` | Fixed loopback GETs for the alert and five evidence sources. No redirects, arbitrary URLs, SQL, shell, live feed or repair operations. |
| `investigation.py` | Compare direct freshness with the alert, follow upstream edges, choose bounded reads and repeat verification as evidence arrives. |
| `planner.py` and `providers.py` | Rank explanations, predict discriminating observations and revise the ranking. Provider configuration belongs to the operator. |
| `engine.py`, `temporal.py` and `attribution.py` | Check source, time, graph membership, failure and recovery, contracts, applied rule fingerprints and row-count consistency. Compute conditional effects and verify the final explanation independently of the planner. |
| `dashboard.py` | Build a portable scenario gallery from recorded simulator and development observations. Only public inputs reach the investigator. |
| `view.html` and `report.schema.json` | Render a local evidence report and define the structured report format. |
| `benchmark.py`, `single_prompt.py`, `scorecard.py` | Produce label-blind predictions, run the optional one-shot baseline and grade frozen predictions separately. |

To connect a normalized adapter, call `investigate(read_source, alert_source=read_alert)`. The zero-argument signal reader and separate source callable can come from independent systems. The original single callable still works. A legacy alert permits at most one read each of metrics, lineage, runs, contracts and changes. For normalized monitoring alerts the five-read cap covers a subset of those sources plus operation counters. Select a smaller budget with `--tool-budget 3` or `--tool-budget 4`. A malformed or incomplete source can force abstention. Duplicate evidence IDs fail the run. See [the adapter fields](EVALUATION.md#public-observations).

The optional adaptive planner proposes two to four ranked hypotheses from a closed vocabulary, including a joint input/filter explanation. Its first choice determines the next read. On the next opportunity it receives the previous ranking and new redacted observations. A contradictory leader, invented citation, extra field or unavailable tool fails validation. A legacy loopback reply can choose only a source and is labeled separately. The verifier can reject an accepted proposal after the next observation. A four-read regression test demonstrates that spending a read on an unrelated contract can leave insufficient evidence for a configuration diagnosis.

### Interpreting evidence

The v0.3 report structure is preserved with an expanded factor vocabulary for continuous monitoring. `episodes` lists observations in time order, including initiating, sustaining, contributing and recovered events. Each supported mechanism carries its evidence IDs. The top-level experiment is the first replay and each episode retains its own matrix. A stage recovery alone cannot establish target delivery. Simultaneous failures with no distinguishing request traces can remain ambiguous.

`throughput` compares a successful batch with a per-batch `expected_rows_out` or a stable historical output/input ratio. Two or more productive, distinct pre-incident observations must agree for a historical comparison. An unchanged ratio with lower traffic is reported separately. A count shortfall is a symptom. A verified filter explanation also requires complete histograms, matching versions, a time-valid path and agreement with observed output. A fresh watermark can still coincide with a separate shortfall.

`confidence_detail` grades the incident verdict, unique cause and individual factors separately. Each assessment describes its evidence and remaining uncertainty. The original `confidence` field remains for compatibility. These grades are qualitative. The reports set remediation to disabled and require human approval for any action outside TracePilot. There is no remediation endpoint.

## Offline comparisons

The simulator also supports `silent`, `drift`, `schema`, `throttle`, `denied`, `monitor`, `retry` and `missing`. Use `--no-replay` to compare the same case without replay. The seeded `blind` option selects a familiar exercise. For an existing lab, run `python -B lab.py --case blind --port 8765`, then `python -B probe.py --port 8765` and `python -B demo.py --attach 8765` in another terminal. Stop the lab with Ctrl+C. Its observer-only live feed stays outside the investigator.

The [evaluation protocol](EVALUATION.md) distinguishes nine original development scenarios and 44 additional authored controls. Both sets are known. At five evidence reads per alert, the two offline configurations produced these results.

| Measure | Original A | Original D_rules | Robustness A | Robustness D_rules |
| --- | ---: | ---: | ---: | ---: |
| Supported verdicts | 9/9 | 9/9 | 44/44 | 44/44 |
| Exact diagnoses with proof | 9/9 | 6/9 | 44/44 | 32/44 |
| Single causes with proof | 5/5 | 3/5 | 12/12 | 4/12 |
| Multi-cause contributors | 2/2 | 0/2 | 12/12 | 4/12 |
| Appropriate abstentions | 1/1 | 1/1 | 23/23 | 23/23 |
| False blame | 0/9 | 0/9 | 0/44 | 0/44 |
| Evidence reads | 33 | 36 | 182 | 194 |

A uses rules with replay. D_rules turns replay off. These measurements isolate the contribution of replay on development data. They do not measure live model performance. The scripted example in `output/scripted/index.html` revises its configuration guess to input shift after the filter fingerprint stays constant and the input changes. It makes two simulated choices with zero provider requests.

## Optional provider setup

No authenticated endpoint was exercised during Phases 2B through 3C. Use approved synthetic data only. Confirm the competition rules, service authorization, model availability, quota and cost cap before any provider request. A local gateway may forward requests or charge for them. Keep credentials outside the project, prompts, command literals and reports.

| Planner | Configuration in the terminal |
| --- | --- |
| `gemini` | `TRACEPILOT_MODEL` and `GEMINI_API_KEY`. Uses [Google's OpenAI compatibility endpoint](https://ai.google.dev/gemini-api/docs/openai). |
| `openai` | `TRACEPILOT_MODEL`, `TRACEPILOT_API_KEY` and an authorized HTTPS `TRACEPILOT_BASE_URL` including the API prefix, typically ending in /v1. The client appends /chat/completions. |
| `local` | `TRACEPILOT_MODEL`, `TRACEPILOT_LOCAL_PORT` and optionally `TRACEPILOT_LOCAL_KEY`. Uses 127.0.0.1 and /v1/chat/completions. |

### Optional Gemini console

Only after authorizing the external requests, use a PowerShell process with `GEMINI_API_KEY` already provisioned outside the project. To test the connection first, run the one-request smoke command below. Stop if it fails. With an available, approved model, start the console separately.

```powershell
$env:TRACEPILOT_MODEL = 'gemini-3.5-flash-lite'
python -B service.py --authorize-gemini-attempts 2
```

Select **Synthetic lab** and **Input drift**, choose four reads and check **Use authorized Gemini guidance for this run**. The checkbox resets after each run. The service cap is one or two provider attempts across the entire server process, including failures. Restarting with authorization creates a new cap. The smoke check has its own cost and budget. No secrets go in the browser. Only structured, redacted synthetic context goes to the provider. **Safety & usage** shows provider attempts, accepted choices, tokens when reported and any fallback. An accepted ranking still requires deterministic verification. A run can need zero model calls. Restart without the flag for fully offline use.

### Local Gemini workflow

Use an authorized PowerShell process with its credential already provisioned. Run the steps separately. The default requested model is `gemini-3.5-flash-lite`. Override it with `-Model` as needed. Availability and structured-output compatibility require a live check. Each command independently authorizes its maximum. Stop if the smoke check fails.

```powershell
.\gemini.ps1 -Step Smoke -AuthorizeAttempts 1
.\gemini.ps1 -Step Demo -ToolBudget 4 -AuthorizeAttempts 2
.\gemini.ps1 -Step Compare -Arm C -Count 3 -ToolBudget 4 -AuthorizeAttempts 6
```

The demo requests adaptive guidance on the drift case. Inspect `usage.json` alongside the report. The comparison saves separate prediction streams and scorecards for A and the requested arm under a unique `output/comparison-*` directory. The script restores the model variable when finished. Cloud verification used mock transports. The PowerShell wrapper itself has not been run in Windows.

The [provider workflow](EVALUATION.md#gemini-evaluation) covers B, C and D, costs, retries, and how to distinguish fallback from an accepted response.

## Boundaries

The adapter accepts normalized UTC lag signals and synthetic structural identifiers. A verified lag is medium below twice the threshold and high from twice the threshold onward. A dependency path establishes reachability. Without explicit traces the system cannot prove delivery, intent or operational responsibility. Replay assumes a deterministic categorical filter. Historical yield can be misleading for seasonal or heterogeneous traffic. The simulator is unauthenticated and bound to loopback. Sanitize input upstream because structural filtering cannot recognize every personal identifier.

The repository contains a team summary of the hackathon requirements. Official integration, organizer scoring, unseen incidents and real provider performance remain unverified.
