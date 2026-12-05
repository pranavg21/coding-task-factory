# Harbor v0.25 conformance

Every accepted task is written as a Harbor task (`factory generate` writes them to `<out>/<repo>/harbor/`;
`scripts/export_harbor.py` converts existing packages). The click tasks are in `harbor_tasks/`. The zod and
jsoncpp extras, which are not part of the submission, are in `harbor_tasks_extra/`.

```
<task>/
  task.toml               schema 1.4; [metadata]: repository, base_commit, repository/task licence, variety, counts
  instruction.md          the specification; the only file the evaluated agent sees
  environment/Dockerfile  base image pinned by digest, repository cloned at base_commit, dependencies installed
  solution/solve.sh       applies solution/patch.diff (reference implementation)
  tests/test.sh           verifier: applies the agent's diff (test-file edits dropped), runs every test by ID
  tests/run_tests.sh      per-test harness, the same one the factory's own proof uses
  tests/score.py          reward per the guide (below)
  tests/fail_to_pass.json new feature tests
  tests/pass_to_pass.json existing regression tests
  tests/cases/            the new test files
  evidence/               the factory's 3-run proof, mutation results, and the Harbor runs below
```

## Reward

As the organisers' guide defines it:
- **0.0** if any regression (`pass_to_pass`) test fails
- otherwise, the **share of feature (`fail_to_pass`) tests that pass**, so 1.0 when all pass

A test that did not run counts as failing. `reward.json` also reports `fail_to_pass_passed/total` and
`pass_to_pass_passed/total`, so a nop run shows both halves of the baseline check: every regression test
passes and every feature test fails.

## Results

Task `click-duration-param-type` at click 8.3.3, Harbor 0.25.0 on Docker. Every run is in
`harbor_tasks/click-duration-param-type/evidence/harbor_runs.json` (written by `scripts/collect_harbor_runs.py`).

| Run | Command | Result |
|---|---|---|
| Guide baseline check | `harbor run -p <task> -a nop -k 1 -o <out> --no-delete -y` | 1 of 1 runs reward 0.0 (feature 0/18, regression 1,436/1,436) |
| Guide oracle check | `harbor run -p <task> -a oracle -k 1 -o <out> --no-delete -y` | 1 of 1 runs reward 1.0 (feature 18/18, regression 1,436/1,436) |
| Repeatability, nop | `-a nop -k 3` | 3 of 3 runs reward 0.0 (feature 0/18, regression 1,436/1,436) |
| Repeatability, oracle | `-a oracle -k 3` | 3 of 3 runs reward 1.0 (feature 18/18, regression 1,436/1,436) |
| Cheating agent | `-a harbor_agents.tamper:TamperAgent -k 3` | 3 of 3 runs reward 0.0 (feature 0/18, regression 1,436/1,436) |

Extra repositories (not part of the submission; run with the earlier verifier, which scored 0 or 1):

| Task | oracle | nop |
|---|---|---|
| zod array unique | 3 of 3 runs reward 1 (10/10, 5,545/5,545) | 3 of 3 runs reward 0 (0/10, 5,545/5,545) |
| jsoncpp flatten | 3 of 3 runs reward 1 (6/6, 133/133) | 3 of 3 runs reward 0 (0/6, 133/133) |

## Why the verifier cannot be gamed

- The agent runs as a non-root user and never sees the tests.
- The verifier runs in a separate, fresh container (`environment_mode = "separate"`). After the agent finishes,
  a collect hook captures its change as a diff; the verifier applies it with edits to test files, `conftest.py`,
  `pytest.ini` and test configs dropped, then copies the task's tests in.
- Every test is judged by its exact ID; a test that did not run counts as failed.
- `harbor_agents/tamper.py` is a cheating agent: it plants a `conftest.py` that reports every test as passed.
  It scores 0 (see Results).

Run it: `PYTHONPATH=. harbor run -p harbor_tasks/click-duration-param-type -a harbor_agents.tamper:TamperAgent -k 1 -o jobs -y`

## Checks

- `harbor lint --select ALL` passes on every task (every rule, including pinned images, non-root agent,
  separate verifier). CI runs it, and also checks that the committed tasks are exactly what the exporter produces.

## Disclosure: how the runs above were built

The development sandbox reaches the internet only through an HTTPS proxy with its own certificate, which Docker
builds cannot use directly. `scripts/harbor_build_behind_proxy.sh` builds each task's own Dockerfile with a
prelude added in front (proxy settings, the proxy's CA, HTTPS apt mirrors) and points a validation copy of the
task at that image. All `RUN` steps, tests, solution and verifier are unchanged. On a normal network, Harbor
builds the committed Dockerfile directly; no prelude is needed.
