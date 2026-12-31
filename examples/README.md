# Connect AXIOM over stdio

**Native Core from a fresh checkout** · Linux x86_64 or ARM64 on Alpine, Debian or Ubuntu. Use Bash, stable Rust ≥1.89 with Cargo, internet and root or sudo access. Review install.sh before authorizing system packages. Use Node ≥18 and Python ≥3.11. The installer starts a local HTTP service on 127.0.0.1:38472.

```sh
bash install.sh --core
"$HOME/.local/bin/axiom" verify
"$HOME/.local/bin/axiom" quantity '{"op":"div","a":"100 m","b":"10 s"}'
```

Verify must exit 0 and print exactly `AXIOM CORE OK | tools=28 | workers=3/3 | units=OK | replay=OK` on stdout. Diagnostics go to stderr. The three required workers are Bullet, GiNaC and Z3. Overall health can be DEGRADED with optional engines absent. The last call returns fields `{"status":"COMPUTED","value":10}` in m/s. If verification fails, run `"$HOME/.local/bin/axiom" doctor --json` and inspect python_dependencies before changing packages.

On a Docker host, clone the repository and run these commands at its root. Review the Dockerfile first. The image is built locally. The optional smoke test requires Node 18+ on the host.

```sh
docker build --build-arg AXIOM_PROFILE=lite -t axiom:lite .
node examples/run.mjs docker run --rm -i --network=none axiom:lite
```

For a native Release build set AXIOM_BUILD_PROFILE=release in the server environment. For a native installation pass the absolute path of the built axiom-core binary to the runner. It speaks real MCP JSON-RPC, checks the 28-tool list, probes health, executes [cases](cases.json) and replays each report. Set AXIOM_FULL=1 to include the expensive log2 proof and replay. Allow several minutes. A short client deadline can interrupt valid proofs.

| Local profile | What to expect |
|---|---|
| lite | Bullet, GiNaC, Z3, Python analysis and ucon. DEGRADED with three workers is normal. |
| science | Adds FLINT/Arb, MPFR and four Python workers. No Lean. |
| full | Adds Lean, Mathlib and LeanCert. Large build and memory demand. |

To build another profile replace both occurrences of lite in the build command. The runtime image uses a stripped release executable on Debian slim. The original Docker default (standard) retains the science engines and base Lean without Mathlib. Profiles are experimental. No prebuilt image or installation time is guaranteed. The server advertises all tools even with missing workers. Check health_check with {} before selecting a tool. Inspect workers, arb_probe and the requested operation. Base Lean availability does not establish LeanCert availability.

## Client templates
Merge only the axiom entry. Do not overwrite existing settings. Docker and the image must exist on the machine running the client. A hosted agent cannot see a local Docker image on your laptop.

- [Claude Desktop](clients/claude-desktop.json) · [Cursor](clients/cursor.json) · [Gemini CLI](clients/gemini.json)
- [VS Code](clients/vscode.json) · [Codex TOML](clients/codex.toml)
- [GitHub Copilot cloud agent](clients/copilot.json) requires an appropriately provisioned runner with Docker and the image. Limit its allowlist to required tools.

The templates disable container networking after build. They use ephemeral storage. For cross-session evidence, mount a writable volume as explained in the root README. Keep stateful requests in the same session. Treat math output as scoped evidence.

## Distribution status
server.json is a schema-validated candidate for the Lite image. Publish only after testing both architectures, checking package licensing, making the tagged OCI image public and verifying its ownership label. The MCP registry does not host the image.

### Native ARM64 packaging check (2026-12-30)
A separate Alpine ARM64 release build without the optional runtime took 5 min 13 s. The executable alone was approximately 4.9 MiB. The local runner took 8.11 s including discovery, three core workers, a Bullet sensitivity scan and five replay cases. Arb was installed on this host. Lite may skip that case. These are not Docker size or cold-start measurements. For schema checks with Python jsonschema installed, run `python3 examples/check-guide.py /absolute/path/to/axiom-core`. This checks names and inputs against tools/list and parses the output fragments, without executing every example.

### Test the tool guide

From the checkout run `node examples/guide.mjs "$HOME/.local/share/axiom/core/target/debug/axiom-core"` against a disposable installation. It runs the llms.txt inputs, including state changes and evidence writes. Optional cases are listed as skips. Set AXIOM_FULL=1 to require all 28 including a local LeanCert proof. Use AXIOM_BUILD_PROFILE=release with a release binary.
