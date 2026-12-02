# Spec: Opaque Media Extensions & Protected Fallback Scan

Status: ready-for-agent

## Problem Statement

When a user pastes a Page URL whose embedded `<video>` element points to an opaque or non-standard media URL (such as a relative CDN path ending in `.vid`), lacks explicit `width`/`height` attributes, or is served from a CDN that checks `Referer` and session cookies, the app fails to extract or download the Primary video—or saves it with an unplayable `.vid` extension and no thumbnail.

Today:
- If the Engine fails with a `403` (`login_required`) or a generic `engine_error` on a protected CDN page, the Fallback scan never runs.
- The Fallback scan fetches HTML with a bare `User-Agent` and no session cookie jar, and never forwards the Page URL as `Referer`, the browser-like `User-Agent`, or page-fetch cookies to the Engine during analysis or download.
- Player `<video>` elements that have `controls` and `poster` (but no `width`/`height`) are not prioritized over plain background `<video>` tags, and their `poster` image is discarded even when the Engine returns no thumbnail.
- Even when the Engine succeeds on a `.vid` URL (with `Content-Type: video/mp4` or `application/octet-stream`), it reports the container as `vid` and saves `Title.vid`, which desktop video players often fail to open.

## Solution

Improve video extraction, Fallback scan, and container handling across the general class of HTML-embedded video pages (with no site-specific hacks):
- Run the Fallback scan when the Engine cannot extract a video due to `no_video`, `login_required`, or `engine_error`, while preserving the original Engine error if the Fallback scan finds nothing.
- Capture ephemeral request context (`Referer`, browser-like `User-Agent`, and in-memory session cookies) when the Fallback scan fetches a Page URL, and pass it to the Engine during both analysis and download without persisting cookies to disk.
- Prioritize player-like `<video>` elements (`width`+`height`, `controls`, or `poster`) when ranking candidates, accept any URL extension inside `<video src>` / `<source src>`, and use the resolved `poster` URL as the Primary video's thumbnail when the Engine provides none.
- Detect the real container for opaque/non-standard extensions (such as `.vid`) using HTTP `Content-Type` and lightweight header-byte sniffing on both the main Engine path and the Fallback scan path, showing the real container in the Format list and saving the downloaded file with that playable extension.

## User Stories

1. As a user pasting a Page URL with a `<video src="/cdn/.../file.vid">` element, I want the app to find the Primary video, so that non-standard media extensions work just like `.mp4`.
2. As a user on a site whose CDN requires the Page URL as `Referer`, I want the app to send the Page URL as `Referer` when analysing and downloading Fallback scan candidates, so that protected streams do not fail with HTTP 403.
3. As a user on a site that sets a session cookie when loading the page and requires that cookie to fetch the video file, I want the app to forward the page-fetch session cookies to both analysis and download, so that CDN-tokenised videos download reliably.
4. As a user who cares about privacy and clean state, I want captured session cookies to stay strictly in memory for the current video and never be persisted to disk across runs, so that unrelated sites never see leftover cookies.
5. As a user pasting a Page URL where the Engine hits a 403 or generic extraction failure on a public embedded video, I want the app to automatically try the Fallback scan before giving up, so that public videos behind header-checking CDNs still work.
6. As a user pasting a genuinely private or login-only Page URL, I want the app to still show the "needs you to sign in" error if the Fallback scan finds no video, so that I am not misled by a "no video found" message.
7. As a user pasting a DRM-protected, geo-blocked, unreachable, or malformed Page URL, I want the app to fail fast with the exact existing error without wasting time on a Fallback scan, so that feedback remains immediate and accurate.
8. As a user cancelling analysis while a Fallback scan or container probe is in progress, I want cancellation to take effect promptly, so that I am never stuck waiting.
9. As a user on a page with a background/decorative `<video>` tag above the main player `<video controls poster="...">`, I want the app to prefer the player `<video>` as the Primary video even when it has no `width`/`height` attributes, so that I download the actual video instead of a decorative loop.
10. As a user on a page with an ad-domain `<video>` tag alongside a player `<video>` tag, I want ad-domain candidates to continue being skipped, so that I never download an advertisement.
11. As a user on a page whose `<video>` tag includes a `poster` attribute (including protocol-relative URLs like `//cdn.example.com/thumb.webp`), I want the app to show that poster as the Primary video's thumbnail when the Engine returns none, so that I can visually confirm I got the right video.
12. As a user on a page with bare links in HTML or inline scripts, I want bare-link scanning to stay restricted to explicit media extensions (`.mp4`, `.webm`, `.m3u8`) while `<video src>` / `<source src>` accepts any extension, so that unrelated `.vid` text or non-media links are not misidentified as videos.
13. As a user whose Primary video comes from a `.vid` URL served as `video/mp4`, I want the Format list to display `MP4` (not `VID`), so that I know the real container before downloading.
14. As a user whose Primary video comes from a `.vid` URL served as `application/octet-stream`, I want the app to inspect the stream's header bytes to identify the real container (e.g., MP4, WebM, MKV, HLS/M3U8, FLV), so that generic MIME types still produce an accurate container label.
15. As a user downloading a video whose source URL ended in `.vid` (whether found by the Engine directly or by the Fallback scan), I want the saved file to use the detected playable extension (e.g., `Title.mp4`), so that my desktop video player opens it without renaming.
16. As a user choosing an Audio-only format (such as MP3 or M4A conversion) on a video whose source URL ended in `.vid`, I want audio extraction to continue working normally and save with the chosen audio extension, so that audio-only downloads are unaffected.
17. As a user whose Primary video has an opaque extension whose `Content-Type` and header bytes are genuinely unrecognizable, I want the app to fall back gracefully to the original extension rather than failing, so that the download still completes.
18. As a user on a site whose video URL is only generated at runtime by JavaScript and absent from the raw HTML, I want the app to remain lightweight without launching a headless browser and report `no_video` cleanly, so that the app stays fast and within its native dependency footprint.

