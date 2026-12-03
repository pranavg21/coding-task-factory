FROM ubuntu:24.04@sha256:261d8cb462e9e7dba34577fd5e443220b1d9cc650157958bbab4523a5c5124e2
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates cmake ninja-build g++ python3 \
 && rm -rf /var/lib/apt/lists/*
RUN git clone https://github.com/open-source-parsers/jsoncpp /app && git -C /app checkout --quiet 93acc7b155048f1a66c43235cc205519f1e7a6ea
WORKDIR /app
# Build once so the verifier's build is incremental.
RUN cmake -S . -B build-factory -G Ninja -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_POST_BUILD_UNITTEST=OFF \
    -DJSONCPP_WITH_PKGCONFIG_SUPPORT=OFF -DBUILD_SHARED_LIBS=OFF && ninja -C build-factory
RUN git config --system safe.directory '*' \
 && git ls-files --others --exclude-standard >> .git/info/exclude && git diff --quiet HEAD \
 && useradd --create-home --uid 1001 agent && chown -R agent:agent /app
