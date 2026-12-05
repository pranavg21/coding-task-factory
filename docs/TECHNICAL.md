# Technical explanation

Coding Task Factory reads one supplied repository at a pinned commit and produces feature-development task
packages in Harbor v0.25 format. A task is accepted only after its tests have been executed and have shown
the required pattern. A model's opinion is never enough.

## 1. Chosen repository and starting commit

| | |
|---|---|
| Repository | [pallets/click](https://github.com/pallets/click) (Python, pytest) |
| Starting commit | release tag `8.3.3`, `c06d2d0a6aee6bcc50bd8257be2a4a592f4e75d0` (recorded in every `task.toml` as `base_commit`) |
| Licence | BSD-3-Clause (recorded in every `task.toml`) |
| Test runner | pytest 9.0.2, the version click locks in `uv.lock` at this commit |
| Existing tests at this commit | 1,436 pass on 3 consecutive untouched runs (1 excluded, see below) |

**Why click:**
- It has the smallest, fastest environment (`pip install -e .`, `pytest`), so every task can be proven 3
  times and built in Docker quickly. That speed is what makes repeated validation affordable.
- Click also has a wide surface for realistic features (parameter types, options, help formatting, shell
  completion, testing utilities).

**Why the release tag:** the guide prefers a release tag. Click's `main` was 355 commits ahead of 8.3.3, and
`main` is not a release.

**Excluded test:** `tests/test_chain.py::test_group_chaining` did not pass on all 3 untouched runs, so it is
not in the regression list. It is listed in each task's `evidence/proof.json` under `excluded_baseline_tests`.

**Other repositories:** the factory also has adapters for zod (Vitest) and jsoncpp (jsontest). One hand-built
task for each is in `samples/extra/` and `harbor_tasks_extra/`. They show the design is not tied to Python;
they are not part of the submission.

## 2. Pipeline

```
checkout at base_commit
  -> 1 baseline       run the untouched suite 3 times; only tests passing every time become PASS_TO_PASS
  -> 2 variety cells  choose N distinct (task type x change pattern x scope) cells from a seed
  -> 3 plan           the planner explores the repository and proposes one task per cell;
                      near-duplicates of earlier tasks are rejected before any further spend
  -> 4 spec           instruction.md with required sections and an exact interface contract
  -> 5 two agents     Agent A writes the implementation; Agent B writes the tests from the spec alone,
                      in a separate copy, without seeing Agent A's code
  -> 6 assemble       patch guard, discover the new test IDs, package, prove on 3 fresh copies
  -> 7 revise         after a failed proof a judge decides whether the code, the tests or the spec is wrong;
                      that part is regenerated (at most 2 rounds)
  -> 8 strength       planted bugs (mutants of the reference patch) must make the new tests fail
  -> 9 blind solve    an agent given only instruction.md must pass the tests, or the failure must be judged
                      the agent's own; a spec judged at fault rejects the task
  -> 10 Harbor        write the Harbor task; funnel.json records every candidate's fate and reason
```

Code: `factory/pipeline/generate.py` (stages), `factory/pipeline/assemble.py` (6),
`factory/agents/roles.py` (the model roles), `factory/adapters/harbor_packager.py` (10).

## 3. Design decisions

1. **Executed tests decide; models propose.** The planner, spec writer, implementer, test writer, judge and
   blind solver are all models. Acceptance, though, comes only from test results judged one test ID at a time. A
   test that did not run counts as failed. The exit code is never used.
2. **The test writer never sees the implementation.** Tests written from the spec alone check the spec, not
   one implementation's quirks. When the proof fails, the judge decides which side to regenerate.
3. **Three runs, zero tolerance for flakiness.** A test whose result differs between runs rejects the task.
4. **Patch guard.** A reference patch may not edit, delete or rename existing tests, test configuration or
   test directories at any depth. It also may not add skips, deselects or shell calls. Both sides of every
   diff header are checked (`factory/sandbox/patch_guard.py`).
5. **Variety is planned, then checked.** Cells spread over 7 change patterns × 2 task types × 3 scopes
   before any repetition. A candidate whose spec is too similar to an accepted task (word-vector cosine
   ≥ 0.72, or the average of that similarity and the overlap in touched files ≥ 0.65 with file overlap ≥ 0.75) is rejected
   (`factory/verifier/variety_scorer.py`).
6. **Feature work only.** Task types are `new_feature` and `feature_change`. Bug fixes are out of scope, and the
   planner is told the feature must not already exist in the repository or upstream.
7. **The Harbor verifier cannot be gamed.**
   - The agent runs as a non-root user and never sees the tests.
   - The verifier runs in a separate, fresh container. The agent's change reaches it as a diff, and edits to
     test files, `conftest.py` and test configuration are dropped before it is applied.
   - A cheating agent (`harbor_agents/tamper.py`) plants a `conftest.py` that reports every test as passed. It
     scores 0.
8. **Reproducible.**
   - Base images are pinned by digest, the repository by commit, and pytest by version.
   - Every model call is recorded, and `--mode replay` rebuilds identical packages without API calls.
   - `SOURCE_DATE_EPOCH` fixes timestamps.

## 4. Assumptions

- The starting commit's test suite is the contract: a test that does not pass on 3 untouched runs is not
  used as a regression test, and is listed.
- Feature tests may only be new files. Existing test files are never modified, so the regression list stays
  exactly the repository's own tests.
- Tests need no network access and no credentials. The planner is told so, and the verifier's tests run
  offline in the container.
- A task the blind solver fails is still kept, marked hard, when the judge attributes the failure to the
  solver rather than the spec.

## 5. Validation evidence

| Check | Where |
|---|---|
| Harbor nop and oracle with the guide's commands, plus 3 attempts each and a cheating agent | `harbor_tasks/<task>/evidence/harbor_runs.json`, [HARBOR.md](HARBOR.md) |
| The three conditions on 3 fresh runs, per test ID, with gzip logs of all 9 executions | `samples/gold/<task>/evidence/proof.json`, `evidence/logs/` |
| Mutation testing: planted bugs must fail the new tests; survivors are listed, not hidden | `samples/gold/<task>/evidence/strength.json` |
| Every candidate, accepted or rejected, with stage and reason | `outputs/<repo>/funnel.json` |
| `harbor lint --select ALL` and factory unit tests | CI (`.github/workflows/ci.yml`) |

## 6. Reused components

| Component | Use |
|---|---|
| Harbor 0.25 | task format, Docker execution, `oracle` and `nop` agents, lint |
| pytest 9.0.2 | click's own test runner, run inside the task container |
| SWE-bench conventions | `FAIL_TO_PASS` / `PASS_TO_PASS` lists |
| google-genai SDK | Gemini calls (default provider) |
| anthropic SDK | Claude calls (alternative provider) |
| pydantic, typer, rich, tomli-w | schemas, command line, output, TOML writing |
| Docker images `ubuntu:24.04`, `node:22-bookworm` | task environments, pinned by digest |

The tool loop, agent workspaces, patch guard, proof runner, mutation checker, variety scorer, Harbor exporter
and report are the factory's own code.

## 7. Models and tools

| Role | Model |
|---|---|
| All pipeline roles (planner, spec writer, Agent A, Agent B, judge, blind solver) | Gemini via Google AI Studio; default `gemini-2.5-pro`, set with `GEMINI_MODEL` (`factory models` lists what the key can use) |
| Alternative provider | Claude via the Anthropic API (`--provider anthropic`) |
| Building the factory itself | Claude Code (Anthropic) was used as a coding assistant |

The model used for each task is recorded in its `metadata.json` (`provenance`). Every request and response is
saved under `recordings/` with a hash of the request.

## 8. Manual fixes (disclosed)

- **Gold tasks are hand-written.** The tasks in `gold/` (click Duration; zod and jsoncpp extras) were written by
  hand as calibration references. They run through the same assemble-and-prove pipeline, but they are not
  factory output and are labelled `human (gold)` in their provenance.
- **Gold patch rebased by hand.** Moving click from `main` to 8.3.3, the Duration patch's import block conflicted.
  It was resolved by hand, and `ParamType[timedelta]` became `ParamType` because `ParamType` is not generic
  in 8.3.3. The patch was then re-proven from scratch.
- **Generated output.** `manual_interventions.json` lists every manual edit to generated tasks. The target is 0.
- **Sandbox-only build prelude.** The development machine reaches the internet only through an HTTPS proxy.
  To build images there, `scripts/harbor_build_behind_proxy.sh` adds proxy settings in front of the unchanged
  Dockerfile ([HARBOR.md](HARBOR.md#disclosure-how-the-runs-above-were-built)). No task file is changed.

## 9. Limitations

- Live generation needs a model key. Until a run is recorded, the only accepted click task is the gold one, so
  the five-task variation requirement is not yet demonstrated by generated output.
- The mutation checker uses simple operator rules; it measures test strength, it does not prove it.
- The excluded baseline test is excluded, not fixed.
