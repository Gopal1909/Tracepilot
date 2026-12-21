# TracePilot

**TracePilot investigates incidents in a simulated shipment data platform.** It checks whether an alert is real, follows the affected batch through connected services, and shows the records behind its diagnosis. If the evidence falls short, it explains what is missing. The investigator is read-only.

[Quick start](#quick-start) · [First investigation](#first-investigation) · [User guide](docs/GUIDE.md) · [Evaluation](docs/EVALUATION.md) · [Code map](#code-map)

## Quick start

Use **`team-progress`** for the complete Level 1 project. A fresh checkout needs Git and Python 3.10+ with the standard SQLite module. The default demo runs locally without package installation, API keys or cloud services.

```sh
git clone --branch team-progress --single-branch https://github.com/Gopal1909/Tracepilot.git
cd Tracepilot
python -B service.py
```

Open **[127.0.0.1:8766](http://127.0.0.1:8766/)** on the same computer. Keep the terminal open. Press **Ctrl+C** to stop. On Windows, use `py -3.13 -B service.py` if `python` selects an older installation and Python 3.13 is installed.

<details>
<summary>Already have a local copy?</summary>

Save local edits first. From an existing clone, update the shared branch without overwriting local commits.

```sh
git fetch origin
git switch team-progress
git pull --ff-only origin team-progress
python -B service.py
```

If Git reports that the branches have diverged, review the differences with your teammate before integrating them.

</details>

## First investigation

1. Open **Live monitoring → Setup**. Use seed **17**, speed **5×** and **Schedule random faults**. Choose **Restart healthy**.
2. Watch for about 45 seconds. The tracking API begins returning errors while shipments fall behind. TracePilot opens separate investigations automatically.
3. Open **Inspect report** for the delivery delay. Check the lease count and server sessions. The application has used all its database connections while the database still has spare capacity.
4. Withdraw **Operation counters**. The evidence still confirms the delay, but the explanation loses support. Restore the evidence and check **Incident history** after the simulator recovers.

The simulator ends faults on a timer. TracePilot observes recovery and never applies a fix.

## Choose a mode

| Mode | What to try | How it runs |
| --- | --- | --- |
| **Live monitoring** | Watch detection, investigation and recovery on 11 connected components. | Continuous, offline rules |
| **New investigation** | Select a fresh synthetic case or load a [validated JSON snapshot](docs/GUIDE.md#use-a-json-snapshot). | Offline by default. Optional Gemini guidance for synthetic cases only |
| **Recorded demonstration** | Explore 11 saved examples, compare replay results and withdraw evidence. | Offline playback |

For a shareable offline walkthrough, run `python -B dashboard.py` and open `output/dashboard.html` in a browser with JavaScript enabled. The HTML includes its evidence. Share only sanitized examples. Live monitoring requires the local Python service.

## Why the same alert can have different causes

A shipment job reads 120 rows, reports success and writes nothing. Did the filter change, did the incoming data change, or did both change? Open **Recorded demonstration → Joint contributors → Replay lab** to compare the same batches under both filters.

| Batch | Previous filter | Current filter |
| --- | ---: | ---: |
| Previous input | 120 observed | 35 replayed |
| Current input | 85 replayed | 0 observed |

Changing only the filter loses **85 rows** on either batch. Changing only the input loses **35 rows** under either filter. In this example the two losses add up to all 120 rows. [How replay handles interactions](docs/AUDIT.md#mathematical-interpretation)

## What the monitor covers

The detector watches **delivery delay, partial delivery loss, tracking errors and tracking latency**. It checks direct measurements and follows dependencies valid at the time of each event. CPU and database counters help explain a delay. A spike alone does not establish the cause.

| Area | Simulated failures |
| --- | --- |
| Services and access | API outages, rate limits, authentication failures, permission refusals and service discovery failures |
| Infrastructure | CPU saturation, network latency, timeouts, refused database connections and exhausted connection pools |
| Data pipeline | Schema changes, changed filters, input drift and partial write loss |

The simulator also exercises concurrent incidents, stale alerts and missing evidence. The [guide](docs/GUIDE.md#live-monitoring) explains the limits of the simulation and how to try each fault.

## Verify locally

Run these commands from the project root.

```sh
python -B -m unittest -v
python -B -m evaluation.evaluate_monitor
```

The development suite has **206 tests**. In 72 scripted monitoring trials, the detector found 60 of 60 expected incidents. Verification dismissed three additional stale alerts. The diagnosis matched all 54 attributable cases and withheld a cause in six cases with insufficient evidence. [Methodology and limitations](docs/EVALUATION.md#measurement-protocol-and-results)

These results describe synthetic development scenarios. Production telemetry, organizer holdouts and live model performance remain unverified. Continuous monitoring and external uploads always use offline rules. [Optional Gemini setup and request limits](docs/GUIDE.md#optional-gemini-console)

## Code map

| Location | Start here |
| --- | --- |
| [service.py](service.py) · [dashboard.py](dashboard.py) | Start the local console or generate the portable gallery |
| [tracepilot/](tracepilot/) | Simulator, detector, investigation loop, model planner, replay and evidence verification |
| [web/](web/) | Console, monitoring and report templates, plus the report schema |
| [evaluation/](evaluation/) | Development scenarios, benchmark runners and scoring |
| [tests/](tests/) | Unit, integration and optional browser checks |
| [docs/](docs/) | [Walkthrough](docs/GUIDE.md), [architecture](docs/GUIDE.md#investigation-architecture), [evaluation protocol](docs/EVALUATION.md) and [development history](docs/SESSION_CHECKPOINT.md) |

Use `team-progress` for shared work. Keep credentials, private answer keys, caches and generated reports out of Git. Model calls require explicit authorization. See the [project workflow](AGENTS.md) before publishing.

Built for the [IIT Madras FedEx SMART Center Hackathon](https://unstop.com/hackathons/shaastra-fedex-hackathon-2027-iit-madras-1866058). All examples use synthetic data.
