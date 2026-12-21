# TracePilot | Level 1 · Phase 2B

TracePilot investigates a freshness alert with read-only evidence. It checks whether data is actually late, traces the affected dependencies and tests explanations against observed runs. A successful job with 120 rows in and zero out can reflect a filter change, a shift in the arriving data, or both. The investigator can confirm a delay while withholding a unique explanation. It checks which dependencies existed at each event, distinguishes lower traffic from partial processing loss and reports changes of mechanism over time.

This is a synthetic practice system for the [IIT Madras FedEx SMART Center Hackathon](https://unstop.com/hackathons/shaastra-fedex-hackathon-2027-iit-madras-1866058). It has no access to a FedEx platform or organizer holdout. All default commands run offline with Python 3.10+ and standard-library SQLite. No installation or model key is needed.

[Architecture audit and derivation](AUDIT.md) · [Evaluation and external case format](EVALUATION.md) · [Verification record](SESSION_CHECKPOINT.md)

## Run the demonstration

Use PowerShell or a Linux terminal in the repository root. Python 3.10+ with SQLite is sufficient. The tests and simulator demo need local loopback sockets. The in-memory evaluation and scripted demo work offline even without sockets.

```text
python -B -m unittest -v
python -B stub_demo.py
python -B demo.py --case joint --seed 17 --at 2026-12-17T12:00:00Z
python -B evaluate.py --export-dev --reports
python -B evaluate.py --suite robustness --export-dev --reports
python -B check_reports.py output/development/reports output/robustness/reports
```

Open `output/index.html` in a browser with JavaScript enabled. No server or network assets are needed. Each simulator run also writes a timestamped folder containing `index.html`, `report.json`, `experiment.json`, `withdrawals.json` and `usage.json`. The development exporters create their own folders. Generated files are ignored by Git. The optional report checker flags `--schema` and `--browser` use separately installed jsonschema and Playwright with Chromium. Use browser mode only with trusted, locally generated HTML.

### What to show a judge

1. Start with `output/robustness/reports/obs001.html`. A rule change first excludes the entire batch. The previous rule returns, but different input categories keep output at zero. Select the initiating and sustaining citations. Compare both episode matrices and the separate confidence assessments.
2. Choose **Hide change history**. The delay remains, but no filter attribution is supported. **Hide metrics** removes confirmation of the incident. **Original** restores the full report. The verifier recomputes each view from retained records. The view replaces the timeline, citations, rankings, replay, actions and confidence together. It never reuses the original model conversation or spends a new read.
3. Open `output/development/reports/dev07.html` for the joint replay below. Hiding an unrelated deployment preserves the attribution.
4. Open `output/development/reports/dev09.html` for a successful linked retry. **Hide job runs** removes recovery information while the fresh direct watermark still establishes a false alarm.
5. Compare `obs008.html` and `obs012.html` in the robustness reports. One loses yield under a stable rule. The other processes fewer incoming rows at the same yield. Both require an independent freshness check.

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
| `lab.py` and `demo.py` | The operator selects a synthetic exercise. A separate process owns the in-memory SQLite pipeline and a frozen alert-time snapshot. Only the lab writes to the simulated system. |
| `probe.py` | Fixed loopback GETs for the alert and five evidence sources. No redirects, arbitrary URLs, SQL, shell, live feed or repair operations. |
| `investigation.py` | Compare direct freshness with the alert, follow upstream edges, choose bounded reads and repeat verification as evidence arrives. |
| `planner.py` and `providers.py` | Rank explanations, predict discriminating observations and revise the ranking. Provider configuration belongs to the operator. |
| `engine.py`, `temporal.py` and `attribution.py` | Check source, time, graph membership, failure and recovery, contracts, applied rule fingerprints and row-count consistency. Compute conditional effects and verify the final explanation independently of the planner. |
| `view.html` and `report.schema.json` | Render a local evidence report and define the structured report format. |
| `benchmark.py`, `single_prompt.py`, `scorecard.py` | Produce label-blind predictions, run the optional one-shot baseline and grade frozen predictions separately. |

To connect a normalized adapter, call `investigate(read_source, alert_source=read_alert)`. The zero-argument signal reader and separate source callable can come from independent systems. The original single callable still works. One alert permits at most one read each of metrics, lineage, runs, contracts and changes. Select a smaller budget with `--tool-budget 3` or `--tool-budget 4`. A malformed or incomplete source can force abstention. Duplicate evidence IDs fail the run. See [the adapter fields](EVALUATION.md#public-observations).

The optional adaptive planner proposes two to four ranked hypotheses from a closed vocabulary, including a joint input/filter explanation. Its first choice determines the next read. On the next opportunity it receives the previous ranking and new redacted observations. A contradictory leader, invented citation, extra field or unavailable tool fails validation. A legacy loopback reply can choose only a source and is labeled separately. The verifier can reject an accepted proposal after the next observation. A four-read regression test demonstrates that spending a read on an unrelated contract can leave insufficient evidence for a configuration diagnosis.

### Interpreting evidence

The report schema is v0.3. `episodes` lists observations in time order, including initiating, sustaining, contributing and recovered events. Each supported mechanism carries its evidence IDs. The top-level experiment is the first replay and each episode retains its own matrix. A stage recovery alone cannot establish target delivery. Simultaneous failures with no distinguishing request traces can remain ambiguous.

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

No authenticated endpoint was exercised in Phase 2B. Use approved synthetic data only. Confirm the competition rules, service authorization, model availability, quota and cost cap before any provider request. A local gateway may forward requests or charge for them. Keep credentials outside the project, prompts, command literals and reports.

| Planner | Configuration in the terminal |
| --- | --- |
| `gemini` | `TRACEPILOT_MODEL` and `GEMINI_API_KEY`. Uses [Google's OpenAI compatibility endpoint](https://ai.google.dev/gemini-api/docs/openai). |
| `openai` | `TRACEPILOT_MODEL`, `TRACEPILOT_API_KEY` and an authorized HTTPS `TRACEPILOT_BASE_URL` including the API prefix, typically ending in /v1. The client appends /chat/completions. |
| `local` | `TRACEPILOT_MODEL`, `TRACEPILOT_LOCAL_PORT` and optionally `TRACEPILOT_LOCAL_KEY`. Uses 127.0.0.1 and /v1/chat/completions. |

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
