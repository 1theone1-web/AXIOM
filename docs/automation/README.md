# Activation and release checklist
The file here is a template, not an active workflow. A maintainer with workflow access can copy discovery.yml to .github/workflows/. Normal pushes and PRs build and test on both CPU architectures. Docker installation runs cargo test, units-test and research-test. The runtime stage runs Doctor as a non-root user. A manual dispatch from main with publish enabled transfers the tested images to a separate GHCR publishing job. Only that job requests packages:write. Verify runner availability and charges first.

After a successful manual release, record the manifest digest and check the package visibility. Set it to public before testing an anonymous pull on a fresh AMD64 and ARM64 host. Copy only examples/run.mjs and examples/cases.json into an otherwise empty directory. Use Node 18+.

```sh
image=ghcr.io/1theone1-web/axiom-lite:0.1.1
export DOCKER_CONFIG="$(mktemp -d)"
time docker pull "$image"
docker image inspect "$image" --format '{{.Size}} bytes {{.Architecture}} {{.RepoDigests}}'
docker image inspect "$image" --format '{{index .Config.Labels "io.modelcontextprotocol.server.name"}}'
time node run.mjs docker run --rm -i --network=none "$image"
```

Require the expected ownership label, measured size and timings, successful core probes and replay. Save both digests. Do not publish server.json before these checks. A digest detects changed bytes but is not proof of publisher identity.
