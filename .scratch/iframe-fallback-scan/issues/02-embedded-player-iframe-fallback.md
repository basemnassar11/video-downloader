# 02: Embedded player iframe following in Fallback scan

**What to build:** When a pasted **Page URL** embeds its **Primary video** inside a cross-origin or referer-gated `<iframe>` player (surrounded by ad/banner iframes), **Fallback scan** follows the player iframe (1 level deep) and returns the best **Format** with the outer page's title and **Page URL** so the user can analyse and download it seamlessly.

**Blocked by:** 01: Resolution-aware candidate ranking in Fallback scan

**Status:** done

- [x] HTML scanning extracts `<iframe>` candidates, resolving relative and protocol-relative `src` URLs to `http(s)`, filtering out known ad domains and banner/strip slots (e.g. explicit height ≤ 120 px without fullscreen capability), ranking `allowfullscreen` / `allow="...fullscreen..."` iframes first, deduplicating, and capping at the top 3 iframes.
- [x] When the outer page has no empty `<video>` player and no direct media candidate succeeds, static iframes are inspected before launching headless Chromium so static embeds resolve quickly and work even without Chromium installed.
- [x] When headless Chromium runs on the outer page and rendered direct candidates fail, newly discovered iframes from the rendered DOM (not already tried statically) are also inspected; headless Chromium is never launched on iframe URLs themselves and traversal never recurses beyond 1 level.
- [x] Each candidate iframe is tried with the **Engine** first using `Referer: <outer page URL>`, then fetched as static HTML (with a per-iframe cookie jar and `Referer: <outer page URL>`), scanning its candidates (with resolution ranking and redirect resolution) and probing/downloading media with `Referer: <iframe final URL>`.
- [x] Returned video metadata preserves the outer page's title (falling back to the iframe's title only when empty), sets `page_url` to the originally pasted **Page URL**, and sets `from_fallback = True`.
- [x] Cancellation during iframe fetching or probing raises `cancelled`; pages with only ad/banner or unreachable iframes fail cleanly with `no_video` (or the original **Engine** error when applicable).
- [x] End-to-end tests through the Core public `analyse` and `download` seams verify referer-gated static iframes alongside ad banners (with Chromium disabled), iframe-Referer media downloads, outer title/Page URL preservation, JS-injected iframes (when Chromium is available), ad-only/unreachable iframe failure, and cancellation.
