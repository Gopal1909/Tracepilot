# TracePilot | Level 1 · Phase 2A

TracePilot investigates a freshness alert with read-only evidence. It checks whether data is actually late, traces the affected dependencies and tests explanations against observed runs. A successful job with 120 rows in and zero out can reflect a filter change, a shift in the arriving data, or both. The investigator can confirm a delay while withholding a unique explanation.

This is a synthetic practice system for the [IIT Madras FedEx SMART Center Hackathon](https://unstop.com/hackathons/shaastra-fedex-hackathon-2027-iit-madras-1866058). It has no access to a FedEx platform or organizer holdout. All default commands run offline with Python 3.10+ and standard-library SQLite. No installation or model key is needed.

[Architecture audit and derivation](AUDIT.md) · [Evaluation and external case format](EVALUATION.md) · [Verification record](SESSION_CHECKPOINT.md)

## Run the demonstration

From PowerShell on the development machine, select the existing Python 3.13 interpreter and keep temporary files on D:. These settings apply to this terminal only.

```powershell
Set-Location -LiteralPath 'D:\Projects\TracePilot'
$env:PATH = "$env:LOCALAPPDATA\Programs\Python\Python313;" + $env:PATH
$work = (New-Item -ItemType Directory -Force -Path '.\output\verification').FullName
$env:TEMP = $env:TMP = $env:TMPDIR = $env:PYTHONPYCACHEPREFIX = $env:PIP_CACHE_DIR = $work
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B --version
python -B demo.py --case joint --seed 17 --at 2026-12-17T12:00:00Z
Invoke-Item .\output\index.html
```

The latest report opens locally with no server or network assets. Each demo also keeps a timestamped folder under `output` containing `index.html`, `report.json`, `experiment.json`, `withdrawals.json` and `usage.json`. Use a local browser if a file preview disables JavaScript. The optional older reports in `examples` predate Phase 2A and are excluded from Git.

### What to show a judge

1. Select the citation on the first successful job with zero output. Check the row counts and timestamp. The target's last direct write confirms a 15-minute lag.
2. Look at both input distributions under both rule versions. The investigator reproduces the two observed output counts before it trusts the two crossed calculations.
3. Click **Hide unrelated changes**. Removing an off-path change preserves the result. Click **Hide change history**. The delay remains, but the filter calculation loses its evidence. **Hide metrics** removes independent confirmation of the incident. Restore **Original**.
4. Run `python -B demo.py --case retry` and reopen the latest report. A linked retry succeeds after an earlier failure. A fresh direct watermark establishes a false alarm despite a stale monitor. Hiding runs removes the recovery timeline without changing that verdict.

The withdrawal controls switch between verifier results computed from saved evidence. They issue no additional reads, provider requests or writes.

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
| `engine.py` and `attribution.py` | Check source, time, graph membership, failure and recovery, contracts, applied rule fingerprints and row-count consistency. Compute conditional effects and verify the final explanation independently of the planner. |
| `view.html` and `report.schema.json` | Render a local evidence report and define the structured report format. |
| `benchmark.py`, `single_prompt.py`, `scorecard.py` | Produce label-blind predictions, run the optional one-shot baseline and grade frozen predictions separately. |

To connect a normalized adapter, call `investigate(read_source, alert_source=read_alert)`. The zero-argument signal reader and separate source callable can come from independent systems. The original single callable still works. One alert permits at most one read each of metrics, lineage, runs, contracts and changes. Select a smaller budget with `--tool-budget 3` or `--tool-budget 4`. A malformed or incomplete source can force abstention. Duplicate evidence IDs fail the run. See [the adapter fields](EVALUATION.md#public-observations).

The optional adaptive planner proposes two to four ranked hypotheses from a closed vocabulary, including a joint input/filter explanation. Its first choice determines the next read. On the next opportunity it receives the previous ranking and new redacted observations. A contradictory leader, invented citation, extra field or unavailable tool fails validation. A legacy loopback reply can choose only a source and is labeled separately. The verifier can reject an accepted proposal after the next observation. A four-read regression test demonstrates that spending a read on an unrelated contract can leave insufficient evidence for a configuration diagnosis.

## Offline tests and comparisons

```powershell
python -B -m unittest -v
python -B evaluate.py --export-dev
python -B demo.py --case silent
python -B demo.py --case drift
python -B demo.py --case joint --no-replay
python -B stub_demo.py
Invoke-Item .\output\scripted\index.html
```

The scripted demonstration starts with configuration, observes an unchanged filter fingerprint and changed inputs, then ranks input shift first. It makes two simulated choices and zero provider attempts. It tests the protocol, with no measurement of a live model's ability.

Other exercises include `schema`, `throttle`, `denied`, `monitor`, `retry` and `missing`. `blind` samples the nine known exercises. A different seed does not create a holdout. To attach to a running simulation, launch `python -B lab.py --case blind --port 8765` and run `python -B demo.py --attach 8765` in a second configured terminal. The lab advances one simulated minute per five seconds. Its observer-only /live endpoint is outside the read client. Stop it with Ctrl+C.

The offline comparison uses the same nine development snapshots and one alert plus up to five source reads per case.

| Measure | A · rules with replay | D_rules · rules without replay |
| --- | ---: | ---: |
| Correct incident detections | 7/7 | 7/7 |
| Correct false alarms | 2/2 | 2/2 |
| Supported single causes | 5/5 | 3/5 |
| Joint contributors recovered in one case | 2/2 | 0/2 |
| Correct abstentions on insufficient evidence | 1/1 | 1/1 |
| Exact diagnoses with proof | 9/9 | 6/9 |
| Cases with false blame | 0/9 | 0/9 |
| Evidence reads, excluding nine signals | 33 | 36 |

The measured difference concerns replay. Provider arms B (single prompt), C (adaptive) and D (adaptive without replay) remain unmeasured. Use the [evaluation protocol](EVALUATION.md) to keep independently authored gold files off the prediction machine. The development exporter generates visible answer examples for format testing only.

## Optional provider setup

No authenticated endpoint was exercised for this phase. Use only approved synthetic data. Confirm competition rules, authorization, quota and cost limits before any provider request. Even a local gateway may forward requests or charge for them. Never place a key in a command literal, project file, prompt or report.

| Planner | Configuration in the terminal |
| --- | --- |
| `gemini` | `TRACEPILOT_MODEL` and `GEMINI_API_KEY`. Uses [Google's OpenAI compatibility endpoint](https://ai.google.dev/gemini-api/docs/openai). |
| `openai` | `TRACEPILOT_MODEL`, `TRACEPILOT_API_KEY` and an authorized HTTPS `TRACEPILOT_BASE_URL` including the API prefix, typically ending in /v1. The client appends /chat/completions. |
| `local` | `TRACEPILOT_MODEL`, `TRACEPILOT_LOCAL_PORT` and optionally `TRACEPILOT_LOCAL_KEY`. Uses 127.0.0.1 and /v1/chat/completions. |

### One authorized Gemini smoke test for later

Use the [Google API key guide](https://ai.google.dev/gemini-api/docs/api-key) to obtain a key for the approved project and choose an authorized model ID with JSON responses. Start a fresh PowerShell session, run the D: setup above, then use this block **only after approval**. It prompts privately for the key, makes at most one request with a synthetic alert summary, disables retries and removes the temporary variables. A key must briefly be available as plain text in the process environment.

```powershell
$env:TRACEPILOT_MODEL = Read-Host 'Authorized Gemini model ID'
$key = Read-Host 'Gemini API key' -AsSecureString
try {
    $env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new('', $key).Password
    python -B .\smoke.py --provider gemini --authorize-live-request
    if ($LASTEXITCODE -ne 0) { throw 'The structured ranking was not validated.' }
} finally {
    Remove-Item Env:\GEMINI_API_KEY, Env:\TRACEPILOT_MODEL -ErrorAction SilentlyContinue
    $key.Dispose()
    Remove-Variable key
}
```

A successful smoke test reports one attempt, the returned model if supplied, `accepted ranking`, latency and token count or unknown. That verifies one protocol response. An adaptive investigation requires separate authorization and can make up to two attempts. Its optional `--retry-transient` retries a 429 or 503 once within the same cap. Timeouts do not trigger retries. The socket timeout defaults to 15 seconds and accepts 1–30 via `TRACEPILOT_TIMEOUT_SECONDS`.

Inspect `usage.json` for execution mode, prompt revision, requested and returned model, attempts, token counts, fallback, proposal review and elapsed time. The adaptive planner receives aggregates and temporary aliases. The single-prompt arm receives normalized, aliased evidence with relative timestamps. Unknown usage stays null. For a rough cost estimate only, set `TRACEPILOT_INPUT_USD_PER_MILLION` and `TRACEPILOT_OUTPUT_USD_PER_MILLION` to applicable rates. Provider billing can differ.

## Boundaries and next validation

The adapter assumes UTC lag alerts, direct target watermarks and synthetic identifiers. A path establishes reachability. It cannot prove delivery or causation. The transform detector focuses on complete output loss from nonempty input. A verified lag is medium below twice the threshold and high from twice the threshold. Confidence labels are uncalibrated. The lab is unauthenticated and intended for loopback only. Use sanitized data because structural filtering cannot recognize every personal identifier.

The next priority is an independently authored frozen test set covering partial loss, concurrent failures, misleading deploys, stale telemetry and unseen graph shapes. Evaluate rules first. Compare provider arms only after authorization and an explicit cost cap. The project remains read-only at Level 1. It executes no fixes.
