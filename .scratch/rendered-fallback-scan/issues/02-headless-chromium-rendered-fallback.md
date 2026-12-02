# 02: Rendered DOM Fallback scan via optional system Chromium subprocess

**What to build:** When the static Fallback scan encounters a player `<video>` element with an empty or missing `src` or finds no playable candidate, Core renders the Page URL in an isolated, ephemeral headless Chromium-family browser subprocess (`VDL_BROWSER` override, else `google-chrome`, `chromium`, `chromium-browser`, or `brave-browser`) and feeds the rendered DOM back into the Fallback scan candidate, poster-thumbnail, request-context, and opaque-container-normalization pipeline. When no browser is installed (or `VDL_BROWSER=""`), Core degrades gracefully without crashing.

**Blocked by:** 01 (Filter preview clips and detect empty-src player videos in Fallback scan)

**Status:** done

- [x] Browser discovery checks `VDL_BROWSER` first (empty string disables browser rendering), then searches `PATH` for `google-chrome`, `chromium`, `chromium-browser`, and `brave-browser`
- [x] Headless rendering runs only inside Fallback scan when static HTML has an empty-`src` player `<video>` or yields no playable candidate; normal Engine and static-HTML pages never spawn a browser
- [x] Each browser run uses `--headless=new --dump-dom --virtual-time-budget=3000 --disable-gpu --mute-audio`, the browser-like `User-Agent`, and a fresh temporary `--user-data-dir` that is always deleted immediately on exit
- [x] Browser rendering enforces a 15-second wall-clock timeout and terminates promptly with `AppError("cancelled")` when the `cancel` event is set
- [x] Rendered DOM candidates reuse the captured HTTP request context (`Referer`, `User-Agent`, session cookies), poster thumbnail resolution, and opaque container normalization (including Audio-only format conversion)
- [x] When no browser is available or rendered DOM still yields no video, Fallback scan raises `no_video` so `analyse` preserves any original Engine error (`login_required`, `engine_error`)
- [x] End-to-end Core tests verify JS-populated `<video id="player_el" src="">` → `.vid` alongside a decoy `vidthumb.mp4` downloads as `.mp4` with resolved `poster`, leaves no temp profile directory behind, degrades cleanly with `VDL_BROWSER=""`, and cancels cleanly
