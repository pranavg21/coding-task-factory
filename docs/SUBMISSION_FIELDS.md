# Submission fields (Hack2skill prototype form)

Limit: 1,024 characters each. Character counts are checked by the command at the bottom.

## Prototype Brief

BRIEF_START
An automated Coding Task Factory for pallets/click at release 8.3.3. It reads the repository and produces feature-development tasks as Harbor v0.25 packages, each proven by executed tests. AI agents plan tasks across task type, change pattern and scope, and near-duplicates are rejected. A spec writer fixes an exact interface. One agent writes the reference patch; another writes tests from the spec without seeing that patch. A judge decides what to regenerate when a proof fails. A task is accepted only if, on 3 fresh runs judged test by test, its new tests fail before the patch and pass after it while all 1,436 existing tests keep passing. Flaky tests or edits to existing tests reject it. Planted bugs must break the new tests, and a blind agent given only the spec must solve it. In Harbor, nop scores 0.0 and oracle 1.0. A cheating agent scores 0 because the verifier runs in a separate container and drops test-file edits. Every model call is recorded for exact replay.
BRIEF_END

## Technology Stack

STACK_START
Pipeline: Python 3.11+, Pydantic schemas, Typer CLI, dependencies pinned in constraints.txt. Models: Gemini via Google AI Studio (google-genai SDK) in our own tool loop, which records every request and response for exact replay; Claude via the Anthropic API as an alternative. Claude Code was used as a coding assistant to build the factory. Target: pallets/click 8.3.3 (c06d2d0), pytest 9.0.2 as locked by click. Task format: Harbor 0.25 (task.toml with base_commit and licence, instruction.md, environment/Dockerfile pinned by digest, solution/solve.sh and patch.diff, tests/test.sh, fail_to_pass.json, pass_to_pass.json). Execution: Docker; agent runs as non-root; verifier in a separate container. Evidence: proof.json, mutation results, Harbor run results and gzip logs per task, funnel.json, HTML report. Quality: GitHub Actions running the factory tests and harbor lint --select ALL. Adapters also exist for zod (Vitest) and jsoncpp (jsontest).
STACK_END

```bash
python3 -c "import re;s=open('docs/SUBMISSION_FIELDS.md').read();[print(k,len(re.search(k+'_START\n(.*?)\n'+k+'_END',s,re.S).group(1))) for k in ('BRIEF','STACK')]"
```
