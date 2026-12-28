# Releasing Chimera

**Do not publish from a laptop unless you intend an irreversible crates.io release.**

## Local verification

Use Cargo 1.99 or newer for the multi-package rehearsal.
Both dry-run scripts test the workspace, then run
`cargo package --workspace --exclude chimera-guest --locked --allow-dirty`.
Cargo verifies the resulting archives together, including unpublished workspace
dependencies. The guest example is marked `publish = false`. To check just the
CLI pair, run `cargo package --locked -p chimera-boot -p chimeractl` on a clean tree.

Cargo 1.96 in offline mode can fail with an internal "no hash listed" error
when unpacking a dependency from its temporary registry. Retry with Cargo 1.99
and normal index access. Do not bypass verification for publication.

These checks do not validate upload credentials, registry acceptance or name
ownership. The CLI requires chimera-boot 0.2.0. Publish dependencies before
dependents and wait for indexing. The GitHub v0.2.0 tag already exists, and
v1.0.0 was a documentation release. Choose a fresh coordinated tag and verify
the current proprietary license metadata and included license files before a
real release. Both upload lists place chimera-sql after chimera-consensus-dag
and before chimera-mesh. Run `python scripts/check-release-order.py` to check
that every publishable package appears once, after its local prerequisites.

## Prerequisites
- Tag will be `vX.Y.Z` matching `[workspace.package] version`
- `CRATES_IO_TOKEN` secret configured for the `crates-io` GitHub Environment
- GitHub Pages enabled for the official Pages deploy workflow
- All crates pass locally:

```bash
cargo test --workspace --no-default-features --features "cnk,mgmt,nexus"
./scripts/publish-crates.sh --dry-run
# Windows:
#   .\scripts\publish-crates.ps1 -DryRun
mdbook build docs/
```

## Tag → release sequence
1. Bump `version` in `[workspace.package]` (and verify path+version deps still match).
2. Run `./scripts/publish-crates.sh --dry-run` — must be green for **every** publishable crate.
3. Commit, tag `vX.Y.Z`, push the tag (this triggers `.github/workflows/release.yml`).
4. Workflow jobs:
   - validate + test (CI-safe features)
   - `publish-crates.sh --dry-run` again
   - on tag (and not dry-run dispatch): **real** crates.io publish with index polling
   - cross-compile `chimeractl` + `chimera-boot` with `--profile dist`
   - upload SHA256 + BLAKE3 checksums via `softprops/action-gh-release@v2`
   - build mdBook → GitHub Pages

## crates.io propagation caveat
Dependent crates cannot publish until the index serves each new version. The publish script **polls** the crates.io API (up to ~7.5 minutes per crate) and **halts on first failure**.

### If a partial publish occurs
1. Note which crate failed and which earlier crates already succeeded (script logs).
2. **Do not** change versions of already-published crates (yank only if the release is unsafe).
3. Fix the failing crate, wait for index health, then re-run publish starting at the failed crate (or bump patch and start a new tag — prefer completing the same version if nothing bad was published).
4. Yank with `cargo yank` only for critically broken versions; names remain claimed forever.

## Artifact names (must match binstall metadata)
| Binary | Linux amd64 | Linux arm64 | Windows | macOS |
|---|---|---|---|---|
| chimeractl | `chimeractl-linux-amd64` | `chimeractl-linux-arm64` | `chimeractl-windows-amd64.exe` | `chimeractl-macos-universal2` |
| chimera-boot | `chimera-boot-linux-amd64` | `chimera-boot-linux-arm64` | `chimera-boot-windows-amd64.exe` | `chimera-boot-macos-universal2` |

## Dry-run rehearsal without publishing
`workflow_dispatch` with `dry_run: true` exercises the pipeline without crates.io publish or release upload.

## README crates.io links (idempotent sync)

After a full publish, `README.md` should list every package under a **Crates.io packages** section bounded by HTML comment markers:

```markdown
<!-- CRATES-IO-START -->
## Crates.io packages
...
<!-- CRATES-IO-END -->
```

Regenerate locally (refuses to rewrite unless all 23 crates are LIVE at the workspace version, unless you pass `-Force` / `--force`):

```bash
./scripts/sync-crates-readme.sh
# Windows:
#   .\scripts\sync-crates-readme.ps1
# Status only:
#   ./scripts/sync-crates-readme.sh --check-only
```

Durable automation: `.github/workflows/sync-crates-readme.yml` runs hourly, on `workflow_dispatch`, and after a successful release pipeline. When every crate in `scripts/publish-crates.*` exists on crates.io at the workspace version, it regenerates the marked section and opens a PR (`chore/sync-crates-readme`).
