# Changelog

All notable changes to `chimera` are documented in this file.

## [0.3.0] - 2026-12-27

- Set the workspace Rust minimum to 1.88 to match the locked time and darling dependencies.
- Coordinate 24 registry packages, including the first chimera-sql release. Enable the mesh SQL integration with the `sql` feature.
- Replace yanked lockfile versions with chacha20 0.10.2, pin-project-lite 0.2.19 and serde, serde_core and serde_derive 1.0.230.
- The current distribution uses the proprietary terms in LICENSE. Earlier MIT distributions retain their original terms.

- Added local node plans, per-node health diagnostics and startup cleanup.
- Include the workspace LICENSE in all 23 child crate archives.
- Restore chimera-sql in the Windows upload order and check both lists against Cargo metadata.
- Verify release archives together in the Windows and Bash dry runs.

## [1.0.0] — 2026-09-29

### Added — stable documentation & brand release

- Official logo at `docs/logo.svg`, featured in the README.
- Expanded badge pack with status and documentation notes.
- Diligence pack: SUPPORT, SECURITY, CONTRIBUTING, NOTICE.
- GitHub Release **v1.0.0** with detailed release notes.
- Product statement: subgraph Mesh["P2P Mesh"]

### Notes

This tag marks the portfolio-stable documentation line for `chimera`.
Subsequent feature versions may continue on higher semver tags; v1.0.0 remains the baseline brand/docs milestone.

[1.0.0]: https://github.com/theworker02/chimera/releases/tag/v1.0.0
