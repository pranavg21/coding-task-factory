# Coding Task Factory (Innodata AI Hackathon, Track 1)

Point the factory at **pallets/click** at release **8.3.3** and it generates feature-development tasks as
**Harbor v0.25** packages. Every task is proven by executed tests before it is accepted. Models propose and
write the tasks; only test results decide what ships.

- Design, assumptions, models and variation strategy: [docs/TECHNICAL.md](docs/TECHNICAL.md)
- Harbor packaging and validation results: [docs/HARBOR.md](docs/HARBOR.md)

## Status

| Part | State | Evidence |
|---|---|---|
| Pipeline: plan, spec, implementer, patch-blind test writer, judge and revise, mutation check, blind solve, Harbor export | Built; tested end to end with scripted model responses | `factory/`, `tests/test_generate.py`, `tests/test_gemini.py` |
| Live generation of 5 click tasks | **Not yet run**: needs a Gemini (or Anthropic) API key | `outputs/` once run |
| Harbor validation of the click task with the guide's commands | `nop` reward 0.0 (0/18 feature, 1,436/1,436 regression); `oracle` reward 1.0 (18/18, 1,436/1,436) | `harbor_tasks/click-duration-param-type/evidence/harbor_runs.json` |
| The three conditions on 3 fresh runs, judged per test, no flaky tests | Proven | `samples/gold/click-duration-param-type/evidence/` |
| Mutation testing | 7 of 8 planted bugs caught; the survivor only changes a help-text label | `samples/gold/click-duration-param-type/evidence/strength.json` |
| Verifier resists cheating | An agent that forces pytest results to "passed" scores 0 | `harbor_agents/tamper.py`, [docs/HARBOR.md](docs/HARBOR.md) |
| `harbor lint --select ALL`, unit tests | Pass in CI | `.github/workflows/ci.yml` |

The one click task so far, `click.Duration`, was written by hand as a calibration reference and run through
the same pipeline. It is labelled `human (gold)`, and it does not count as factory output.

## Requirements

- Python 3.11+ (the factory)
- Docker (running)
- Harbor `pip install "harbor==0.25.*"` on PATH
- Git
- A Google AI Studio key in `GEMINI_API_KEY` (or an Anthropic key with `--provider anthropic`)

## Run it

```bash
pip install -e ".[dev]" -c constraints.txt
pytest -q                                                    # factory unit tests

bash environments/setup.sh click work/click                  # click 8.3.3 + pytest 9.0.2 in work/click/.venv
export GEMINI_API_KEY=...                                    # kept in the environment, never in files
factory models                                               # models this key can use
factory generate --repo click --checkout work/click --n 5 --seed 42 \
    --python work/click/.venv/bin/python --mode record --out outputs
factory report --outputs outputs --out report/index.html
```

`factory generate` writes, for each accepted task:
- `outputs/pallets-click/<task>/`: the proof package, with evidence and logs
- `outputs/pallets-click/harbor/<task>/`: the Harbor task

It also writes `outputs/pallets-click/funnel.json`, with every candidate and why it was accepted or rejected.
`--mode replay` rebuilds the same packages from `recordings/` without calling the model.

## Validate a task with Harbor (the organisers' matrix)

```bash
harbor run -p harbor_tasks/click-duration-param-type -a nop    -k 1 -o jobs --no-delete -y   # expect 0.0
harbor run -p harbor_tasks/click-duration-param-type -a oracle -k 1 -o jobs --no-delete -y   # expect 1.0
```

The reward follows the guide:
- 0.0 if any regression test fails
- otherwise, the share of feature tests that pass

`reward.json` also reports the passed and total counts for both test lists.

## Task package (Harbor v0.25)

```text
<task>/
├── task.toml               # [metadata]: repository, base_commit (40 chars), licence, variety, test counts
├── instruction.md          # the only file the evaluated AI system sees
├── environment/Dockerfile  # image pinned by digest; click cloned at base_commit; pip install -e . pytest==9.0.2
├── solution/
│   ├── solve.sh            # applies patch.diff
│   └── patch.diff          # reference implementation; never touches existing tests
├── tests/
│   ├── test.sh             # verifier: applies the agent's diff without test-file edits, runs every test by ID
│   ├── run_tests.sh        # per-test harness (the same one the factory's proof uses)
│   ├── score.py            # writes /logs/verifier/reward.txt and reward.json
│   ├── fail_to_pass.json   # new feature tests
│   ├── pass_to_pass.json   # existing regression tests
│   └── cases/              # the new test files, laid out as they belong in the repository
├── metadata.json           # variety cell, difficulty, provenance (models used)
└── evidence/               # 3-run proof, mutation results, Harbor runs, gzip logs
```

## Repository layout

| Path | What |
|---|---|
| `factory/` | the pipeline (stages in `factory/pipeline/generate.py`) |
| `harbor_tasks/` | click tasks in Harbor format (the submission's sample outputs) |
| `samples/gold/` | the same tasks as proof packages with full evidence |
| `gold/` | hand-written calibration tasks (inputs to `scripts/build_gold_task.py`) |
| `harbor_agents/tamper.py` | cheating agent used to test the verifier |
| `samples/extra/`, `harbor_tasks_extra/` | one hand-built zod task and one jsoncpp task, showing the adapters for the other two repositories; not part of the submission |
| `manual_interventions.json` | every manual edit to generated output (target 0) |

## Tools and models used

- **Pipeline roles:** Gemini through Google AI Studio (default `gemini-2.5-pro`, set with `GEMINI_MODEL`), or Claude
  through the Anthropic API.
- **Building the factory:** Claude Code was used as a coding assistant.
- **Other components:** Harbor 0.25, pytest, Docker, the google-genai and anthropic SDKs, pydantic, typer.

Details are in [docs/TECHNICAL.md](docs/TECHNICAL.md).
