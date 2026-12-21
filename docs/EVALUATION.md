# TracePilot evaluation protocol

## Continuous monitoring

Run `python -B -m evaluation.evaluate_monitor` to print the offline Phase 3C scorecard. Run `python -B -m unittest test_monitoring -v` for detector, evidence and service regressions. These are known development trials. They exercise authored mechanisms and selected negative controls. They provide no independent estimate of performance on organizer data.

### Detector

The synthetic clock advances five seconds per sample. Each objective is keyed by component and metric. The detector ignores duplicate and older times. Missing values and gaps break consecutive runs and cannot establish recovery. The first six valid samples warm up each objective. A sustained violation requires three consecutive values at or above the threshold. While a candidate or incident is open the detector freezes the threshold. Three consecutive samples at or below 60% of the opening threshold clear the incident. New alerts for the same key are suppressed until recovery.

| Metric | Synthetic opening rule | Direct verification |
| --- | --- | --- |
| `delivery_delay_seconds` | Observed watermark age ≥ 10 s | Recompute age from the target's stored write time |
| `loss_percent` | Partial delivery deficit ≥ 10% of the expected lot | Reconcile expected and delivered counts. A completely absent batch is monitored as a delay |
| `error_percent` | Tracking request failures ≥ 5% | Divide target failures by requests in the interval |
| `latency_ms` | Tracking response time exceeds or equals the lower of 200 ms and the robust limit | Check recorded duration and compare server and transit contributions |

The latency limit is 200 ms until there are six reference readings. It then uses the preceding 30 eligible observations at most. The robust limit is the rounded median plus six scaled median absolute deviations, with a 120 ms floor. More precisely, the threshold is `min(200, max(120, round(median + 6 × 1.4826 × MAD)))`. Breaches and active incident readings never enter that reference. The dashboard's chart medians use up to 30 earlier samples when all nodes reported healthy. These descriptive baselines are separate from the detector state.

These objectives are design choices for the shipment lab. They require tuning for other workloads. They deliberately miss short disturbances and can mask changes during warm-up. Real telemetry delay, autocorrelation, heterogeneous throughput, long-term drift and alert storms need further validation.

### Normalized evidence boundary

The existing `investigation.investigate` entry point accepts an alert from an independent callable or an allowlisted reader. The original `reported_lag_minutes` route and the public JSONL benchmark contract below remain intact. For an operation alert use `target`, `at`, optional `window_start`, `metric` from the table, `observed`, `threshold` and `comparator` set to `>=`. Times are UTC and values are nonnegative. The service's manual file chooser continues to accept the legacy public format. The monitoring adapter is internal.

- Each envelope identifies its source, as-of timestamp, records and optional gap. All rows have an opaque evidence ID, observation time and component. Metrics, runs and operation counters also carry an opaque batch reference. The adapter checks types, time, source and uniqueness and discards non-allowlisted fields.
- A run receives at most five evidence reads plus its alert. The policy first checks target metrics, then obtains time-valid lineage and job traces for a verified breach. It follows explicit `waiting_for` references in the same batch and time interval. Each propagation link needs a matching edge and compatible counts. A path alone cannot prove that an upstream failure caused a downstream symptom.
- The next read depends on the trace. CPU, request, service discovery, write and pool hypotheses require matching operation counters. An applied filter permits a versioned replay. An unexplained failed batch can trigger a contract read. A replay must reproduce both observed outputs. Rechecks run on retained observations only. Known causes remain bounded by the factor vocabulary in [report schema](../web/report.schema.json).
- The verifier describes the constraint affecting the batch at alert time. It does not infer every earlier cause or prove organizational responsibility. Missing propagation evidence, ambiguous traces and unsupported mechanisms can leave attribution unresolved. Confidence grades describe evidence coverage. They are not calibrated probabilities.

### Measurement protocol and results

