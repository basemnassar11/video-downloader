# 02: Private Engine: first-run fetch and "Update engine"

Spec: [Video Downloader spec](../../video-downloader/spec.md)

**What to build:** On first launch with no private Engine present, the app shows a setup state that downloads the official standalone yt-dlp release into the user's data directory, with progress and a retry button on failure. The app menu has an "Update engine" action that runs the Engine's self-update and reports the new version. Core exposes `ensure_engine(on_progress)` and `update_engine()` and always uses the private Engine from now on (the PATH fallback from 01 is removed).

**Blocked by:** 01

**Status:** done

**Decision note:** This uses the spec default. Map decision ticket "How to ship and self-update a private yt-dlp" may change the mechanism. Check it first.

- [x] With no Engine present, the app shows the setup state and fetches the Engine, then continues to URL entry
- [x] A failed fetch (no network) shows an `engine_missing` message with a Retry action
- [x] "Update engine" updates the private copy and shows the resulting version
- [x] Core tests cover `ensure_engine` against a local server serving a stand-in Engine file (no internet)
