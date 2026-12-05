"""Export a proven task as a Harbor v0.25 task (the organisers' required format).

    <task>/
      task.toml               Harbor schema 1.4: [task], [metadata] (repository, pinned commit, variety), timeouts
      instruction.md          the specification given to the agent
      environment/Dockerfile  the supplied repository at its pinned commit, dependencies installed, in /app
      solution/solve.sh       applies solution/patch.diff (the reference implementation) to /app
      solution/patch.diff
      tests/test.sh           runs in a separate, fresh verifier container: applies the agent's change
                              (captured as a diff, with any edits to test files dropped), copies the task's
                              tests in, runs every PASS_TO_PASS and FAIL_TO_PASS test by ID and writes
                              /logs/verifier/reward.txt (1 or 0) and reward.json (per-group metrics)
      tests/run_tests.sh      the per-test harness (same as the factory's own proof)
      tests/score.py          judges each test ID individually, exactly like the factory's proof runner
      tests/fail_to_pass.json the new feature tests (SWE-bench style)
      tests/pass_to_pass.json the existing regression tests that must keep passing
      tests/cases/...         the new test files, laid out as they belong in the repository

The agent runs as a non-root user and never sees the tests; the verifier runs in its own container, so
nothing the agent leaves behind (edited tests, stray processes, a modified test runner) can affect the score.
Base images are pinned to digests and the repository to its commit, so every build is the same.

Reward (the organisers' formula): 0.0 if any regression test fails; otherwise the share of feature tests that
pass, so 1.0 when all of them pass. The validation matrix:
  oracle agent (applies the reference patch) -> reward 1.0
  nop agent (changes nothing)                -> reward 0.0, with every regression test still passing
"""
from __future__ import annotations

import json
import stat
from pathlib import Path

import tomli_w

from factory.adapters.harness import render_run_tests_sh
from factory.adapters.swebench_packager import write_lf
from factory.schemas import ProofMatrix, TaskMetadata, TaskToml

ORG = "playmakers"
# Licence of each supplied repository (from its LICENSE file). A task's patch and tests are derived from the
# repository, so the task is released under the same licence.
LICENSES = {
    "https://github.com/pallets/click": "BSD-3-Clause",
    "https://github.com/colinhacks/zod": "MIT",
    "https://github.com/open-source-parsers/jsoncpp": "MIT",
}
SETUP = {
    "pytest": """FROM ubuntu:24.04@sha256:261d8cb462e9e7dba34577fd5e443220b1d9cc650157958bbab4523a5c5124e2
# less: click's pager tests call it, so it is part of the environment the baseline was measured in.
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates python3 python3-venv less \\
 && rm -rf /var/lib/apt/lists/*
RUN git clone {source} /app && git -C /app checkout --quiet {sha}
WORKDIR /app
# pytest 9.0.2 is the version click pins in its uv.lock at this commit.
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -e . pytest==9.0.2
ENV PATH=/opt/venv/bin:$PATH
""",
    "vitest": """FROM node:22-bookworm@sha256:7c400d78797d8cbe3f6bb21d2227b86af4cd24b0014cc9f62ff989cc16de988e
RUN npm install -g pnpm@10.12.1
RUN git clone {source} /app && git -C /app checkout --quiet {sha}
WORKDIR /app
# Zod is built with the Nub package manager, which is not on npm. Its lockfile is in pnpm format, so pnpm
# installs the same dependencies after two environment-only adjustments (a pnpm-workspace.yaml listing
# packages/*, and package-manager-strict=false). The docs package's postinstall calls nub and is not needed.
RUN printf 'packages:\\n  - "packages/*"\\n' > pnpm-workspace.yaml \\
 && (pnpm install --no-frozen-lockfile --config.package-manager-strict=false || true) \\
 && git checkout -- pnpm-lock.yaml && test -x node_modules/.bin/vitest
""",
    "jsontest": """FROM ubuntu:24.04@sha256:261d8cb462e9e7dba34577fd5e443220b1d9cc650157958bbab4523a5c5124e2
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates cmake ninja-build g++ python3 \\
 && rm -rf /var/lib/apt/lists/*
RUN git clone {source} /app && git -C /app checkout --quiet {sha}
WORKDIR /app
# Build once so the verifier's build is incremental.
RUN cmake -S . -B build-factory -G Ninja -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_POST_BUILD_UNITTEST=OFF \\
    -DJSONCPP_WITH_PKGCONFIG_SUPPORT=OFF -DBUILD_SHARED_LIBS=OFF && ninja -C build-factory
""",
}
# Files the image build itself creates (build trees, workspace files) are marked as ignored, so the diff
# captured after the agent runs contains only the agent's own changes. The tracked tree must be clean.
AGENT_USER = """RUN git config --system safe.directory '*' \\
 && git ls-files --others --exclude-standard >> .git/info/exclude && git diff --quiet HEAD \\
 && useradd --create-home --uid 1001 agent && chown -R agent:agent /app
"""
# Changes to these paths are dropped before the agent's diff is applied in the verifier: the agent must
# not be able to weaken or replace the tests it is graded by.
TEST_PATHS = {
    "pytest": ["tests/*", "*/tests/*", "*conftest.py", "pytest.ini", "tox.ini", "setup.cfg"],
    "vitest": ["*/tests/*", "*__tests__/*", "*.test.ts", "*.test-d.ts", "*vitest.config.*", "*vitest.workspace.*"],
    "jsontest": ["src/test_lib_json/*", "test/*", "*CMakeLists.txt"],
}
CAPTURE = ("cd /app && git add -A && git diff --cached --binary HEAD > /logs/artifacts/agent.diff; "
           "git reset -q")
