# 02: Ephemeral request context and expanded Fallback scan trigger

**What to build:** When the Engine cannot extract a video due to `no_video`, `login_required`, or `engine_error`, Core attempts the Fallback scan using a browser-like `User-Agent` and an in-memory session cookie jar. Captured request context (`Referer`, `User-Agent`, and session cookies) is held ephemerally in memory on `PrimaryVideo` and passed to the Engine for both analysis and download via a short-lived temporary cookie file that is removed immediately after each Engine call. If the Fallback scan finds no video, Core re-raises the original Engine error so genuinely login-required or broken-engine pages are never downgraded to `no_video`.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] `analyse` attempts the Fallback scan when the Engine raises `no_video`, `login_required`, or `engine_error`
- [x] When the Fallback scan finds no video, `analyse` re-raises the original Engine error (a genuinely 403 / login-only page still raises `login_required`)
- [x] Fail-fast categories (`invalid_url`, `drm_protected`, `geo_blocked`, `network`, `engine_missing`, `cancelled`) still bypass the Fallback scan
- [x] The Fallback scan fetches the Page URL with a browser-like `User-Agent` and in-memory cookie jar, and forwards `Referer` (the final Page URL), `User-Agent`, and captured session cookies to the Engine during both analysis and download
- [x] Temporary cookie files are deleted immediately after each Engine subprocess call, and no cookies are persisted to disk across runs
- [x] Cancellation during Fallback scan analysis still raises `cancelled` promptly
- [x] End-to-end Core tests verify a cookie-and-Referer-protected video fixture downloads cleanly and a genuinely 403 page preserves `login_required`
