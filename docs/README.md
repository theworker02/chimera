# Chimera documentation

[![Workspace checks](https://img.shields.io/github/actions/workflow/status/theworker02/chimera/ci.yml?branch=main&style=flat-square&label=workspace%20CI)](https://github.com/theworker02/chimera/actions/workflows/ci.yml)
[![Chimera documentation](https://img.shields.io/badge/docs-handbook-126D72?style=flat-square)](https://theworker02.github.io/chimera/book/)

Portal built with [mdBook](https://rust-lang.github.io/mdBook/). From the repo root:

```bash
mdbook build docs/
# output: docs/book/
```

| Area | Path |
|---|---|
| Brand guidelines | [`../brand/brand.md`](../brand/brand.md) |
| ADRs | [`adr/`](./adr/) |
| RFCs | [`rfc/`](./rfc/) |
| Guides | [`guides/`](./guides/) |
| Nano-Kernel | [`../crates/core-nano/`](../crates/core-nano/) |
| Nexus (scheduler-rt) | [`../crates/scheduler-rt/`](../crates/scheduler-rt/) |
| Releasing | [`../RELEASING.md`](../RELEASING.md) |

See [SUMMARY.md](./SUMMARY.md) for the full table of contents (ADRs 0001–0024, RFCs 0001–0007, guides).