TIMEOUTS = {"pytest": (900.0, 1800.0), "vitest": (2400.0, 3600.0), "jsontest": (1200.0, 2400.0)}

SOLVE_SH = """#!/bin/bash
# Reference solution: apply the reference patch to the repository in /app.
set -euo pipefail
cd /app
git apply --whitespace=nowarn /solution/patch.diff
"""

TEST_SH = """#!/bin/bash
# Verifier (fresh container): apply the agent's change without any test-file edits, then run every
# existing (PASS_TO_PASS) and new (FAIL_TO_PASS) test by ID and score each one.
mkdir -p /logs/verifier
cd /app
if [ -s /logs/artifacts/agent.diff ]; then
  git apply --whitespace=nowarn {excludes} /logs/artifacts/agent.diff \\
    || echo "agent diff did not apply" >> /logs/verifier/test_output.log
fi
bash /tests/run_tests.sh /app all >> /logs/verifier/test_output.log 2>&1
python3 /tests/score.py /logs/verifier/test_output.log /tests /logs/verifier
"""

SCORE_PY = '''"""Score a verifier run test by test.

Reward: 0.0 if any regression (PASS_TO_PASS) test fails; otherwise the share of feature (FAIL_TO_PASS) tests
that pass. Reads the harness's normalised lines ("PASSED <id>", "FAILED <id>", ...); a test that never ran
counts as not passing. Writes reward.txt and reward.json (with per-group counts) for Harbor.
"""
import json
import re
import sys
from pathlib import Path

LINE = re.compile(r"^(PASSED|FAILED|ERROR|XFAIL|XPASS) (.+)$")
log, tests_dir, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
ids = {name: json.loads((tests_dir / f"{name.lower()}.json").read_text(encoding="utf-8"))
       for name in ("FAIL_TO_PASS", "PASS_TO_PASS")}
known = set(ids["FAIL_TO_PASS"]) | set(ids["PASS_TO_PASS"])
status = {}
for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
    match = LINE.match(line.lstrip().rstrip("\\r\\n"))
    if not match:
        continue
    state, rest = match.groups()
    if rest not in known:  # a failure line may carry " - <message>"
        hits = [k for k in known if rest.startswith(k + " - ")]
        if not hits:
            continue
        rest = max(hits, key=len)
    status[rest] = state
f2p = sum(status.get(t) == "PASSED" for t in ids["FAIL_TO_PASS"])
p2p = sum(status.get(t) == "PASSED" for t in ids["PASS_TO_PASS"])
if p2p < len(ids["PASS_TO_PASS"]):
    reward = 0.0
else:
    reward = round(f2p / len(ids["FAIL_TO_PASS"]), 6) if ids["FAIL_TO_PASS"] else 0.0
(out / "reward.txt").write_text(f"{reward}\\n")
(out / "reward.json").write_text(json.dumps({
    "reward": reward,
    "fail_to_pass_passed": f2p, "fail_to_pass_total": len(ids["FAIL_TO_PASS"]),
    "pass_to_pass_passed": p2p, "pass_to_pass_total": len(ids["PASS_TO_PASS"]),
}) + "\\n")
print(f"reward={reward} FAIL_TO_PASS {f2p}/{len(ids['FAIL_TO_PASS'])} PASS_TO_PASS {p2p}/{len(ids['PASS_TO_PASS'])}")
'''


