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
GOLD = sorted((ROOT / "samples" / "gold").iterdir()) + sorted((ROOT / "samples" / "extra").iterdir())


@pytest.fixture(scope="module")
def tasks(tmp_path_factory):
    out = tmp_path_factory.mktemp("harbor")
    return {p.name: export_package(p, out) for p in GOLD}


def test_every_gold_task_has_the_harbor_layout(tasks):
    assert len(tasks) == 3
    for task in tasks.values():
        for rel in ("task.toml", "instruction.md", "environment/Dockerfile", "solution/solve.sh",
                    "solution/patch.diff", "tests/test.sh", "tests/run_tests.sh", "tests/score.py",
                    "tests/fail_to_pass.json", "tests/pass_to_pass.json"):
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
        proof = json.loads(next((ROOT / "samples").glob(f"*/{name}/evidence/proof.json")).read_text())
        assert config["metadata"]["fail_to_pass_count"] == len(proof["FAIL_TO_PASS"])
        assert json.loads((task / "tests" / "pass_to_pass.json").read_text()) == proof["PASS_TO_PASS"]
        assert json.loads((task / "tests" / "fail_to_pass.json").read_text()) == proof["FAIL_TO_PASS"]
        assert re.fullmatch(r"[0-9a-f]{40}", config["metadata"]["base_commit"])
        assert config["metadata"]["repository"].startswith("https://github.com/")
        assert config["metadata"]["task_license"] in {"BSD-3-Clause", "MIT"}


def test_dockerfile_pins_the_image_and_the_commit(tasks):
    for task in tasks.values():
        dockerfile = (task / "environment" / "Dockerfile").read_text()
        config = tomllib.loads((task / "task.toml").read_text())
        assert re.match(r"FROM [^\s]+@sha256:[0-9a-f]{64}\n", dockerfile)
        assert f"checkout --quiet {config['metadata']['base_commit']}" in dockerfile
        assert "git diff --quiet HEAD" in dockerfile and "useradd" in dockerfile


def test_verifier_drops_agent_edits_to_tests(tasks):
    test_sh = (tasks["click-duration-param-type"] / "tests" / "test.sh").read_text()
    assert "--exclude='tests/*'" in test_sh and "--exclude='*conftest.py'" in test_sh


def _score(task: Path, tmp_path: Path, log: str) -> dict:
    (tmp_path / "out.log").write_text(log)
    subprocess.run([sys.executable, str(task / "tests" / "score.py"), str(tmp_path / "out.log"),
                    str(tmp_path), str(tmp_path)], check=True, capture_output=True)
    result = json.loads((tmp_path / "reward.json").read_text())
    assert float((tmp_path / "reward.txt").read_text()) == result["reward"]
    return result


def test_score_follows_the_organisers_formula(tasks, tmp_path):
    task = tasks["click-duration-param-type"]
    (tmp_path / "fail_to_pass.json").write_text(json.dumps(["t.py::new[a b]", "t.py::new2"]))
    (tmp_path / "pass_to_pass.json").write_text(json.dumps(["t.py::old"]))
    full = _score(task, tmp_path, "PASSED t.py::new[a b]\nPASSED t.py::new2\nPASSED t.py::old\n")
    assert full["reward"] == 1.0
    half = _score(task, tmp_path, "PASSED t.py::new[a b]\nFAILED t.py::new2 - AssertionError: x\nPASSED t.py::old\n")
    assert half == {"reward": 0.5, "fail_to_pass_passed": 1, "fail_to_pass_total": 2,
                    "pass_to_pass_passed": 1, "pass_to_pass_total": 1}
    regression = _score(task, tmp_path, "PASSED t.py::new[a b]\nPASSED t.py::new2\nFAILED t.py::old\n")
    assert regression["reward"] == 0.0
    missing = _score(task, tmp_path, "PASSED t.py::new[a b]\nPASSED t.py::new2\n")
    assert missing["reward"] == 0.0 and missing["pass_to_pass_passed"] == 0
    spoofed = _score(task, tmp_path, "PASSED t.py::new[a b] extra\nPASSED t.py::new2 x\nPASSED t.py::old\n")
    assert spoofed["reward"] == 0.0
