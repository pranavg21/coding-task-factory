#!/bin/bash
# Reference solution: apply the reference patch to the repository in /app.
set -euo pipefail
cd /app
git apply --whitespace=nowarn /solution/patch.diff
