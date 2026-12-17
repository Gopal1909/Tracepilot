# TracePilot | Level 1 prototype

A shipment update job reports success even though no rows reach the downstream view. The investigator compares the changes in configuration with the data that actually reached the job. It evaluates an old and a new filter on the same observed distribution and lets the reviewer see what happens if evidence is withheld.

This is a development build for Level 1. The simulator and all its data are synthetic. No FedEx platform, dataset or hidden test interface is assumed.

## Start here

The two files in examples are pre-generated offline reports with synthetic data and an identical alert timestamp. Open them side by side. Replay shows a configuration change and Drift shows a change in the incoming values. Click Hide change history to test whether the supported conclusion changes.

Use Python 3.10 or newer with the standard SQLite module. Extract this project on D: without overwriting any earlier work. From the folder containing demo.py run:

    python -B demo.py

Open **output/index.html** locally. The runner saves the original report, the filter calculation, the withdrawal results, a usage manifest and another copy of the HTML under a timestamped output folder. The latest generated HTML is replaced on each run. The page needs no server or internet access. A file preview that disables JavaScript may display only the headings. In that case open the saved report locally in Chrome or Edge.

Try these actions in order:

1. Click a citation on the step about the first successful job with zero output. Check the row counts in the source record.
2. Compare the previous and current allowed region codes on the same 120 input rows. Both counts come from the retrieved batch histogram.
3. Select **Hide unrelated changes**. The configuration finding should stand.
4. Select **Hide change history**. The delay is still confirmed, but the cause should be withdrawn.
5. Select **Hide metrics**. There is no independent confirmation of the delay. Restore **Original**.

The controls switch among verifier results recomputed at report generation time. They never modify the lab or call a model. The filter replay evaluates a single component on one observed batch. It cannot establish that changing a live setting would repair the full system. Hiding evidence tests the dependence of a claim on particular records.

## Practice commands

    python -B -m unittest -v
    python -B demo.py --case drift
    python -B demo.py --case joint
    python -B demo.py --case retry
    python -B evaluate.py
    python -B stub_demo.py
    python -B demo.py --case blind
    python -B demo.py --case schema
    python -B demo.py --case throttle
    python -B demo.py --case denied
    python -B demo.py --case monitor
    python -B demo.py --case missing
    python -B demo.py --case silent --seed 17 --at 2026-12-17T12:00:00Z

The default case is silent. Compare it with drift. Both show successful jobs, 120 rows entering and zero leaving. In drift the filter fingerprint is unchanged and the incoming values change. The isolated calculation switches to holding the filter fixed and varying the input. The blind option chooses among the same nine known exercises. Changing a random seed does not make a case an independent holdout. The tests use the standard library, an in-memory SQLite pipeline and loopback-only HTTP. No pip installation is necessary.

To watch a running simulation, start `python -B lab.py --case blind --port 8765` in one terminal. Use `python -B demo.py --attach 8765` in a second. The lab continues at one simulated minute per five real seconds. Its /live route is for observers. The investigation always uses an as-of snapshot to exclude future information. The read client cannot query /live. Press Ctrl+C to close the separate simulator.

## What is implemented

- lab.py is the only process that writes to the synthetic system. Its in-memory database runs a batch transform and stores accepted records. demo.py starts it separately on an ephemeral loopback port, reads the alert and results, then closes the temporary simulation.
- probe.py permits fixed HTTP GETs only. A separate model request, if enabled, goes to the configured model service. It does not go to the investigated system.
- investigation.py collects independent freshness evidence, follows dependencies and chooses among further reads. It withdraws one evidence source at a time and reruns the verifier on remaining records.
- engine.py checks timing, dependency paths, failed runs, input-to-output counts, contract changes and refusals. It checks the provenance of its claims. Fields outside the synthetic adapter's allowlist are discarded. The change replay supports categorical allowlists and aggregate counts only.
- planner.py can request help selecting which evidence source to inspect next. All final claims come from deterministic checks. The model cannot propose an arbitrary URL, command, SQL query, file or change to the platform.
- view.html is the template. Open the generated report in output, not this template. The UI embeds normalized evidence as local JSON. No analytics, remote scripts or third-party assets are used.

## How to defend the diagnosis

The monitor is a lead. The investigator checks the last direct target write at the alert time. A recovered update can leave a stale alarm. In retry, the failed run is linked to its later productive retry by an opaque reference. The current direct watermark decides whether a delay remains. Hide job runs to remove the retry timeline while keeping the false-alarm verdict.

For an incident, the investigator traces incoming edges to the target. An edge first recorded after the failure cannot establish the path at failure time. Given an empty successful batch, the verifier looks up the active filter at both run times, checks each fingerprint and reproduces both observed output totals. It computes the other two combinations from category counts without changing the system.

