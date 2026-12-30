FROM rust:1.94-trixie AS builder
ARG AXIOM_PROFILE=standard
WORKDIR /opt/axiom
COPY install.sh platform.sh ./
COPY core/ core/
RUN case "$AXIOM_PROFILE" in \
   lite) mode=--core ;; \
   science) mode=--full; export AXIOM_SCIENCE_ONLY=1 ;; \
   standard) mode=--full ;; \
   full) mode=--full; export AXIOM_LEANCERT=1 ;; \
   *) exit 2 ;; esac \
 && AXIOM_IMAGE_BUILD=1 bash install.sh "$mode" \
 && cd core && cargo build --release --locked -j 2 \
 && mkdir -p /out/target/release /out/runtime \
 && cp target/release/axiom-core /out/target/release/ \
 && strip /out/target/release/axiom-core \
 && find target/release/build -name interval-arb -exec cp --parents '{}' /out/ \; \
 && cp -a audit extensions vendor doctor.py mcp-http.mjs mcp-client.mjs /out/ \
 && if [ "$AXIOM_PROFILE" != lite ]; then tar -cf - --exclude=runtime/downloads runtime | tar -C /out -xf -; fi

FROM debian:trixie-slim AS runtime
ARG AXIOM_PROFILE=standard
ENV AXIOM_BUILD_PROFILE=release
LABEL io.modelcontextprotocol.server.name="io.github.1theone1-web/axiom"
LABEL org.opencontainers.image.source="https://github.com/1theone1-web/AXIOM"
WORKDIR /opt/axiom/core
RUN extra="" \
 && if [ "$AXIOM_PROFILE" != lite ]; then extra="libflint-dev libmpfr-dev libgmp-dev libgl1 libglib2.0-0t64 git"; fi \
 && apt-get update && apt-get install -y --no-install-recommends python3 python3-numpy util-linux z3 libbullet-dev libginac-dev g++ $extra \
 && apt-get clean && useradd --create-home axiom
COPY --from=builder /out/ ./
COPY LICENSE NOTICE /opt/axiom/
RUN mkdir -p runs audit/runs audit/runs-signal audit/runs-su2 \
 && touch audit/.lean-proof.lock \
 && chmod -R a+rX . && chown -R axiom:axiom audit/.lean-proof.lock runs audit/runs* extensions
USER axiom
WORKDIR /opt/axiom/core/runs
RUN python3 ../doctor.py --core
ENTRYPOINT ["/opt/axiom/core/target/release/axiom-core"]
