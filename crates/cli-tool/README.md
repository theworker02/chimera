# chimeractl

[![chimeractl](https://img.shields.io/crates/v/chimeractl?style=flat-square&label=chimeractl)](https://crates.io/crates/chimeractl)
[![Workspace checks](https://img.shields.io/github/actions/workflow/status/theworker02/chimera/ci.yml?branch=main&style=flat-square&label=workspace%20CI)](https://github.com/theworker02/chimera/actions/workflows/ci.yml)

Manage a Chimera mesh from the command line. From the source workspace run
`cargo test --locked -p chimeractl` or `cargo run --locked -p chimeractl -- --help`.

## Local node diagnostics

- `chimeractl up --nodes 2 --plan` prints the expected layout without launching nodes.
- `chimeractl up --nodes 2` checks local ports, starts the nodes and waits for
  every expected management API. It prefers a sibling node executable, then PATH,
  then a locked workspace build. Use `--chimera-bin PATH` for an explicit executable.
- `chimeractl doctor --nodes 2 --json` reports readiness in port order. Omit
  `--json` for text. A failed endpoint makes the command exit nonzero.

Use the same node count and first management port (`--mgmt-port`, default 7600)
for both commands. The launcher accepts 1 to 128 nodes and rejects overlapping TCP
bindings. Node i uses TCP 7400 + 2i, QUIC 7401 + 2i, and management port 7600 + i
by default. The plan validates arithmetic. Port availability is checked at launch.

Doctor queries only loopback /health endpoints without credentials, redirects
or proxies. It checks status, expected fabric name and wire version syntax with
a two-second request timeout and a 16 KiB body limit. Readiness covers the
management endpoints, not peer connectivity, wire compatibility or task execution.
Startup retries for about 90 seconds. If startup fails, the CLI attempts to stop
and reap the processes it started. Data directories are retained.