## Implementation Decisions

- **Module scope**: Changes are confined to Core and the project glossary; the GUI and packaging layers require no structural changes because they already consume `PrimaryVideo`, `Format`, and `AppError` through Core's public interface.
- **Fallback scan trigger and error preservation**:
  - When the Engine fails during analysis with `no_video`, `login_required`, or `engine_error`, Core attempts the Fallback scan.
  - If the Fallback scan succeeds, it returns the resulting `PrimaryVideo`.
  - If the Fallback scan finds no video (raises `no_video`), Core re-raises the original Engine `AppError` so genuinely login-required or broken-engine errors are never downgraded to `no_video`.
  - Fail-fast categories (`invalid_url`, `drm_protected`, `geo_blocked`, `network`, `engine_missing`, `cancelled`) bypass the Fallback scan completely.
- **Static-HTML Fallback scan boundary**:
  - The Fallback scan remains strictly static-HTML (no headless browser or JS execution).
  - The glossary definition of **Fallback scan** is updated to reflect that it runs whenever the Engine cannot extract a video.
- **Candidate extraction, ranking, and poster capture**:
  - HTML parsing captures each `<video>` element's sources (from `<video src>` and child `<source src>`), its `poster` attribute (if present), and player signals: explicit dimensions (`width` and `height`), `controls`, and `poster`.
  - `<video>` / `<source>` URLs are accepted regardless of path extension (including `.vid` or extensionless paths); bare-link regex matching remains restricted to explicit media extensions (`.mp4`, `.webm`, `.m3u8`).
  - Ranking prefers `<video>` elements that carry player signals (`width`+`height`, `controls`, or `poster`) ahead of bare `<video>` tags, and `<video>` elements ahead of bare links, while continuing to filter out known ad domains and deduplicate resolved URLs.
  - When the Engine returns no thumbnail for the selected candidate, Core sets `PrimaryVideo.thumbnail` to the candidate `<video>` element's resolved `poster` URL (handling relative and protocol-relative URLs via standard URL resolution against the final page URL).
- **Ephemeral request context**:
  - The Fallback scan fetches the Page URL with a standard browser-like `User-Agent` and an in-memory HTTP cookie jar.
  - The captured request context (`Referer` set to the final Page URL, `User-Agent`, and serialized session cookies) is stored in memory on `PrimaryVideo` (defaulting to empty for direct Engine results).
  - Whenever Core invokes the Engine on a candidate URL during Fallback scan analysis or later during download, it passes the captured `Referer` and `User-Agent` flags and, if cookies were captured, writes them to a temporary Netscape-format cookie file for the duration of that subprocess call and removes the temp file immediately in cleanup. No cookies are ever persisted across runs.
