FROM node:22-bookworm@sha256:7c400d78797d8cbe3f6bb21d2227b86af4cd24b0014cc9f62ff989cc16de988e
RUN npm install -g pnpm@10.12.1
RUN git clone https://github.com/colinhacks/zod /app && git -C /app checkout --quiet d40c329910436e528d3c26cb1b9179e05abebf05
WORKDIR /app
# Zod is built with the Nub package manager, which is not on npm. Its lockfile is in pnpm format, so pnpm
# installs the same dependencies after two environment-only adjustments (a pnpm-workspace.yaml listing
# packages/*, and package-manager-strict=false). The docs package's postinstall calls nub and is not needed.
RUN printf 'packages:\n  - "packages/*"\n' > pnpm-workspace.yaml \
 && (pnpm install --no-frozen-lockfile --config.package-manager-strict=false || true) \
 && git checkout -- pnpm-lock.yaml && test -x node_modules/.bin/vitest
RUN git config --system safe.directory '*' \
 && git ls-files --others --exclude-standard >> .git/info/exclude && git diff --quiet HEAD \
 && useradd --create-home --uid 1001 agent && chown -R agent:agent /app
