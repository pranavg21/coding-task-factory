#!/bin/bash
# Verifier (fresh container): apply the agent's change without any test-file edits, then run every
# existing (PASS_TO_PASS) and new (FAIL_TO_PASS) test by ID and score each one.
mkdir -p /logs/verifier
cd /app
if [ -s /logs/artifacts/agent.diff ]; then
  git apply --whitespace=nowarn --exclude='*/tests/*' --exclude='*__tests__/*' --exclude='*.test.ts' --exclude='*.test-d.ts' --exclude='*vitest.config.*' --exclude='*vitest.workspace.*' /logs/artifacts/agent.diff \
    || echo "agent diff did not apply" >> /logs/verifier/test_output.log
fi
bash /tests/run_tests.sh /app all >> /logs/verifier/test_output.log 2>&1
python3 /tests/score.py /logs/verifier/test_output.log /tests/test_ids.json /logs/verifier
