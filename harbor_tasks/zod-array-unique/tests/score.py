"""Score a verifier run test by test: reward 1 only if every listed test passed.

Reads the harness's normalised lines ("PASSED <id>", "FAILED <id>", ...). A test that never ran counts as
not passing. Writes reward.txt (1 or 0) and reward.json (per-group counts) for Harbor.
"""
import json
import re
import sys
from pathlib import Path

LINE = re.compile(r"^(PASSED|FAILED|ERROR|XFAIL|XPASS) (.+)$")
log, ids_file, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
ids = json.loads(ids_file.read_text(encoding="utf-8"))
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
reward = int(f2p == len(ids["FAIL_TO_PASS"]) and p2p == len(ids["PASS_TO_PASS"]))
(out / "reward.txt").write_text(f"{reward}\n")
(out / "reward.json").write_text(json.dumps({
    "reward": reward,
    "fail_to_pass_passed": f2p, "fail_to_pass_total": len(ids["FAIL_TO_PASS"]),
    "pass_to_pass_passed": p2p, "pass_to_pass_total": len(ids["PASS_TO_PASS"]),
}) + "\n")
print(f"reward={reward} FAIL_TO_PASS {f2p}/{len(ids['FAIL_TO_PASS'])} PASS_TO_PASS {p2p}/{len(ids['PASS_TO_PASS'])}")
