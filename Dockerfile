FROM rust:1.94-trixie
WORKDIR /opt/axiom
COPY install.sh platform.sh ./
COPY core/ core/
RUN AXIOM_IMAGE_BUILD=1 bash install.sh --full \
 && useradd --create-home axiom \
 && mkdir -p core/runs core/audit/runs core/audit/runs-signal core/audit/runs-su2 \
 && chown -R axiom:axiom core/runs core/audit/runs* \
 && chmod a+rx core && chmod -R a+rX core/runtime core/audit core/extensions core/vendor && chmod a+rx core/target core/target/debug core/target/debug/axiom-core && chmod -R a+rX core/target/debug/build
USER axiom
WORKDIR /opt/axiom/core/runs
ENTRYPOINT ["/opt/axiom/core/target/debug/axiom-core"]
