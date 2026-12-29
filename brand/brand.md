# Chimera Brand Guidelines

## Metaphor
Three cyan shapes form a horned creature in the outline of a C. The separate pieces work together like peers in the compute mesh. A single amber eye sets the direction of the face.

## Palette
| Token | Hex | Use |
|---|---|---|
| Void Black | `#0A0A0C` | Backgrounds, voids, terminal chrome |
| Electric Cyan | `#00F0FF` | Primary brand, links, live metrics |
| Warning Amber | `#FFB800` | Eye, accents, alerts, secondary CTAs |
| Ice White | `#F2F7FA` | Wordmark |
| Neutral Gray | `#A0A4AB` | Supporting copy |

## Typography
- Wordmark lettering is drawn as SVG paths. Use the supplied artwork to preserve the letter shapes and spacing.
- Terminal: monospace for protocol / CLI

## Logo system
| Asset | Path | Notes |
|---|---|---|
| Standalone mark | `assets/brand/chimera-mark.svg` | Square avatar |
| App / CLI icon | `assets/brand/chimera-icon.svg` | Rounded 512² |
| Horizontal lockup | `assets/brand/chimera-lockup-horizontal.svg` | Docs headers |
| Stacked wordmark | `assets/brand/chimera-wordmark-stacked.svg` | Tall placements |
| README banner | `assets/brand/chimera-banner.svg` | Hero |

Keep `brand/chimera-mark.svg` identical to the standalone mark. Use the rounded icon for `docs/logo.svg` and `site/assets/chimera-icon.svg`. The Pages workflow copies the canonical banner, mark and icon into the site during deployment.

## Clear space
Preserve the built-in padding around the mark. Keep the cyan silhouette and amber eye on Void Black. Use the icon alone at favicon sizes.

## CLI / TUI
Launch banners use electric cyan ANSI (`38;2;0;240;255`) on void-black terminals. See `chimera::brand::ascii_banner`.

## Watermarking
Distributed assets and Wasm outputs carry a BLAKE3 brand watermark (`chimera::brand::payload_watermark`) binding content hash + node hint + palette salt.
