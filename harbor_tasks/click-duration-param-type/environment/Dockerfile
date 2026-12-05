FROM ubuntu:24.04@sha256:261d8cb462e9e7dba34577fd5e443220b1d9cc650157958bbab4523a5c5124e2
# less: click's pager tests call it, so it is part of the environment the baseline was measured in.
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates python3 python3-venv less \
 && rm -rf /var/lib/apt/lists/*
RUN git clone https://github.com/pallets/click /app && git -C /app checkout --quiet c06d2d0a6aee6bcc50bd8257be2a4a592f4e75d0
WORKDIR /app
# pytest 9.0.2 is the version click pins in its uv.lock at this commit.
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -e . pytest==9.0.2
ENV PATH=/opt/venv/bin:$PATH
RUN git config --system safe.directory '*' \
 && git ls-files --others --exclude-standard >> .git/info/exclude && git diff --quiet HEAD \
 && useradd --create-home --uid 1001 agent && chown -R agent:agent /app
