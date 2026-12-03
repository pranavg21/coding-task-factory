#!/bin/bash
# For networks behind an HTTPS proxy (validation only): build a task's Dockerfile behind this session's HTTPS proxy (needs host network + proxy CA),
# Usage: PROXY_CA=<ca.crt> HTTPS_PROXY=<url> scripts/harbor_build_behind_proxy.sh <task dir> <out dir>
# Writes a validation copy of the task that uses the prebuilt image. The task's RUN steps are unchanged.
set -euo pipefail
task=$1; out=$2; name=$(basename "$task")
ctx=$(mktemp -d); cp "${PROXY_CA:?set PROXY_CA to the proxy CA bundle}" "$ctx/proxy-ca.crt"
P=${HTTPS_PROXY:?set HTTPS_PROXY}
{
  head -1 "$task/environment/Dockerfile"
  cat <<PRE
COPY proxy-ca.crt /etc/proxy-ca.crt
ENV https_proxy=$P http_proxy=$P HTTPS_PROXY=$P HTTP_PROXY=$P no_proxy="$NO_PROXY" NO_PROXY="$NO_PROXY" \
    SSL_CERT_FILE=/etc/proxy-ca.crt GIT_SSL_CAINFO=/etc/proxy-ca.crt NODE_EXTRA_CA_CERTS=/etc/proxy-ca.crt \
    PIP_CERT=/etc/proxy-ca.crt REQUESTS_CA_BUNDLE=/etc/proxy-ca.crt CURL_CA_BUNDLE=/etc/proxy-ca.crt \
    npm_config_cafile=/etc/proxy-ca.crt
RUN sed -i 's|http://|https://|g' /etc/apt/sources.list.d/*.sources /etc/apt/sources.list 2>/dev/null; \
    echo 'Acquire::https::CAInfo "/etc/proxy-ca.crt";' > /etc/apt/apt.conf.d/99proxy-ca; true
PRE
  tail -n +2 "$task/environment/Dockerfile"
  echo 'ENV https_proxy= http_proxy= HTTPS_PROXY= HTTP_PROXY='
} > "$ctx/Dockerfile"
docker build -q --network host -t "local/$name:validate" "$ctx"
rm -rf "$out/$name"; cp -r "$task" "$out/$name"
python3 - "$out/$name/task.toml" "local/$name:validate" <<'PY'
import sys, re
p, img = sys.argv[1], sys.argv[2]
s = open(p).read()
s = s.replace("[environment]\n", f'[environment]\ndocker_image = "{img}"\n', 1)
open(p, "w").write(s)
PY
echo "$out/$name"
