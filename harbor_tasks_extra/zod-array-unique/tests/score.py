"""Score a verifier run test by test.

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
    match = LINE.match(line.lstrip().rstrip("\r\n"))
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
(out / "reward.txt").write_text(f"{reward}\n")
(out / "reward.json").write_text(json.dumps({
    "reward": reward,
    "fail_to_pass_passed": f2p, "fail_to_pass_total": len(ids["FAIL_TO_PASS"]),
    "pass_to_pass_passed": p2p, "pass_to_pass_total": len(ids["PASS_TO_PASS"]),
}) + "\n")
print(f"reward={reward} FAIL_TO_PASS {f2p}/{len(ids['FAIL_TO_PASS'])} PASS_TO_PASS {p2p}/{len(ids['PASS_TO_PASS'])}")
