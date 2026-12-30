FROM rust:1.94-trixie
ARG AXIOM_PROFILE=standard
LABEL io.modelcontextprotocol.server.name="io.github.1theone1-web/axiom"
LABEL org.opencontainers.image.source="https://github.com/1theone1-web/AXIOM"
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
 && apt-get clean \
 && useradd --create-home axiom \
 && mkdir -p core/runs core/audit/runs core/audit/runs-signal core/audit/runs-su2 \
 && touch core/audit/.lean-proof.lock \
 && chown -R axiom:axiom core/audit/.lean-proof.lock core/runs core/audit/runs* \
 && chown -R axiom:axiom core/extensions && chmod a+rx core && chmod -R a+rX core/runtime core/audit core/extensions core/vendor && chmod a+rx core/target core/target/debug core/target/debug/axiom-core && chmod -R a+rX core/target/debug/build
USER axiom
WORKDIR /opt/axiom/core/runs
ENTRYPOINT ["/opt/axiom/core/target/debug/axiom-core"]
