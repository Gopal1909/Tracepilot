# TracePilot implementation record

The original folder was renamed in place to D:\Projects\TracePilot. The earlier pause notes below are historical. No organizer interface or Git metadata was present.

## Completed after resuming

Codex assisted with implementation, test design and documentation. Runtime evaluation used offline rules. Protocol checks used scripted responses, including a loopback server. No authenticated provider was tested.

- lab.py and demo.py add joint and retry exercises. probe.py reports unavailable reads. investigation.py separates signal and evidence adapters and derives redacted observations.
- planner.py validates optional rankings and records request outcomes. engine.py checks temporal paths, linked recovery and both dimensions of replay. view.html shows the matrix, rankings and supporting records.
- test_revision.py adds regression and adversarial checks. test_investigator.py extends the original case expectations. evaluate.py scores development fixtures. stub_demo.py demonstrates revision. smoke.py requires explicit live opt-in.
- 45 tests passed. See output/verification/tests.txt and evaluation.json. Nine offline demos and the scripted report were checked with a local JavaScript DOM stub. No visual browser review or hidden evaluation was performed.

## Historical pause notes

Read CODEX_NEXT.txt and README.md before resuming. Work in D:\Projects\TracePilot only. No Git metadata was present. No additional organizer brief or sample interface was in this repository. No installs, external model calls, pushes or submissions.

## Completed before pause

- Inspected source, schema, existing reports and tests. Default Python is 3.7. Used existing Python 3.13.12 with -B and D: temporary/cache paths.
- Baseline ran 28 tests, all passed. Offline demo produced 120 versus 0 passes with 4 evidence reads and 0 model calls. Baseline saved under output\20261217T072423-548711Z.
- Wrote test_revision.py first and ran it against unchanged implementation. See output\regression-before.txt. 12 test methods, 4 failures and 11 errors including subtests. Incorrect attribution with two factors, inconsistent productive count, late dependency and invalid histogram. Missing adapters, cases, stub protocol and missing-source handling. Same-instant conflict test passed by ordering, also check reversed order.
- Began simulator work in lab.py for joint and retry. Added demo.py case flags and child temp environment. Extended expected outcomes in test_investigator.py. These edits are saved but untested. No solver changes yet.

## Resume

Use PowerShell from this directory. Keep the following settings process-local.

    $env:PATH="C:\Users\prani\AppData\Local\Programs\Python\Python313;"+$env:PATH
    $env:TEMP=$env:TMP=$env:TMPDIR=$env:PYTHONPYCACHEPREFIX=$env:PIP_CACHE_DIR='D:\Projects\TracePilot\output'
    $env:PYTHONDONTWRITEBYTECODE='1'
    python -B -m unittest -v

