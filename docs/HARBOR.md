# Harbor v0.25 conformance

Every accepted task is written as a Harbor task (`factory generate` writes them to `<out>/<repo>/harbor/`;
`scripts/export_harbor.py` converts existing packages). The three gold tasks are in `harbor_tasks/`.

```
<task>/
  task.toml               schema 1.4; [metadata] holds the repository, pinned commit, variety and test counts
  instruction.md          the specification the agent receives
  environment/Dockerfile  base image pinned by digest, repository cloned at its pinned commit, dependencies installed
  solution/solve.sh       applies solution/patch.diff (reference implementation)
  tests/test.sh           verifier: applies the agent's diff (test-file edits dropped), runs every test by ID
  tests/run_tests.sh      per-test harness, the same one the factory's own proof uses
  tests/score.py          reward 1 only if every FAIL_TO_PASS and PASS_TO_PASS test passed
  tests/test_ids.json     the FAIL_TO_PASS and PASS_TO_PASS lists
  evidence/               the factory's 3-run proof, and the Harbor runs below
```

## The three conditions, in Harbor

| Condition | Harbor run | Expected |
|---|---|---|
| 1. Baseline pass | `-a nop` | every PASS_TO_PASS test passes |
| 2. Solution pass | `-a oracle` | reward 1 |
| 3. Feature failure | `-a nop` | every FAIL_TO_PASS test fails, reward 0 |

`reward.json` reports `reward` plus `fail_to_pass_passed/total` and `pass_to_pass_passed/total`, so one nop run
shows Conditions 1 and 3 together.

## Results (Harbor 0.25.0, Docker, 3 attempts each)

| Task | oracle | nop | cheating agent |
|---|---|---|---|
| click Duration | 3/3 reward 1 (18/18, 2628/2628) | 3/3 reward 0 (0/18, 2628/2628) | 3/3 reward 0 |
| zod array unique | 3/3 reward 1 (10/10, 5545/5545) | 3/3 reward 0 (0/10, 5545/5545) | not run |
| jsoncpp flatten | 3/3 reward 1 (6/6, 133/133) | 3/3 reward 0 (0/6, 133/133) | not run |

Per-run results: `harbor_tasks/<task>/evidence/harbor_runs.json`.

## Why the verifier cannot be gamed

- The agent runs as a non-root user and never sees the tests.
- The verifier runs in a separate, fresh container (`environment_mode = "separate"`). After the agent finishes,
  a collect hook captures its change as a diff; the verifier applies it with edits to test files, `conftest.py`,
  `pytest.ini` and test configs dropped, then copies the task's tests in.
- Every test is judged by its exact ID; a test that did not run counts as failed.
- `harbor_agents/tamper.py` is a cheating agent: it plants a `conftest.py` that reports every test as passed.
  It scores 0 on all 3 attempts.

Run it: `PYTHONPATH=. harbor run -p harbor_tasks/click-duration-param-type -a harbor_agents.tamper:TamperAgent`

## Checks

- `harbor lint --select ALL` passes on all three tasks (every rule, including pinned images, non-root agent,
  separate verifier). CI runs it, and also checks that the committed tasks are exactly what the exporter produces.

## Disclosure: how the runs above were built

The development sandbox reaches the internet only through an HTTPS proxy with its own certificate, which Docker
builds cannot use directly. `scripts/harbor_build_behind_proxy.sh` builds each task's own Dockerfile with a
prelude added in front (proxy settings, the proxy's CA, HTTPS apt mirrors) and points a validation copy of the
task at that image. All `RUN` steps, tests, solution and verifier are unchanged. On a normal network, Harbor
builds the committed Dockerfile directly; no prelude is needed.
