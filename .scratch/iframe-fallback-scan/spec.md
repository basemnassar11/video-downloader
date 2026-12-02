# Iframe Embedded Player & Resolution-Aware Fallback Scan

Status: done

## Problem Statement

When a user pastes a **Page URL** whose **Primary video** is hosted inside an embedded `<iframe>` player (such as third-party video hosts embedded on aggregator pages like `site-b.example`), the **Engine** fails to find a video and the current **Fallback scan** only inspects `<video>` tags and media links in the outer page's HTML and rendered DOM. Because the outer page has no `<video>` element of its own, the app reports "No video was found on that page" even though the embedded player is right there in an `<iframe>`.

Additionally, when a page or embedded player exposes multiple direct-file renditions of the same **Primary video** in ascending order (for example `360.mp4`, `720.mp4`, and `1080.mp4`), the current **Fallback scan** stops at the first candidate that succeeds—silently delivering the lowest-resolution stream instead of the best available quality.

## Solution

Extend **Fallback scan** in two ways:

1. **Embedded player iframe following**: When the outer page yields no usable video candidates, inspect candidate `<iframe>` elements (1 level deep), prioritizing `allowfullscreen` embeds while skipping known ad domains and banner/strip ad slots. For each candidate iframe, pass the outer **Page URL** as `Referer`, try the **Engine** on the iframe URL first, and if needed scan the iframe's static HTML. Use the iframe URL as the `Referer` when probing and downloading media discovered inside that iframe, while keeping the outer page's title and **Page URL** for the user.
2. **Resolution-aware candidate ranking**: Within each candidate tier (`<video>`/`<source>` elements vs bare media links), rank HLS manifests (`.m3u8`) ahead of direct files and rank higher-resolution URLs (`2160`/`4k`, `1440`, `1080`, `720`, `480`, `360`, `240`) ahead of lower-resolution ones, preserving original order on ties.

## User Stories

1. As a user pasting a **Page URL** whose **Primary video** is embedded in a third-party `<iframe>` player, I want the app to find and analyse the video automatically, so that I can download it without manually hunting for embed URLs in browser DevTools.
2. As a user pasting a **Page URL** whose embedded player requires the outer page as HTTP `Referer`, I want **Fallback scan** to send the outer **Page URL** as `Referer` when fetching the iframe, so that referer-gated embeds return their video sources instead of empty stubs.
3. As a user downloading a video discovered inside an embedded iframe whose media server checks `Referer`, I want the app to send the iframe URL as `Referer` during both analysis and download, so that the download succeeds rather than failing with 403/404.
4. As a user pasting a **Page URL** surrounded by ad banners and smartpop iframes, I want **Fallback scan** to prioritize `allowfullscreen` player iframes and skip known ad domains and narrow banner slots, so that I get the **Primary video** instead of an advertisement.
5. As a user pasting a **Page URL** whose embedded player is a host natively supported by the **Engine**, I want **Fallback scan** to try the **Engine** on the iframe URL before scanning the iframe's HTML, so that I get full native **Format** selection whenever the **Engine** supports that embed host.
6. As a user pasting a **Page URL** whose static HTML already contains the player `<iframe>` (with no empty `<video>` tag on the outer page), I want **Fallback scan** to inspect static iframes before launching headless Chromium, so that analysis completes quickly and still works on machines without Chromium installed.
7. As a user pasting a **Page URL** whose player `<iframe>` is injected by JavaScript, I want **Fallback scan** to also inspect iframes discovered in the rendered DOM when static inspection finds nothing, so that JS-mounted embeds work too.
8. As a user analysing an iframe-embedded video, I want the returned video title and **Page URL** to come from the outer page I pasted (falling back to the iframe's title only if the outer page has none), so that my saved filename and UI display reflect the video's real title rather than `"1080"` or an embed ID.
9. As a user pasting a **Page URL** (or embedded player) that lists multiple direct-file resolutions in ascending order (such as `360.mp4`, `720.mp4`, `1080.mp4`), I want **Fallback scan** to pick the highest-resolution stream (`1080.mp4`) rather than the first one in the HTML, so that I always get the best quality by default.
10. As a user pasting a **Page URL** (or embedded player) that exposes both an HLS manifest (`.m3u8`) and direct MP4 files within the same candidate tier, I want **Fallback scan** to prefer the `.m3u8` manifest, so that the **Engine** can offer full multi-quality **Format** selection.
11. As a user pasting a **Page URL** whose direct-file candidates have no resolution hints in their URLs, I want **Fallback scan** to preserve their original document order, so that existing behavior on pages without resolution-tagged URLs does not regress.
12. As a user pasting a **Page URL** that contains only ad/banner iframes or unreachable iframes, I want **Fallback scan** to fail cleanly with a `no_video` error (or the original **Engine** error when applicable), so that the app never hangs or downloads ad content.
13. As a user cancelling analysis while **Fallback scan** is fetching or probing an embedded iframe, I want cancellation to stop promptly and report `cancelled`, so that the UI remains responsive.
14. As a user pasting a **Page URL** whose embedded iframe redirects a media candidate URL, I want redirect resolution to work inside iframe scans just as it does on outer pages, so that redirector-backed streams inside embeds also succeed.

## Implementation Decisions

- **Core module only (no UI changes)**: All changes live inside the headless Core extraction layer. The GUI and public `Video` / `Format` data structures remain unchanged; Fallback scan continues to return a single best **Format** source (plus converted **Audio-only formats**).
- **Iframe extraction from HTML**: Extend the HTML scanner to collect `<iframe>` elements alongside `<video>` / `<source>` elements, recording `src`, fullscreen capability (`allowfullscreen` attribute or `fullscreen` token in `allow`), and parsed `width` / `height` dimensions (handling pixel attributes and inline CSS dimension/aspect hints where present).
- **Iframe filtering and ranking**:
  - Resolve relative and protocol-relative (`//...`) `src` values against the page base URL and keep only `http://` / `https://` URLs.
  - Drop URLs matching known ad domains and drop obvious banner/strip ad slots (e.g., explicit height ≤ 120 px or ad-shaped strip aspect ratios without fullscreen capability).
  - Rank fullscreen-capable iframes ahead of other non-banner iframes, deduplicate while preserving order, and cap inspection at the top 3 iframes.
- **Fallback scan execution order**:
  1. Scan the outer page's static HTML for direct video/media candidates. If there is no empty `<video>` player and a candidate succeeds, return it.
  2. If there is no empty `<video>` player and no direct candidate succeeded, inspect candidate static iframes (1 level deep) before launching headless Chromium.
  3. If still unresolved, render the outer page DOM with headless Chromium (when available): try direct candidates from the rendered DOM first, then try any newly discovered iframes from the rendered DOM (skipping iframe URLs already tried in step 2).
  4. Never recurse beyond 1 iframe level, and never launch headless Chromium against iframe URLs themselves (Chromium CLI does not support injecting a custom `Referer` header, which breaks referer-gated embeds).
- **Per-iframe inspection flow**:
  - Check cancellation before each iframe fetch and probe.
  - First try the **Engine** directly on the iframe URL with a request context carrying `Referer: <outer page base URL>` and the browser `User-Agent`.
  - If the **Engine** does not succeed, fetch the iframe's static HTML (with a fresh per-iframe cookie jar, browser `User-Agent`, and `Referer: <outer page base URL>`), extract ranked media candidates from it, and probe them with a request context carrying `Referer: <iframe final URL>` and the iframe's cookie jar (including redirect resolution on Engine failure).
  - Preserve the outer page's `<title>` (falling back to the iframe's `<title>` only if empty) and set `page_url` to the originally pasted **Page URL** and `from_fallback = True`.