The evaluator owns the case schedule and answer sets. It drives the same simulation, detector and offline diagnosis callable in accelerated, synchronous steps. The investigator receives only the normalized alert and a public source reader. There are 24 conditions at seeds 17, 91 and 453. Each trial lasts 48 samples. An ordinary fault begins at sample 13 and lasts 16 samples. The negative controls include healthy traffic, a transient worker spike, two slow samples, three intervals of upstream refusal and a stale monitor. The refusal reaches the delay threshold for only two samples. One positive trial drops the resource envelope and another presents an unexplained failure. Two upstream constraints share one affected path. A database plus tracking outage exercises two separate objectives.

Each trial contributes four objective windows. A true detection must match an expected metric during its affected interval. Each metric has one target in these trials. Off-target windows count as negatives. Duplicate opens are counted separately. A stale monitor counts as a detector false positive even if verification dismisses it.

| Clean-export measurement | Result |
| --- | ---: |
| Trials / objective windows | 72 / 288 |
| True positives / false positives / true negatives / false negatives | 60 / 3 / 225 / 0 |
| Detector precision | 60/63 = 95.24% |
| Detector recall | 60/60 = 100% |
| False-positive rate | 3/228 = 1.32% |
| Stale monitor alerts dismissed by direct checks | 3/3 |
| Exact cause sets for attributable positives | 54/54 |
| Appropriate abstention on unresolved positives | 6/6 |
| Reports with an unsupported factor | 0/63 |
| Recovered signals / duplicate opens | 63/63 / 0 |
| Evidence reads | 252 total, mean 4 per report, plus one alert |
| Mean detection time from first affected sample | 14.0 simulated seconds |
| Mean wall time from diagnosis invocation to completed bundle | 3.54 ms |
| 72-trial wall / process CPU time | 1.10 / 1.09 s |
| Separate 810-sample retention run, peak traced Python allocations | 1.94 MiB |

Exact cause sets compare the verified factors against the per-objective expected set, including combined failures. False blame means at least one extra factor. Appropriate abstention requires a confirmed incident and no assigned cause. The 54-case accuracy excludes six positive signals whose cause is intentionally unsupported. The original benchmarks below additionally grade evidence proofs. The seed repetitions test variation within a known synthetic family.

Timing is illustrative for Python 3.12 on one Cloud host. The replay loop skips clock waits. Diagnosis timing includes the offline reads, verification and withdrawal bundles and excludes worker queueing, HTML rendering, transport and browser polling. Allocation tracing runs separately. A second check started the actual server with the default seed and no operator fault command. Its first report was visible after 26.33 wall seconds and both signals cleared by 42.44 seconds. Peak server RSS reported by Linux was 23,256 KiB including Python. A 5× browser run took 4.12 wall seconds from a pool injection to the report link, including detection and polling.

---

## Phase 2B benchmark protocol


## Development suites

Run `python -B -m evaluation.evaluate --export-dev --reports` for the original nine fixtures. Run `python -B -m evaluation.evaluate --suite robustness --export-dev --reports` for 44 additional controls. Each prints a JSON comparison with the case order, suite, timestamp, tool budget, seed where applicable and unexecuted provider arms. Add `--tool-budget 3`, `4` or `5` for a fixed read limit. The default is five.

The outputs under `output/development` and `output/robustness` include public.jsonl, gold.jsonl, A.jsonl and D_rules.jsonl. The optional reports directory contains a fresh offline A investigation per case. Repeated exports replace these generated examples. Save comparisons separately for reproducibility.

The robustness cases in `robustness.py` are authored observations and explicit proof sets. Private scenario names stay with the evaluator. The solver receives only observations. The first six cases cover successive mechanisms, independent refusals and conflicts. Cases 7–15 vary throughput references and traffic. Cases 16–29 cover changing lineage, decoy deployments, delayed or corrupted sources and conflicting watermarks. Cases 30–34 cover contract history. Cases 35–44 exercise retries, false alarms, unsafe text, unsupported mechanisms, recovery, interaction and mismatched fingerprints.

Neither suite estimates hidden-case accuracy. Named regression assertions also check episode roles, throughput, confidence and evidence withdrawals. The exact diagnosis score covers the verdict, kind, cause set and proofs. It does not grade event ordering, UI content or every sentence.

## How to run a blind comparison

