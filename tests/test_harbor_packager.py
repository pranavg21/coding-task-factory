"""The Harbor export: layout, task.toml, the isolation settings, and the per-test scorer."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from factory.adapters.harbor_packager import export_package

ROOT = Path(__file__).resolve().parents[1]
GOLD = sorted((ROOT / "samples" / "gold").iterdir())


@pytest.fixture(scope="module")
def tasks(tmp_path_factory):
    out = tmp_path_factory.mktemp("harbor")
    return {p.name: export_package(p, out) for p in GOLD}


def test_every_gold_task_has_the_harbor_layout(tasks):
    assert len(tasks) == 3
    for task in tasks.values():
        for rel in ("task.toml", "instruction.md", "environment/Dockerfile", "solution/solve.sh",
                    "solution/patch.diff", "tests/test.sh", "tests/run_tests.sh", "tests/score.py",
                    "tests/test_ids.json"):
            assert (task / rel).is_file(), rel
        assert (task / "tests" / "test.sh").stat().st_mode & 0o111
        assert (task / "solution" / "solve.sh").stat().st_mode & 0o111
        assert b"\r\n" not in (task / "tests" / "test.sh").read_bytes()


def test_task_toml_isolates_the_verifier_and_the_agent(tasks):
    for name, task in tasks.items():
        config = tomllib.loads((task / "task.toml").read_text(encoding="utf-8"))
        assert config["schema_version"] == "1.4"
        assert config["task"]["name"] == f"playmakers/{name}"
        assert config["verifier"]["environment_mode"] == "separate"
        assert "git diff --cached --binary HEAD" in config["verifier"]["collect"][0]["command"]
        assert config["agent"]["user"] == "agent"
        proof = json.loads((ROOT / "samples" / "gold" / name / "evidence" / "proof.json").read_text())
        assert config["metadata"]["fail_to_pass_count"] == len(proof["FAIL_TO_PASS"])
        ids = json.loads((task / "tests" / "test_ids.json").read_text())
        assert ids["PASS_TO_PASS"] == proof["PASS_TO_PASS"]


def test_dockerfile_pins_the_image_and_the_commit(tasks):
    for task in tasks.values():
        dockerfile = (task / "environment" / "Dockerfile").read_text()
        config = tomllib.loads((task / "task.toml").read_text())
        assert re.match(r"FROM [^\s]+@sha256:[0-9a-f]{64}\n", dockerfile)
        assert f"checkout --quiet {config['metadata']['pinned_version']}" in dockerfile
        assert "git diff --quiet HEAD" in dockerfile and "useradd" in dockerfile


def test_verifier_drops_agent_edits_to_tests(tasks):
    test_sh = (tasks["click-duration-param-type"] / "tests" / "test.sh").read_text()
    assert "--exclude='tests/*'" in test_sh and "--exclude='*conftest.py'" in test_sh


def _score(task: Path, tmp_path: Path, log: str) -> dict:
    (tmp_path / "out.log").write_text(log)
    subprocess.run([sys.executable, str(task / "tests" / "score.py"), str(tmp_path / "out.log"),
                    str(tmp_path / "ids.json"), str(tmp_path)], check=True, capture_output=True)
    assert (tmp_path / "reward.txt").read_text().strip() in {"0", "1"}
    return json.loads((tmp_path / "reward.json").read_text())


def test_score_needs_every_listed_test_to_pass(tasks, tmp_path):
    task = tasks["click-duration-param-type"]
    (tmp_path / "ids.json").write_text(json.dumps({"FAIL_TO_PASS": ["t.py::new[a b]"], "PASS_TO_PASS": ["t.py::old"]}))
    assert _score(task, tmp_path, "PASSED t.py::new[a b]\nPASSED t.py::old\n")["reward"] == 1
    missing = _score(task, tmp_path, "PASSED t.py::new[a b]\n")
    assert missing["reward"] == 0 and missing["pass_to_pass_passed"] == 0
    failed = _score(task, tmp_path, "FAILED t.py::new[a b] - AssertionError: x\nPASSED t.py::old\n")
    assert failed == {"reward": 0, "fail_to_pass_passed": 0, "fail_to_pass_total": 1,
                      "pass_to_pass_passed": 1, "pass_to_pass_total": 1}
    spoofed = _score(task, tmp_path, "PASSED t.py::new[a b] extra\nPASSED t.py::old\n")
    assert spoofed["reward"] == 0