| Input in joint | Previous filter | Current filter |
| --- | ---: | ---: |
| Previous | 120 | 35 |
| Current | 85 | 0 |

The diagonal counts were observed. The other cells are calculated. Either individual change reduces throughput. Only their combination removes all rows in this exercise. TracePilot asks for evidence about the intended producer values and filter. The test cannot establish which team made a mistake or whether a production fix would work.

### Adapter contract and decisions

Pass a zero-argument alert callable and a separate source callable to 'investigate(read_source, alert_source=read_alert)'. The original single callable still works. The alert must carry at, target, metric, comparator, observed and threshold. Reads return source, as_of, records and optional unavailable_after. Records carry a unique opaque ID, UTC time and a sanitized component. See engine.py for supported normalized fields. Redact identifiers and categories at the adapter before use. The only reads are metrics, lineage, runs, changes and contracts, each at most once. All withdrawals reuse collected records.

The planner ranks two to four allowed candidates and selects a prediction to test. Each option binds a hypothesis to a remaining source, expected observation, contextual citations and contradictory observations. The next request includes the previous ranking. A fabricated citation, modified prediction or contradicted leader fails validation. The older two-key gateway can still choose a source only. The verifier independently computes every final claim. The closed vocabulary limits discovery of new failure types.

Run stub_demo.py to create output/scripted/index.html. This local script demonstrates a wrong first guess and a revision with zero provider requests. The usage file counts two simulated planner calls under stub mode. The nine development cases in evaluate.py score verdict evidence, expected cause category and supporting records, abstention and false blame separately. Each score is a count and denominator. Timing covers in-memory investigation and withdrawals, excluding simulator setup and rendering. No hidden incidents were evaluated.

## Optional AI mode

The default is **offline rules**. This is a useful reproducible baseline. An optional model ranks competing explanations and chooses a read. A separate verifier decides what the evidence supports. The live integration still needs a real authenticated test, stronger hypothesis generation and independent evaluation before submission.

If the organizers allow a hosted model and your API project has quota, use Google AI Studio to identify an available, low-cost model with JSON output. Configure GEMINI_API_KEY privately in the environment of your terminal. Set TRACEPILOT_MODEL to the exact authorized model ID. Do not paste an API key into a prompt, code, screenshot, repository or report. Confirm the project and spend limit before enabling remote inference.

    python -B demo.py --planner gemini

Only after separate authorization and a budget check, the one-request protocol smoke test is available as 'python -B smoke.py --provider gemini --authorize-live-request'. It requires a valid structured ranking. The same flag with provider local targets the configured gateway.

For an authorized OpenAI-compatible loopback server, set TRACEPILOT_LOCAL_PORT, TRACEPILOT_MODEL and, if needed, TRACEPILOT_LOCAL_KEY. The server must support /v1/chat/completions with JSON output. Do not provide browser session tokens. A local gateway may forward requests to another provider and may charge you. The direct model mode requires no gateway.

    python -B demo.py --planner local

A run sends at most two model requests with counts, flags, opaque evidence IDs and fixed labels. No raw logs or row values are sent. Some incidents stop before a model is needed. Open usage.json in the new run directory and check accepted_choices, requested_model, the service and provider usage. A failed or invalid model response falls back to the offline policy and is labelled. Unknown token counts remain null. Provider defaults apply where a model seed is unsupported. Test stubs do not establish live provider compatibility.

## Limitations and next milestone

The connector currently expects a specific normalized lag alert, timestamps, opaque record IDs and structured source fields. Other signals require adapters. The lab is development-only, has no production authentication and should remain on loopback. The separate lab process is not an OS sandbox. Use only synthetic data until the organizers clarify the evaluation contract. Structural filtering is not a complete personal-data redactor.

The demo severity policy marks a verified threshold breach medium until the lag reaches twice its threshold, then high. False alarms have none. The confidence labels are heuristic and uncalibrated. The current system needs broader validation, especially simultaneous failures, missing telemetry, arbitrary graph shapes and previously unseen faults. No Level 2 operation is implemented. Even in Level 2 the product must stop at an advisory package for human review.

See SESSION_CHECKPOINT.md for the implementation record. Keep your contribution log and distinguish AI-assisted development from the model used during an investigation. Confirm applicable competition rules about external models, coding tools and the demo environment. Do not present this practice build as a completed submission.

[Event](https://unstop.com/hackathons/shaastra-fedex-hackathon-2027-iit-madras-1866058) · [Developer benefits](https://developers.google.com/profile/help/benefits) · [Gemini compatibility](https://ai.google.dev/gemini-api/docs/openai-compatibility)
