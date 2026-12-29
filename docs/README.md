# Chimera handbook

Chimera connects machines on a local network into a peer-to-peer compute mesh. Peers discover each other, share work, and run WebAssembly tasks without a central scheduler.

[Set up a local mesh](guides/local-mesh.md) [Chimera home](https://theworker02.github.io/chimera/)

## Guides

- [Local mesh](guides/local-mesh.md)\
  Start two nodes and submit your first job.
- [Wasm guests](guides/wasm-guest.md)\
  Build a module and run it on the mesh.
- [Nano-Kernel targets](guides/cnk-targets.md)\
  Test on a host or check a bare-metal build.
- [Contributing](guides/contributing.md)\
  Prepare a patch and run the workspace checks.

## Architecture and protocols

The [architecture decision records](adr/0001-quic-transport.md) explain design choices such as [sandboxing](adr/0002-wasmtime-sandbox.md) and [service routing](adr/0014-service-routing.md). The [RFCs](rfc/0001-wire-protocol.md) describe how peers exchange messages, verify [compute receipts](rfc/0002-compute-receipts.md), and handle [protocol versions](rfc/0004-protocol-versioning.md).

## Project resources

- [Brand guidelines](https://github.com/theworker02/chimera/blob/main/brand/brand.md)
- [Nano-Kernel source](https://github.com/theworker02/chimera/tree/main/crates/core-nano)
- [Scheduler source](https://github.com/theworker02/chimera/tree/main/crates/scheduler-rt)
- [Release process](https://github.com/theworker02/chimera/blob/main/RELEASING.md)

To preview the handbook from the repository root, run `mdbook serve docs/` and open the local URL it prints.