def _exec(path: Path) -> None:
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def write_harbor_task(output_dir: Path, task_toml: TaskToml, instruction_md: str, patch_diff: str,
                      test_files: dict[str, str], metadata: TaskMetadata, proof: ProofMatrix) -> Path:
    framework = task_toml.test_framework
    verifier_timeout, agent_timeout = TIMEOUTS[framework]
    task_dir = output_dir / task_toml.task_id
    config = {
        "schema_version": "1.4",
        "artifacts": [],
        "task": {"name": f"{ORG}/{task_toml.task_id}", "version": "1.0.0", "description": metadata.title,
                 "authors": [], "keywords": [task_toml.repo_id, task_toml.language, metadata.variety.task_type.value,
                                             metadata.variety.change_pattern.value]},
        "metadata": {"repository": task_toml.repo_source, "base_commit": task_toml.pinned_version,
                     "repository_license": LICENSES.get(task_toml.repo_source, "see repository"),
                     "task_license": LICENSES.get(task_toml.repo_source, "see repository"),
                     "language": task_toml.language, "test_framework": framework,
                     "task_type": metadata.variety.task_type.value,
                     "change_pattern": metadata.variety.change_pattern.value,
                     "scope": metadata.variety.scope.value, "difficulty": metadata.difficulty,
                     "fail_to_pass_count": len(proof.FAIL_TO_PASS), "pass_to_pass_count": len(proof.PASS_TO_PASS),
                     "created_at": task_toml.created_at},
        "verifier": {"timeout_sec": verifier_timeout, "environment_mode": "separate", "env": {},
                     "collect": [{"command": CAPTURE, "timeout_sec": 300.0}]},
        "agent": {"timeout_sec": agent_timeout, "user": "agent"},
        "environment": {"network_mode": "public", "build_timeout_sec": 2400.0, "os": "linux", "mcp_servers": [],
                        "env": {}},
        "solution": {"env": {}},
    }
    write_lf(task_dir / "task.toml", tomli_w.dumps(config))
    write_lf(task_dir / "instruction.md", instruction_md)
    write_lf(task_dir / "environment" / "Dockerfile",
             SETUP[framework].format(source=task_toml.repo_source, sha=task_toml.pinned_version) + AGENT_USER)
    write_lf(task_dir / "solution" / "patch.diff", patch_diff)
    write_lf(task_dir / "solution" / "solve.sh", SOLVE_SH)
    _exec(task_dir / "solution" / "solve.sh")
    for rel, content in test_files.items():
        rel_path = Path(rel)
        if rel_path.is_absolute() or ".." in rel_path.parts:
            raise ValueError(f"Test file path must stay inside the repository: {rel}")
        write_lf(task_dir / "tests" / "cases" / rel_path, content)
    write_lf(task_dir / "tests" / "run_tests.sh",
             render_run_tests_sh(framework, proof.FAIL_TO_PASS, proof.PASS_TO_PASS, task_toml.test_project))
    excludes = " ".join(f"--exclude='{pattern}'" for pattern in TEST_PATHS[framework])
    write_lf(task_dir / "tests" / "test.sh", TEST_SH.replace("{excludes}", excludes))
    write_lf(task_dir / "tests" / "score.py", SCORE_PY)
    write_lf(task_dir / "tests" / "fail_to_pass.json", json.dumps(proof.FAIL_TO_PASS, indent=1) + "\n")
    write_lf(task_dir / "tests" / "pass_to_pass.json", json.dumps(proof.PASS_TO_PASS, indent=1) + "\n")
    for name in ("run_tests.sh", "test.sh"):
        _exec(task_dir / "tests" / name)
    write_lf(task_dir / "metadata.json", metadata.model_dump_json(indent=2) + "\n")
    write_lf(task_dir / "evidence" / "proof.json", proof.model_dump_json(indent=2) + "\n")
    return task_dir


def export_package(package: Path, out: Path) -> Path:
    """Convert a proven factory package (task.toml, metadata.json, evidence/proof.json, ...) into a Harbor task."""
    import tomllib

    toml = TaskToml(**tomllib.loads((package / "task.toml").read_text(encoding="utf-8")))
    meta = TaskMetadata.model_validate_json((package / "metadata.json").read_text(encoding="utf-8"))
    proof = ProofMatrix.model_validate_json((package / "evidence" / "proof.json").read_text(encoding="utf-8"))
    cases = package / "tests" / "cases"
    tests = {p.relative_to(cases).as_posix(): p.read_text(encoding="utf-8")
             for p in sorted(cases.rglob("*")) if p.is_file()}
    return write_harbor_task(out, toml, (package / "instruction.md").read_text(encoding="utf-8"),
                             (package / "solution" / "patch.diff").read_text(encoding="utf-8"), tests, meta, proof)
