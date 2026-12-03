# Spec: Recognise more Candidate page shapes in Surprise me

Status: done
Follows: `.scratch/surprise-pick` (done)

## Problem Statement

A user pastes a site's home page and presses "Surprise me". On some sites, such as site-a.example and site-b.example, the search always ends with "no candidates", even though pasting one of their video pages directly analyses fine. The user can't get a Surprise pick from those sites at all.

Diagnosis (done on 2026-12-03 by fetching both home pages through the Fallback scan's fetch):

- Neither site blocked the request. The fetch succeeded with no challenge page and no network error.
- The video links are in the plain HTML. site-a has 2,296 links, 210 of them shaped `/post/<hex id>.html`. site-b has 264 links, 107 of them shaped `/hd/<numeric id>-<slug>.html`.
- Analysing one of those video pages directly succeeds on both sites.
- Link collection drops every one of these links. A link only counts as a Candidate page when a path segment is one of a few fixed words (watch, video, videos, v, embed, clip) or the query has a `v` parameter. Neither site uses those words, so there are zero Candidate pages and the search ends with `no_candidates`.

## Solution

Widen what counts as a Candidate page with general rules, not per-site cases. Surprise me will then find Candidate pages on sites whose video pages are addressed as posts or by a numeric id. Every site that works today keeps working.

## User Stories

1. As a user, I want Surprise me to find videos when I paste the home page of a site whose video pages live under `/post/…`, so that I get a Surprise pick instead of "no candidates".
2. As a user, I want Surprise me to find videos on sites whose video page addresses start with a numeric id, like `/hd/128843-some-title.html` or `/12345/some-title`, so that sites with that common layout work.
3. As a user, I want sites that already work (`/watch?v=…`, `/video/…`, `/videos/…`, `/embed/…`, `/clip/…`, `/v/…`) to keep working exactly as before, so that the fix breaks nothing I rely on.
4. As a user, I want category, tag, performer and listing pages (like `/Drama.html`, `/category/…`, `/people/…`, `/blog/<id>/0.html`) mostly left out, so that my limited tries go to real video pages.
5. As a user, I accept that a few non-video pages (a dated archive like `/2024/…`) can become Candidate pages, so that real video pages are not missed. A wasted try costs one attempt; a missed site costs the whole feature.
6. As a user, I want the error "no candidates" to still appear when a page really has no video-looking links, so that I know to paste a different page.
7. As a user, I want the search to keep the same number of tries per Surprise search, so that it takes no longer than before.
8. As a maintainer, I want the rule kept general, with no site names in the code, so that it helps other sites with the same layouts and needs no upkeep per site.
9. As a maintainer, I want an offline regression test with page fixtures shaped like both sites, so that the bug can't come back silently.

## Implementation Decisions

- Only the discovery module changes. Its interface stays the same: collect candidates from a Page URL with an injectable fetch, then search them.
- The video-page test on a link accepts it when any one of these holds:
  1. A path segment is one of the existing video words, with **`post` added**.
  2. The query has a `v` parameter (unchanged).
  3. **New:** a path segment *starts with* a numeric id of at least 4 digits, such as `128843-slug`, `12345` or `12345.html`. It must start with the digits: a hex id like `5f3950a938042` does not match, which keeps site-a's blog listings out.
- No ranking: all Candidate pages that pass are drawn at random, as today. The known limit is that date paths like `/2024/05/…` pass; the code marks this with a `ponytail:` comment naming ranking (video words first) as the upgrade if wasted tries become a problem.
- No site-specific words such as `hd`.
- Version: patch bump 1.3.1 → 1.3.2, tagged `v1.3.2`. Done on a branch (a worktree) from the current commit and merged into main, so the user's uncommitted 1.4.0 work is left alone. When that work is committed later, `VERSION` keeps 1.4.0.
- No changes to the glossary: **Candidate page** ("a same-site link whose address looks like a video page") still holds. No ADR, since the change is easy to reverse.

## Testing Decisions

- A good test checks only external behaviour: given a Page URL and the HTML its fetch returns, which Candidate pages come back (or `no_candidates`). It doesn't call the private link test directly.
- One seam: collecting candidates with an injected fake fetch. That seam exists already, and the current offline discovery tests use it. No new seams.
- New regression case(s) in the offline discovery tests:
  - An site-a-shaped fixture: `/post/<hex>.html` links are accepted; `/blog/<hex>/0.html` and `/Drama.html` links are rejected.
  - An site-b-shaped fixture: `/hd/<id>-<slug>.html` links are accepted; `/category/…` and `/people/…` links are rejected.
- The existing fixture (watch, videos, clip, embed, `?v=`, other host, subdomain, self link, mailto) must still give exactly the same result, which proves current sites still work.
- Run the core, offline discovery and fallback test suites; all must pass.
- Prior art: the existing offline tests that check collection keeps only same-site, video-looking links.

## Out of Scope

- Links that scripts build after the page loads (not in the plain HTML).
- Sites that block or challenge the fetch (the `network` error).
- Ranking or weighting Candidate pages.
- Changing the number of tries, the Searcher, or how a Surprise pick is offered.
- Any change to the user's uncommitted 1.4.0 UI work.

## Further Notes

- Pre-commit cap: staged files ≤ 5,000 tokens (bytes / 4). The offline discovery test file is about 142 lines; check its size after adding fixtures, and if it gets close to the cap, split it in a pure-move commit first.
- The implementer should run the new rule once against both live home pages and confirm a healthy candidate count and a working Surprise pick. This isn't a test; the offline fixtures are the lasting check.
