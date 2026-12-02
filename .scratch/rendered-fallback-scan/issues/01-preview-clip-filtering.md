# 01: Filter preview clips and detect empty-src player videos in Fallback scan

**What to build:** Prevent the Fallback scan from downloading unrelated hover-preview or thumbnail clips (such as `vidthumb.mp4`, `preview.mp4`, `thumb.mp4`, `teaser`, `hover`, `sprite`) discovered via bare-link scanning, and recognize when a Page URL contains a player `<video>` element (`controls`, `poster`, or `width`+`height`) with an empty or missing `src` so Fallback scan does not settle for unrelated bare links instead of the Primary video.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Bare-link scanning excludes URLs whose filename or path segments match preview/thumbnail tokens (`vidthumb`, `thumb`, `preview`, `teaser`, `hover`, `sprite`)
- [x] Legitimate bare `.mp4`, `.webm`, and `.m3u8` links on pages without a player `<video>` continue to be found and downloaded
- [x] Explicit `<video src>` and `<source src>` elements continue to be evaluated via player ranking without being dropped by bare-link preview filtering
- [x] HTML scanning detects when a player-like `<video>` element has an empty or missing `src` so Fallback scan avoids falling back to bare links before attempting a rendered DOM scan
- [x] End-to-end Core tests verify a page containing only decoy `vidthumb.mp4` links raises `no_video` while legitimate bare-link pages still succeed