- **Resolution-aware candidate ranking**:
  - Preserve the existing tier priority: explicit player `<video>`/`<source>` elements > non-player `<video>`/`<source>` elements > bare media links.
  - Within each tier, apply a stable sort key that prioritizes HLS manifests (`.m3u8`) highest, then descending parsed resolution from URL path/filename tokens (matching standard heights such as `2160`/`4k`, `1440`, `1080`, `720`, `480`, `360`, `240`), with ties preserving original document order.
  - Preview-clip filtering continues to apply to non-player `<video>` elements and bare links on both outer pages and iframe HTML.
- **Glossary alignment**: Update the `Fallback scan` entry in the root glossary to note embedded player iframes alongside page HTML and rendered DOM.

## Testing Decisions

- **Single public seam**: Test exclusively through the Core public API (`analyse` and `download`) against local HTTP test fixtures—no unit tests against private helpers or internal HTML parser structures.
- **Good test criteria**: Every test asserts external behavior (returned `Video` metadata, `engine_url` / selected resolution, `from_fallback`, `download_context` / successful `download`, error category, and cancellation) rather than internal call counts or regexes.
- **Prior art**: Extend the existing Fallback scan and rendered Fallback test suites and local HTTP fixture server.
- **Key scenarios to cover**:
  - Static page with ad/banner iframes plus a `Referer`-gated `allowfullscreen` player iframe whose media stream also enforces iframe-URL `Referer` (verified end-to-end through both `analyse` and `download`, with `VDL_BROWSER=""` to prove Chromium is not required).
  - Embed or page listing `360.mp4`, `720.mp4`, `1080.mp4` in ascending order selects `1080.mp4`; a page with both `.m3u8` and `.mp4` in the same tier prefers `.m3u8`.
  - Outer page title and **Page URL** are preserved when the video comes from an iframe.
  - JS-injected `<iframe>` discovered via headless Chromium rendered DOM (guarded by Chromium availability).
  - Page with only ad/banner iframes or unreachable iframes returns `no_video`; cancellation during iframe fetch raises `cancelled`.

## Out of Scope

- Recursive / multi-level nested iframe traversal (iframe inside iframe).
- Exposing multiple separate direct-file URLs (e.g. `360.mp4`, `720.mp4`, `1080.mp4`) as separate selectable **Format** rows in the UI or adding per-**Format** URLs to `download`.
- Running headless Chromium on iframe URLs themselves or introducing browser automation frameworks (Playwright/Selenium/WebKitGTK).
- Site-specific extractors or hardcoded embed-host rules (all logic remains generic HTML/HTTP/Engine behavior).

## Further Notes

- Live verification should confirm that `https://site-b.example/hd/128842-second_title.html` resolves to the `1080.mp4` stream with the outer page's title and downloads cleanly, and that existing `site-a.example` rendered Fallback behavior remains intact.
