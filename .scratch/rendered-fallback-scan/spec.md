# Rendered Fallback Scan & Preview Clip Filtering

**Status:** done

## Problem Statement

When a user pastes a Page URL whose main player `<video>` element starts with an empty `src=""` in the static HTML and is populated by client-side JavaScript (for example, resolving a hidden token into a `.vid` stream URL), the Engine cannot extract the video and the static Fallback scan sees no `<video src>`. Worse, the Fallback scan then falls through to bare media links on the page and downloads an unrelated hover-preview thumbnail clip (such as `vidthumb.mp4`) instead of the Primary video.

## Solution

Improve the Fallback scan in two complementary ways:

1. Exclude obvious preview and thumbnail clip URLs (such as `vidthumb.mp4`, `thumb`, `preview`, `teaser`, `sprite`) from bare-link discovery so the app never silently downloads an unrelated hover preview as the Primary video.
2. When static HTML either contains a player `<video>` element with an empty or missing `src` or yields no playable candidate, render the Page URL's DOM using an installed Chromium-family browser in headless mode with an isolated, ephemeral profile, then run the existing Fallback scan candidate ranking, request-context forwarding, poster thumbnail resolution, and opaque container normalization on the rendered DOM.

## User Stories

1. As a user pasting a Page URL whose `<video>` player has `src=""` in static HTML and receives its stream URL from JavaScript, I want the app to find and download the Primary video rather than failing or grabbing an unrelated clip.
2. As a user pasting a Page URL that contains hover-preview thumbnail clips (such as `vidthumb.mp4`) alongside the main player, I want the app to ignore those preview clips so it never downloads a thumbnail loop instead of the Primary video.
3. As a user pasting a Page URL whose JavaScript populates `<video src>` with an opaque `.vid` URL and sets a `poster` thumbnail, I want the Format list to show the real playable container (such as `mp4`), the thumbnail to display, and the downloaded file to be saved with the `.mp4` extension.
4. As a user pasting a normal Page URL handled by the Engine or by static HTML `<video src="...">`, I want analysis speed to remain unchanged without launching any browser process.
5. As a user running the app on a machine without Chromium or Chrome installed, I want the app to degrade gracefully without crashing, still working for Engine-supported and static-HTML pages and reporting a clear `no_video` (or original Engine) error when a JS-only page cannot be rendered.
6. As a privacy-conscious user, I want headless rendering to run in a fresh ephemeral profile that is deleted immediately when the render finishes, never reading or modifying my personal browser profile or cookies.
7. As a user cancelling analysis while a headless browser render is in progress, I want cancellation to terminate the browser process promptly and raise `cancelled`.
8. As a user pasting a slow or broken Page URL, I want headless rendering to enforce a strict wall-clock timeout so analysis never hangs indefinitely.
9. As a user pasting a Page URL whose JS-populated player stream requires the page's `Referer`, `User-Agent`, or HTTP session cookies, I want Core to reuse the ephemeral request context captured during the page fetch for both Engine analysis, container probing, and download.
10. As a user choosing an Audio-only format (such as MP3 or M4A) on a video discovered via the rendered Fallback scan, I want audio extraction to continue working and save with the chosen audio extension.
11. As a user pasting a genuinely 403/login-required page where neither static HTML nor rendered DOM yields a video, I want the app to preserve the original `login_required` error rather than downgrading it to `no_video`.

## Implementation Decisions

- **Preview/thumbnail clip filtering in Fallback scan**: Bare-link scanning excludes URLs whose path segments or filenames clearly indicate preview/thumbnail clips (matching tokens such as `vidthumb`, `thumb`, `preview`, `teaser`, `hover`, `sprite`). Explicit `<video src>` and `<source src>` elements are still evaluated normally via player ranking.
- **Empty-`src` player detection**: HTML scanning records whether the page contains a player-like `<video>` element (`controls`, `poster`, or `width`+`height`) that has no `src` / `<source src>`. When such an element is present, Fallback scan does not settle for bare-link candidates before attempting a rendered DOM scan.
- **Optional system Chromium subprocess**: Core discovers a Chromium-family binary by checking an environment override first (where an empty value disables browser rendering cleanly for testing or constrained environments), then searching the system `PATH` for `google-chrome`, `chromium`, `chromium-browser`, and `brave-browser`. No new Python or `.deb` runtime dependencies are added, and Core remains free of GTK imports.
- **Rendered DOM extraction**: Core invokes the browser with `--headless=new`, `--dump-dom`, `--virtual-time-budget=3000`, `--disable-gpu`, `--mute-audio`, `--autoplay-policy=no-user-gesture-required`, the same browser-like `User-Agent` used for the HTTP fetch, and a fresh temporary `--user-data-dir` that is always removed in a `finally` block.
- **Timeout and cancellation**: The browser subprocess is capped at a 15-second wall-clock timeout and monitored against the shared `cancel` event so cancellation terminates the subprocess immediately and raises `cancelled`.
- **Unified candidate pipeline**: Rendered HTML is fed into the same candidate-extraction, ad-domain filtering, player ranking, poster-thumbnail resolution, ephemeral request-context forwarding, and opaque container normalization pipeline used by static Fallback scan.
- **Trigger discipline**: Headless rendering runs only inside Fallback scan, and only when (a) static HTML contains a player `<video>` with empty/missing `src`, or (b) static HTML candidates produce no playable video. If the rendered DOM also yields no playable video (or no browser is installed), Fallback scan raises `no_video`, allowing `analyse` to re-raise any original Engine error (`login_required`, `engine_error`).

## Testing Decisions

- **Public seam only**: All tests exercise Core's public interface (`analyse` and `download`) against the real Engine (`yt-dlp`), the local HTTP test server, and real system Chromium when available — never mocking internal helpers or testing private functions directly.
- **Key scenarios covered**:
  - A page with a decoy bare link (`vidthumb.mp4`) and no real video raises `no_video` rather than downloading the preview thumbnail.
  - A page with a decoy `vidthumb.mp4` link AND `<video id="player_el" controls src="" poster="...">` whose inline script populates `src` with a `.vid` URL (serving MP4 bytes as `application/octet-stream`) finds the `.vid` Primary video via rendered Fallback scan, resolves the `poster` thumbnail, normalizes `Format.container` to `mp4`, saves a `.mp4` file, and leaves no temporary browser profile directories behind.
  - Disabling browser discovery via `VDL_BROWSER=""` on a JS-only empty-`src` page degrades gracefully to `no_video` without crashing.
  - Cancelling while a rendered Fallback scan is in flight terminates promptly and raises `cancelled`.
- **Prior art**: Follows the existing local `ThreadingHTTPServer` + `ffmpeg` fixture pattern in Core's test suite (`FallbackScan` and `OpaqueContainer` test classes).

## Out of Scope

- Bundling Chromium or adding Playwright / Selenium / WebKitGTK dependencies.
- Custom CDP WebSocket cookie extraction for cookies set *exclusively* inside JavaScript (revisit only if a real site requires it).
- Site-specific JavaScript deobfuscators or per-domain extractors.
- Bypassing login walls, DRM, geo-blocks, or CAPTCHA / anti-bot challenges.

## Further Notes

- Aligns with the updated **Fallback scan** definition in `GLOSSARY.md` and ADR `0001-headless-chromium-fallback-render.md`.
