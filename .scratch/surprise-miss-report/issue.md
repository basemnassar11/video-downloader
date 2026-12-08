# Say why each Surprise try was a Miss

Status: done
Spec: [spec.md](spec.md)

## Problem

A Surprise search that finds nothing ends on the error page with only "Couldn't find a video of 10 minutes or more on this site after 5 tries." and "Try again, or paste a different page." (`engine.py:40-43`). The search knows why every try failed: `Searcher.next_pick` keeps one outcome per try—a category such as `no_video`, `login_required` or `network`, or `None` for a video that was analysed but passed over for length (`discovery.py:90, 109, 113`)—and then throws them away when it gives up (`discovery.py:92-94, 114`). The user cannot tell an empty site from a site whose Candidate pages are search pages, from a site that needs sign-in, from an Engine that is out of date.

The repo's only open `needs-info` issue is blocked on exactly this information: `.scratch/fewer-surprise-misses/issue.md:13-15` asks for the site and the Candidate pages a failed Surprise search tried. Ticket 08 already found a real case, with about 24 of site-c's 64 Candidate pages being real videos (`.scratch/architecture-deepening/issues/08-probe-unknown-duration.md:8`). Product principle 4 says a failure explains itself and offers the next step (`PRODUCT.md:49`); "paste a different page" does neither.

## Proposal

When a Surprise search gives up, the error page lists each Miss: the Candidate page that was tried, and why it gave no Surprise pick—no video, shorter than ten minutes (with its length when known) or length unknown, sign-in needed, copy-protected, not available here, a network failure, or an Engine that is out of date. The Searcher records one Miss per try and attaches the list to the `no_surprise` or `no_more_candidates` error; the error page shows it under the existing message and advice. Which links count as Candidate pages, the budget of five tries and the ten-minute minimum do not change.

## First slice

`Searcher.next_pick` keeps `(Candidate page URL, reason, duration when known)` for every try and builds a short plain-language list into the `AppError`'s detail. `pages.show_error` already renders `e.detail` (`pages.py:126-127`), so no new widget is needed. Each line shows the page's host and path (query kept) and the reason; there are at most five lines. Offline test: a search whose tries are a `no_video` page, a 60-second video and a `network` failure raises `no_surprise` with all three pages and reasons in the detail; a search whose every try is `network` or `engine_outdated` carries its pages too. GUI smoke: the `no_surprise` error screenshot shows the list. A later slice can move the list into an expander if the status page gets too tall.

## Evidence

- `discovery.py:90, 109, 113`: one outcome per try, kept only as a category or `None`
- `discovery.py:92-94, 114`: `give_up` raises the category and discards the outcomes
- `engine.py:40-43`: the generic `no_surprise` and `no_more_candidates` copy
- `pages.py:120-127`: the error page already shows `AppError.detail`
- `.scratch/fewer-surprise-misses/issue.md:13-15`: triage waits on the site and Candidate pages a failed search tried
- `.scratch/architecture-deepening/issues/08-probe-unknown-duration.md:8`: about 24 of site-c's 64 Candidate pages were real videos
- `PRODUCT.md:49`: Product principle 4, failures explain themselves and offer the next step

## Considered and set aside

- Show all formats keeps the curated Formats: a real defect (the switch drops the MP3/M4A rows and pre-selects a silent video-only stream), size S, but it affects one secondary switch rather than every failed search. Runner-up.
- Open the finished file from its notification: explicitly deferred in `.scratch/download-done-notification/issue.md:28`, but it saves one click and nothing more.
- Reuse tried Candidate pages across Surprise presses: ruled out by `.scratch/surprise-pick/spec.md` ("Remembering picks or skipped videos between searches").
- Remember the last Format: ruled out by `.scratch/surprise-only-flow/spec.md` ("Remembering the user's last-picked quality").
- Fallback scan re-analysing the same media URL in later passes: real, size S, but no report of the cost mattering and it changes scan behaviour.

## Comments

### Grilling decisions (2026-12-08)

1. **Scope:** every Miss since the Searcher was created, including earlier Skips. The message still reports the current call's five-try budget.
2. **Presentation:** the existing `AppError.detail`, which the error page already renders; no new widget. An expander can come later.
3. **Which errors:** every Searcher error raised after at least one try — `no_surprise`, `no_more_candidates`, and a uniform `network` or `engine_outdated`. Never `engine_missing` or `cancelled`.
4. **Reasons:** short fixed phrases — no video, shorter than ten minutes (m:ss), length unknown, sign-in needed, copy-protected, not available here, network failure, engine out of date, engine failed.
5. **Shape:** a `Tried on <site>:` heading, the five most recent Misses as `path?query · reason`, then one `Earlier: <n> Misses · <reason counts>` line only when there are more than five.
6. **Copy details:** left out of the first slice.
7. **Records:** no glossary term, no ADR (easy to reverse).
8. **Version:** minor bump to 1.11.0 at implementation.

### Shipped (1.11.0)

Both tickets are done: `discovery.py` records a `Miss` per try on the Searcher, and every give-up after at least one try carries the list in the `AppError`'s detail, which the error page already renders. Offline coverage is `test_miss_report_offline.py`; the GUI state is `tools/smoke_miss_report.py`. This unblocks `fewer-surprise-misses`, which can now be triaged from a photographed error page.
