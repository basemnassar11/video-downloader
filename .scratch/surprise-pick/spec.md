# Spec: Surprise me (random video discovery)

Status: ready-for-agent
Blocked by: `.scratch/parallel-downloads` (a Surprise pick is downloaded through the Download queue)

## Problem Statement

A user browsing a video site in the app has to find and copy a specific video page before the app can do anything. If they paste the site's home page or a listing page, analysis fails or picks something unrelated, because those pages have no single Primary video. There is no way to say "show me something from this site".

## Solution

On the paste screen, next to Analyse, a **Surprise me** button takes the pasted Page URL. It fetches that page, collects same-site links that look like video pages (**Candidate pages**), and checks random ones with the normal analysis path until one has a Primary video. That video, the **Surprise pick**, appears on the usual details page with its title, thumbnail and Formats, plus a **Skip** button. Download queues it as usual, and Skip looks for another. The app never downloads on its own, gives up after 5 failed tries, and says clearly when nothing was found.

## User Stories

1. As a user, I want a "Surprise me" button beside Analyse, so that I can discover a video from a site without hunting for a link.
2. As a user, I want Surprise me to use the URL I pasted, so that I can choose which site to explore.
3. As a user, I want to see progress like "Checking video 2 of 5…" while it searches, so that I know it hasn't hung.
4. As a user, I want a Cancel button while it searches, so that I can stop a slow search.
5. As a user, I want Escape to cancel the search, as it cancels analysis.
6. As a user, I want only links on the same site considered, so that I'm not sent to an unrelated site or an ad network.
7. As a user, I want "www." and the bare domain treated as the same site, so that ordinary links aren't missed.
8. As a user, I want links to other subdomains ignored, so that the pick stays on the site I pasted.
9. As a user, I want only links that look like video pages checked, so that time isn't wasted on about, login or category pages.
10. As a user, I want each candidate checked with the same analysis as Analyse (Engine first, then the Fallback scan), so that a Surprise pick is as reliable as a normal one.
11. As a user, I want candidates tried in random order, so that repeated presses show different videos.
12. As a user, I want the same candidate never checked twice in one search, so that tries aren't wasted.
13. As a user, I want the pick shown on the usual details page with title, thumbnail and Formats, so that it looks like any analysed video.
14. As a user, I want a Skip button on that page, so that I can ask for a different video.
15. As a user, I want Skip to continue from the links already collected, with a fresh budget of 5 tries, so that skipping is quick and doesn't refetch the site.
16. As a user, I want Download on a Surprise pick to queue it exactly like any other video, so that it lands in the Download queue.
17. As a user, I want nothing downloaded unless I press Download, so that discovery never uses my bandwidth or disk without asking.
18. As a user, I want the search to stop after 5 failed tries, so that it never runs forever.
19. As a user, I want "Couldn't find a video on this site after 5 tries" when all tries fail, so that I know the search really gave up.
20. As a user, I want "No video links found on this page" when the page has no Candidate pages, so that I know to paste a different page.
21. As a user, I want "No more videos to try on this page" when Skip has used up every candidate, so that I understand why Skip stopped working.
22. As a user, I want an unreachable or invalid URL to give the same plain-language error that Analyse gives, so that errors are consistent.
23. As a user, I want a pick's own Page URL kept, so that Retry and later actions use that video's page and not the site's home page.
24. As a user, I want "Start over" to return to the paste screen with my site URL still filled in, so that I can press Surprise me again.
25. As a keyboard user, I want Surprise me and Skip reachable with Tab and labelled for screen readers.

## Implementation Decisions

- **Glossary:** use Candidate page, Surprise pick, Page URL, Primary video, Engine and Fallback scan as defined in the glossary.
- **New headless module for discovery** (no GTK import). Its interface:
  - collect Candidate pages from a Page URL, with the page fetch injectable;
  - a searcher built from the candidates, an injectable analyse callable (Core's `analyse` in the app), a `random.Random` and an attempt limit of 5. Each call to "next pick" draws untried candidates at random, analyses each one, and returns the first Primary video found. It raises a "no video found" error once 5 tries in that call have failed, and a "no more candidates" error when the list is exhausted. It honours the cancel Event between and during tries.
- **Fetching** reuses the Fallback scan's existing HTML fetch (same browser user agent and cookie handling). Link extraction uses the standard library's HTML parser and resolves relative links against the page.
- **Same site:** the link's host equals the pasted page's host after removing a leading "www.". Only http(s) links count. Fragments are dropped and duplicates removed, and the pasted URL itself is excluded.
- **"Looks like a video page":** a path segment matches one of watch, video, videos, v, embed or clip, or the URL has a `v=` query parameter. This is a deliberately naive heuristic; site-specific rules come later if users ask for them. If no links match, the result is the "no Candidate pages" error, never a guess from all links.
- **Analysis errors on a candidate** (no video, unsupported, network) count as a failed try and move on. Only cancel stops the search early.
- **GUI:** a second button on the paste screen. The search runs on the existing background helper and shows the analysing page with a "Checking video N of 5…" label. The pick fills the existing details page, and a Skip button is shown only for Surprise picks. Errors use the existing error page with new messages: "no_candidates", "no_surprise" and "no_more_candidates" in Core's error categories, each with plain-language text.
- **Versioning:** bump VERSION to 1.2.0 and tag `v1.2.0`.

## Testing Decisions

- **A good test** drives the public discovery functions with a fake fetch and a fake analyse. It checks which URLs were analysed and what came back, never internal lists.
- **The offline test module** shared with the Download queue spec:
  1. Collecting from a fixture HTML keeps same-host video-looking links, ignoring "www.", and drops other hosts, other subdomains, non-video paths, the page itself and duplicates.
  2. With a seeded Random and a fake analyse that succeeds only for one URL, the pick is that video, and every URL analysed was a candidate.
  3. With a fake analyse that always fails, exactly 5 distinct candidates are analysed, then the "no video found" error is raised.
  4. A page with no matching links raises the "no Candidate pages" error without calling analyse.
  5. Calling "next pick" again after a success (Skip) never re-analyses a URL already tried, and the "no more candidates" error is raised once the list runs out.
- **GUI seam (the existing smoke script):** serve a local fixture page that links to the existing fixture videos, press Surprise me, and check the details page shows a pick with Skip visible.

## Out of Scope

- Crawling deeper than the pasted page, following pagination, or reading sitemaps.
- Site-specific candidate rules.
- Remembering picks or skipped videos between searches.
- Downloading automatically or in bulk.

## Further Notes

- Decisions come from the grilling session of 2026-12-03 (Q9, Q10, Q16, Q18).
- Each try can take several seconds because the Fallback scan may render the page in headless Chromium (ADR 0001), which is why the budget is small.
