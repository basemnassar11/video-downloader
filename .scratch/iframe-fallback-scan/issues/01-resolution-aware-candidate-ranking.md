# 01: Resolution-aware candidate ranking in Fallback scan

**What to build:** When a page or embedded player exposes multiple direct-file renditions of the **Primary video** (for example `360.mp4`, `720.mp4`, and `1080.mp4` in ascending order) or both an HLS manifest (`.m3u8`) and direct files within the same candidate tier, **Fallback scan** selects the HLS manifest first and otherwise picks the highest-resolution stream instead of stopping at the first (lowest-resolution) candidate.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Existing tier priority is preserved: explicit player `<video>`/`<source>` elements beat non-player `<video>`/`<source>` elements, which beat bare media links.
- [x] Within each tier, `.m3u8` manifests rank ahead of direct media files.
- [x] Within each tier, direct media URLs with higher parsed resolution (`2160`/`4k`, `1440`, `1080`, `720`, `480`, `360`, `240`) rank ahead of lower-resolution URLs.
- [x] Candidates with no resolution hint or equal resolution preserve their original document order.
- [x] Existing preview-clip filtering and ad-domain filtering remain intact.
- [x] End-to-end tests through the Core public analysis seam verify ascending multi-resolution selection (`360.mp4`/`720.mp4`/`1080.mp4` picks `1080.mp4`), `.m3u8` preference over `.mp4`, and tie-order preservation.
