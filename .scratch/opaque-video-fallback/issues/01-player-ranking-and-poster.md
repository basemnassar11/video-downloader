# 01: Player video ranking and poster thumbnail in Fallback scan

**What to build:** When a Page URL contains multiple `<video>` elements, the Fallback scan selects a player-like `<video>` (carrying `width`+`height`, `controls`, or `poster`) ahead of plain background `<video>` elements, accepts any URL extension inside `<video src>` / `<source src>` (including `.vid`) while keeping bare-link matching restricted to explicit media extensions (`.mp4`, `.webm`, `.m3u8`), and populates `PrimaryVideo.thumbnail` from the chosen `<video>` element's resolved `poster` URL whenever the Engine returns no thumbnail.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] A page with a bare `<video>` element followed by a `<video controls poster="...">` element selects the player `<video>` as the Primary video
- [x] Ad-domain `<video>` candidates continue to be skipped in favour of the Primary video
- [x] `<video src>` and `<source src>` accept non-standard or opaque extensions (such as `.vid`), while bare-link scanning stays restricted to `.mp4`, `.webm`, and `.m3u8`
- [x] When the Engine returns no thumbnail, `PrimaryVideo.thumbnail` is populated with the chosen `<video>` element's `poster` URL resolved against the final Page URL (including relative and protocol-relative `//...` URLs)
- [x] End-to-end Core tests verify ranking and poster thumbnail resolution against local HTTP fixtures and the real Engine