An independent author prepares two UTF-8 JSON Lines files with one object per line and unique opaque case IDs. Keep the answer key on the evaluator's machine. Only public observations go to the prediction machine. Do not include the fault label in IDs, text, filenames, asset names, category values or arbitrary metadata. Use sanitized synthetic data. Freeze the case set, proof sets, model, prices, budgets and code revision before predicting. Save the predictions before grading.

The author may generate **format examples** with `python -B -m evaluation.evaluate --export-dev`. That command combines development fixtures and grading locally for convenience. It writes examples under `output/development`. Do not use it to generate an independent holdout. The blind runner `benchmark.py` never imports the development generator or grader. It accepts no key argument. The investigator receives only an allowlisted read callable. Process separation is not a sandbox. Keep actual held-out labels outside the runner's filesystem permissions.

### Public observations

Here is one complete public line with a missing investigation history.

    {"id":"Q7","snapshot":{"alert":{"at":"2030-05-02T12:00:00Z","target":"t","observed":20,"threshold":10,"metric":"reported_lag_minutes","comparator":">="},"metrics":{"source":"metrics","as_of":"2030-05-02T12:00:00Z","records":[{"id":"E-0123456789ab","at":"2030-05-02T12:00:00Z","component":"t","last_write_utc":"2030-05-02T11:40:00Z"}]}}}

The snapshot contains exactly one alert and up to five source envelopes. Missing sources may be omitted. Each envelope contains `source`, `as_of` matching the alert, `records` and optionally `unavailable_after` (UTC time or null). A known gap before the alert disqualifies that source. Prediction and scoring use the same source eligibility checks. Malformed timestamps, inconsistent counts and unsupported identifiers can quarantine the entire source. Ambiguous IDs are a hard error. The CLI checks the public input before making any provider call. All records require unique IDs matching `E-[0-9a-f]{12}`, UTC `at` and a structural `component`. Use short non-personal identifiers. The connector discards free text. Only direct target watermarks belong in `last_write_utc`.

| Source | Additional fields |
| --- | --- |
| metrics | last_write_utc for the measured target, latest_observed_write_utc for a monitor |
| lineage | downstream, with at inclusive and optional valid_until exclusive. Omit valid_until for an open-ended edge |
| runs | outcome (success, failed or blocked), rows_in, rows_out, optional nonnegative integer expected_rows_out, retry_of, dimensions (field to category to integer count), applied_filter. Request records can have http_status and received_fields. |
| contracts | fields for a producer or required for a consumer |
| changes | field and allowed for a versioned allowlist |

A filter fingerprint is `hashlib.sha256(json.dumps(allowed).encode()).hexdigest()[:12]` using Python's default JSON formatting and the exact order. Opaque record IDs need only be unique. Use normalized UTC times with seconds and optionally microseconds. The current lab assumes simultaneous records on a dependency edge can refer to one batch. Avoid mixing multiple unlinked requests under a single timestamp if truth requires a unique match.

Edges are evaluated at the time of each run. A baseline used for replay or contract blame needs a route that spans both observations. If a shorter path appeared later, the verifier looks for a continuous alternative. Contract blame also requires the producer to have supplied the consumer at the baseline according to the edge interval. Repeated identical field sets collapse only while adjacent. Incompatible versions at the same instant prevent contract attribution.

A declared expectation applies only to that batch. Zero expected output makes empty successful output compatible with the declaration. Without a declared count, a historical yield comparison requires at least two consecutive productive samples at distinct times, all with the same output/input ratio. The comparison uses exact rational arithmetic before rendering. Output below this reference is a shortfall. Lower input at a preserved yield is a volume change. Absent or inconsistent references leave partial losses uncertain. These checks assume comparable batches and do not define a statistical anomaly detector.

### Private answers

Here is the matching private line.

    {"id":"Q7","verdict":"incident","kind":"insufficient","causes":[],"finding_proofs":[["alert","E-0123456789ab"]],"cause_proofs":[]}