- **Opaque container normalization**:
  - Core maintains a set of recognized playable container extensions (`mp4`, `webm`, `mkv`, `m4a`, `mp3`, `mov`, `ts`, `flv`, `ogg`, `opus`, `aac`, `wav`, `m3u8`).
  - On both the direct Engine path and the Fallback scan path, when a Format has an opaque/unrecognized container (such as `vid`) or missing container, Core probes the media URL (carrying any captured request context) using a lightweight ranged `GET` request (e.g., first few kilobytes) to inspect:
    1. HTTP `Content-Type` (mapping known video/audio/HLS MIME types to their canonical extensions), and
    2. If `Content-Type` is absent or generic (`application/octet-stream`, `binary/octet-stream`, etc.), header magic bytes: ISO BMFF `ftyp` box → `mp4`, EBML header (`1A 45 DF A3`) → `webm` (if `webm` doctype) or `mkv`, `#EXTM3U` → `m3u8`, `FLV` → `flv`, `OggS` → `ogg`.
  - If a real container is detected, Core updates `Format.container` (on both curated and raw formats) and marks the container as normalized. If unrecognizable or if the probe fails, Core preserves the original extension.
  - During download, when downloading a single-stream non-converted Format whose container was normalized from an opaque extension, Core passes an explicit output template using the normalized container extension instead of relying on the Engine's raw `%(ext)s`, so the saved file has the playable extension without re-encoding or requiring `ffmpeg`.

## Testing Decisions

- **Single existing seam**: All automated tests exercise Core's public interface (`analyse` and `download`) against the real Engine subprocess and the local HTTP fixture server—never mocking internal helpers, HTML parsers, cookie jars, or Engine CLI arguments.
- **What makes a good test**: Tests assert only on observable outputs (`PrimaryVideo` fields, `Format.container`, returned saved file path and extension, file existence, and `AppError.category`), run offline against locally generated ffmpeg fixtures, finish in seconds, and would still pass if Core were refactored internally.
- **Module tested**: Core (extending the existing Core test suite).
- **Prior art**: The existing Core test suite already spins up a local threaded HTTP server serving ffmpeg-generated MP4/DASH/HLS fixtures and HTML pages, symlinks the real Engine into a temporary data directory, and uses a fake Engine script only for error categories that cannot be reproduced locally.
- **New fixture scenarios**:
  - A page with `<video id="player_el" src="/cdn8/.../clip.vid" poster="//.../thumb.webp" controls playsinline></video>` serving real MP4 bytes as `video/mp4` and as `application/octet-stream` → `analyse` returns `Format.container == "mp4"` and resolved `thumbnail`, and `download` saves a `.mp4` file.
  - A page that sets a session cookie on the Page URL and returns HTTP `403` on the `.vid` URL unless both that cookie and `Referer: <Page URL>` are sent → `analyse` succeeds via Fallback scan, `download` produces the playable `.mp4` file, and no temporary cookie files remain in the save or temp directories.
  - A page with a bare `<video src="bg.mp4">` before a `<video src="clip.vid" controls poster="...">` → `analyse` chooses the player video as the Primary video.
  - A genuinely `403` / login-required page with no video → Fallback scan finds nothing and `analyse` still raises `login_required` (never `no_video`).
  - A `.vid` URL returning `application/octet-stream` with unrecognized bytes → gracefully preserves the original extension.

## Out of Scope

- Rendering pages in a headless browser or executing page JavaScript to uncover dynamically injected `<video src>` URLs.
- Site-specific extractors, URL decoders, or hardcoded domain rules.
- Persisting cookies across app sessions or importing cookies from the user's browser.
- Bypassing login walls, DRM, or anti-bot/CAPTCHA challenges.
- Re-encoding or remuxing `.vid` payloads whose internal stream is already a standard container (extension normalization only).

## Further Notes

- Vocabulary follows the project glossary: `Page URL`, `Primary video`, `Format`, `Audio-only format`, `Engine`, `Fallback scan`.
- Verified empirically with the local Engine: `yt-dlp -J` reports `ext: "vid"` for `.vid` URLs even when the HTTP response carries `Content-Type: video/mp4`, confirming that container normalization must run on both the direct Engine path and the Fallback scan path.
