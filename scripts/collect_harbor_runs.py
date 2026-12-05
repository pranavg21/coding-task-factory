"""Record Harbor trial results as evidence in a task folder.

    python scripts/collect_harbor_runs.py --jobs <harbor -o dir> --task harbor_tasks/<task>

Every trial of that task found under --jobs is written to <task>/evidence/harbor_runs.json with its agent,
reward, per-group counts and any exception. Nothing is entered by hand.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=Path, required=True)
    ap.add_argument("--task", type=Path, required=True)
    args = ap.parse_args()
    name = args.task.name
    runs = []
    for result_path in sorted(args.jobs.rglob(f"{name}__*/result.json")):
        trial = result_path.parent
        result = json.loads(result_path.read_text(encoding="utf-8"))
        config = json.loads((trial / "config.json").read_text(encoding="utf-8"))
        agent = result.get("agent_info") or config.get("agent") or {}
        reward_path = trial / "verifier" / "reward.json"
        runs.append({
            "job": trial.parent.name if trial.parent.parent == args.jobs else trial.parent.parent.name,
            "trial": trial.name,
            "agent": agent.get("name") or agent.get("import_path"),
            **(json.loads(reward_path.read_text()) if reward_path.exists() else {"reward": None}),
            "exception": (result.get("exception_info") or {}).get("exception_type"),
        })
    out = args.task / "evidence" / "harbor_runs.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"harbor_version": "0.25.0", "runs": runs}, indent=1) + "\n", encoding="utf-8")
    print(out, dict(Counter((r["agent"], r["reward"]) for r in runs)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