- `verdict` is incident, false_alarm or undetermined. An unconfirmed alert uses undetermined and insufficient. A false alarm uses false_alarm for both fields.
- `kind` for an incident is single, multiple (additive contributors or distinct verified mechanisms across periods or components), interacting, ambiguous or insufficient. The last two have empty causes. In interacting cases list damaging contributors only. A consistently protective factor can reduce loss without being blamed.
- `causes` is an unordered distinct subset of configuration, input_shift, contract, dependency and authorization. Use the cause supported by available evidence. If a privately known fault cannot be identified from the public observation, label that observation insufficient or ambiguous.
- Each proof is a complete set of record IDs. A finding proof includes the literal `alert` plus the relevant direct measurement when available. Each cause proof should include the time-valid path, matching run records and required change or contract history. For successive causes include every transition in one proof. For historical partial loss include the earliest and latest corroborating reference runs. Annotate alternative valid paths as separate proofs. For no supported cause, supply an empty outer cause array. A proof must be present in full. Additional references must belong to an annotated alternative for the same claim.
- Labels and proofs are authored independently of predictions. The grader rejects missing, duplicate and extra cases, altered snapshot hashes, unsupported IDs in proofs and mixed prediction arms. Hashes detect mismatches, not malicious tampering.

### PowerShell workflow

From the project root with Python 3.10+ selected, the following commands exercise both sides on known fixtures. For external evaluation, replace the paths and run only prediction on the blind machine.

    python -B -m evaluation.evaluate --export-dev
    $d = 'output\development'
    python -B -m evaluation.benchmark "$d\public.jsonl" --arm A | Set-Content -Encoding utf8 "$d\predictions-A.jsonl"
    python -B -m evaluation.scorecard "$d\public.jsonl" "$d\gold.jsonl" "$d\predictions-A.jsonl"
    python -B -m evaluation.benchmark "$d\public.jsonl" --arm D_rules | Set-Content -Encoding utf8 "$d\predictions-off.jsonl"
    python -B -m evaluation.scorecard "$d\public.jsonl" "$d\gold.jsonl" "$d\predictions-off.jsonl"

### Arms and budgets

All arms receive the same frozen alert and as-of boundary. Each source may be read at most once. A, C, D and D_rules accept `--tool-budget 3`, `4` or `5` on benchmark.py. B requires five and rejects smaller budgets. Match the cap in any comparison and do not combine runs with different budgets in one scorecard. The public file is the same for every arm. One signal read is counted separately. Budget equality means equal access, not always identical actual reads or compute. The one-shot baseline reads everything. Adaptive and deterministic runs may stop early.

| Arm | Selection and decision | Maximum requests per alert |
| --- | --- | ---: |
| A | Deterministic investigation with replay | 0 |
| B | One model diagnosis from all five normalized, aliased sources. Score the proposal exactly as submitted. Only independently verified results can be released. | 1 |
| C | Model-generated hypothesis sets and adaptive reads, verified with replay | 2 |
| D | Same controller as C with replay disabled, including withdrawals | 2 |
| D_rules | Offline removal of replay from A. This measures the deterministic replay contribution only. | 0 |

B, C and D require an explicit provider and an exact `--authorize-provider-attempts` total equal to the file size in cases times the arm cap. No paid or authenticated arm was run in either phase. Do not mix offline fallback, scripted tests and accepted provider responses as evidence of model accuracy. Fix the same model and repeat protocol for C and D. The provider may not support a model seed. Repeated runs should be reported separately.

Each request has a 48,000-byte serialized input cap, a 1,536-token requested output cap, a 128 KiB response limit and a socket timeout of 15 seconds by default. B fails closed on oversized input and never truncates silently. Model configuration, status, revision, returned model when present and token fields are stored per run. A failed B proposal is a missing answer, never a successful abstention. A provider outage in C or D can use labeled policy fallback. The disclosed timing includes validation, model time and verification, plus withdrawal checks for the multi-read investigator. It excludes simulator startup, JSONL loading, grading and rendering. It does not equal production end-to-end latency.

### Gemini evaluation

The optional `gemini.ps1` workflow uses only the first N original synthetic examples for its comparison. It requires a preconfigured process credential, uses the operator-selected model and restores the prior model variable. The default `gemini-3.5-flash-lite` is a requested identifier, with no live availability claim. Use `-Model` for a different authorized ID. Verify access, model support, competition rules and spend limits first. These commands can incur charges. Do not run them as a batch.

| Intent | PowerShell command | Maximum requests |
| --- | --- | ---: |
| Check connectivity and ranking format | `.\gemini.ps1 -Step Smoke -AuthorizeAttempts 1` | 1 |
| Investigate drift | `.\gemini.ps1 -Step Demo -ToolBudget 4 -AuthorizeAttempts 2` | 2 |
| Compare A against C | `.\gemini.ps1 -Step Compare -Arm C -Count 3 -ToolBudget 4 -AuthorizeAttempts 6` | 6 |
| Compare A against D | `.\gemini.ps1 -Step Compare -Arm D -Count 3 -ToolBudget 4 -AuthorizeAttempts 6` | 6 |
| Compare A against B | `.\gemini.ps1 -Step Compare -Arm B -Count 3 -ToolBudget 5 -AuthorizeAttempts 3` | 3 |

The smoke command uses `smoke.py --provider gemini --authorize-live-request` and prints a sanitized JSON result. An accepted structured ranking is required. Stop after an error. The demo requires `--planner gemini --authorize-provider-attempts 2` for up to two requests. The Python demo also allows a one-attempt cap. The benchmark requires exactly N for B or 2N for C and D. The documented three-case comparison includes silent, drift and schema. For the full original suite use Count 9 and 9 or 18 attempts. Compare B with other arms at five reads only. Compare C against D using the same cases, budget and model.

Check `provider_attempts`, `accepted_choices`, `failed_attempts`, `fallback`, `execution`, returned model, latency and usage per prediction. A missing credential causes the wrapper to stop before spending anything. An unavailable service can produce labeled fallback in C and D. Missing configuration can fail before an investigation. B records no answer on failure. An offline or fallback success earns no credit as a live model result. Preserve any partial predictions before authorizing a retry.

The optional direct demo flag `--retry-transient` retries HTTP 429 or 503 once inside the cap. The smoke check never retries. Timeouts do not trigger retries. Set `TRACEPILOT_TIMEOUT_SECONDS` between 1 and 30. Optional `TRACEPILOT_INPUT_USD_PER_MILLION` and `TRACEPILOT_OUTPUT_USD_PER_MILLION` enable a rough usage estimate. Attempt caps are not currency limits. Keep actual spending controls with the provider.

## Scoring definitions

- Every ratio includes numerator, denominator and value. A zero denominator yields null. Binary incident precision, recall and F1 use raw decisions on incident and false-alarm labels. Uncertain truth is excluded from the binary pool. No answer misses a positive and fails exact scoring. Report the no-answer count too.
- Supported verdict requires a correct decision and complete relevant finding proof. Root-cause accuracy requires the correct supported label set and proof on single-cause examples. Exact diagnosis also requires the correct kind. False blame counts cases with any proposed cause set lacking exact support, divided by all cases.
- Multi-cause micro precision, recall and F1 pool factor labels on multi-cause truth or predictions. Overlap earns credit only on multi-cause truth with a supported verdict and complete cause proof. Spurious extra causes are penalized. The exact diagnosis metric separately tests the interaction class.
- Validity counts unique citations per finding or diagnosis present in a read source within the snapshot. Relevance further requires a matching claim and membership in its annotated proof union. Neither validates uncited narrative text. An incomplete subset can have perfect relevance while failing the proof-completeness check.
- Correct abstention requires a supported verdict and no blame on ambiguous or insufficient observations. False alarms and supported joint diagnoses have separate denominators.
- Request totals distinguish provider attempts and scripted calls. Unknown token counts and costs remain null. Known subtotals and missing sample counts are reported. Estimated cost in USD uses operator-supplied input and output rates per million tokens. It omits billing tiers, discounts and unreported fees.

- Latency is measured per investigation in milliseconds. Median is the ordinary sample median. The p95 uses the nearest rank, sorted observation number ceil(0.95 × N). Fallback frequency divides cases with any recorded fallback by all cases. A small sample makes p95 particularly variable.
- The scorer checks arm, mode, replay setting, tool budget, request accounting and snapshot identity. It rejects mixed read budgets. The caller remains responsible for the custody and integrity of submitted files.
