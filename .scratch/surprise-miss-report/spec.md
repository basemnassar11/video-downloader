# Spec: Say why each Surprise try was a Miss

Status: ready-for-agent
Issue: [Say why each Surprise try was a Miss](issue.md)

## Problem Statement

A Surprise search that finds nothing ends on the error page with only "Couldn't find a video of 10 minutes or more on this site after 5 tries." or "No more videos of 10 minutes or more to try on this page.", plus "Try again, or paste a different page."

The search knows what it tried. The Searcher analyses Candidate pages one by one and records whether each was a Miss, but it discards the reasons when it gives up. The user cannot tell whether the site had no long videos, whether the Candidate pages were search or date-archive pages with no video, whether the pages needed sign-in, whether the Engine was out of date, or whether the site was unreachable. The only offered next step is generic.

The repo's `fewer-surprise-misses` issue is blocked on exactly this information, and a real site already showed about two thirds of its Candidate pages were search pages rather than videos. Product principle 4 says a failure explains itself and offers the next step; "paste a different page" does neither.

## Solution

When a Surprise search gives up, the error page shows the Misses it recorded: a heading naming the site, one line for each of the five most recent Candidate pages with a short reason, and, when earlier Skips also produced Misses, one summary line counting those earlier reasons.

The reasons are short fixed phrases: no video; shorter than ten minutes, with the length when known; length unknown; sign-in needed; copy-protected; not available here; network failure; engine out of date; engine failed. The list appears for a search that ends with no Surprise pick, no more Candidate pages, or a uniform network or outdated-Engine failure. It does not appear when the search ends at once because the Engine is missing, or when the user cancelled. The error message and advice stay as they are, and the existing Retry or Update engine action keeps working.

Nothing changes about which links count as Candidate pages, the five-try budget, or the ten-minute minimum. The user can see which page to try next, and the maintainer can triage the blocked `fewer-surprise-misses` issue from a screenshot.

## User Stories

1. As a user whose Surprise search finds nothing, I want to see the Candidate pages it tried, so that I know the search reached real pages.
2. As that user, I want a short reason beside each page, so that I can tell why it was a Miss.
3. As a user, I want the most recent Misses listed individually, so that I can act on the pages closest to the failure.
4. As a user who pressed Skip several times, I want a summary of earlier Misses, so that the error page stays readable without hiding them.
5. As that user, I want the earlier summary to count reasons, so that I can see the shape of the whole search.
6. As a user, I want the site named once, so that each line can show the page path and query.
7. As a user, I want the query kept, so that the exact video page can be identified.
8. As a user, I want a too-short video to show its length, so that I know it was a real video but shorter than ten minutes.
9. As a user, I want a video with no known length to say "length unknown", so that I understand why it was passed over.
10. As a user, I want a page with no video to say "no video", so that I can tell it was not a video page.
11. As a user, I want a page that needs sign-in to say "sign-in needed", so that I know the site's sign-in wall is the cause.
12. As a user, I want a copy-protected page to say "copy-protected", so that I know the app will not circumvent it.
13. As a user, I want a page not available in my country to say "not available here", so that I know it is a regional limit.
14. As a user, I want a network failure to say "network failure", so that I can check my connection.
15. As a user, I want an out-of-date Engine to say "engine out of date", so that I can use Update engine.
16. As a user, I want an Engine failure to say "engine failed", so that I can use the existing remedy.
17. As a user whose every try failed the same way, I want the Miss list on a uniform network or outdated-Engine error, so that I can see the pages that failed with that cause.
18. As a user whose Engine is missing, I want no Miss list, so that the existing Set up page stays focused.
19. As a user who cancels a search, I want no Miss list, so that the app does not explain a stop I chose.
20. As a user, I want the error message and advice unchanged, so that the new detail does not replace the plain-language cause.
21. As a user, I want the existing Retry, Update engine or Set up action to keep working, so that the list is additive.
22. As a user, I want the Miss list as plain text in the error page, so that links and `&` show exactly as typed.
23. As a user with a 640×640 window, I want at most five recent Misses plus one summary line, so that the error page does not overflow.
24. As a user with fewer than six Misses, I want no earlier summary line, so that the page does not add noise.
25. As a user, I want the list to cover every Miss since the Searcher was created, including earlier Skips, so that I see the whole search.
26. As a user whose Skip runs out of Candidate pages, I want the list, so that I know why Skip stopped.
27. As a user who presses Retry after the initial Surprise search fails, I want a fresh search with a fresh Miss list, so that old Misses do not accumulate.
28. As a user who presses Retry after a failed Skip, I want the same search continued rather than restarted, so that Skip never re-analyses a page it already tried.
29. As a user, I want the list only after at least one try, so that an invalid link or a page with no Candidate pages does not show an empty list.
30. As a user who uses only the keyboard, I want the Miss list in the existing error page with no new controls, so that reading it needs no new interaction.
31. As the maintainer, I want a failed search to name the site and Candidate pages, so that the `fewer-surprise-misses` issue can be triaged without guessing.
32. As the maintainer, I want the Miss reasons to be stable short phrases, so that reports compare across searches.
33. As a user, I want no Copy button in this slice, so that the error page keeps its current actions.
34. As a user, I want the list in the app's plain voice, so that it reads like the rest of the error page.
35. As a user, I want no change to the Candidate page rules, the five-try budget or the ten-minute minimum, so that the search behaves exactly as before.
36. As a user, I want no new permission, network call or saved file, so that the report stays local.
37. As a user, I want a Miss on a different host to name that host on its line, so that a redirect or an unusual Candidate page is still identifiable.
38. As a user, I want the recent Misses in the order they were tried, so that I can follow the search.
39. As a user, I want the earlier summary to cover every earlier Miss, so that nothing is silently dropped.
40. As a user, I want the error page's suggestion (Try again, or paste a different page) to stay, so that the next step is still there.
41. As a user, I want the Miss list to be a report, not a new search, so that it never starts another try on its own.

## Implementation Decisions

- **The Searcher is the only production change.** The GUI already renders an `AppError`'s detail in the error page description, so this slice adds no widget, action or page. The list is plain text.
- **A Miss** is the Candidate page URL, the outcome (the failure's category, or "passed over" when a Primary video was analysed but not offered), and the Primary video's duration when one is known. The Searcher keeps the Misses in tried order across its lifetime, including Misses from earlier Skip calls.
- **The current call still decides the error.** The uniform `network` and `engine_outdated` categories and the `no_surprise` versus `no_more_candidates` choice come from the tries in the call that ended. The accumulated Misses are only the report; they never change the category or the Miss rule.
- **Where the list goes.** The Searcher renders the Misses into the `AppError`'s detail and raises the error with it. The error page's existing markup escaping shows the text; no new error field or widget is needed in this slice.
- **When the list is attached.** Every Searcher error raised after at least one try carries the Misses: `no_surprise`, `no_more_candidates`, and a uniform `network` or `engine_outdated`. `engine_missing` and `cancelled` never carry a list. If the accumulated Miss list is empty, no detail is added. `invalid_url` and `no_candidates` are raised before the Searcher and are unchanged.
- **The list's shape.** A heading `Tried on <site>:` uses the search's site (the first Candidate page's host and port, which `collect_candidates` makes the same site as the pasted page). Up to five most recent Misses follow, one per line, as `<path?query> · <reason>`. A Miss on a different host names that host on its line. When more than five Misses exist, an `Earlier: <n> Miss(es) · <reason counts>` line follows the five recent lines. Fewer than six Misses means no earlier line.
- **The reasons** are fixed strings: "no video", "shorter than ten minutes (m:ss)", "length unknown", "sign-in needed", "copy-protected", "not available here", "network failure", "engine out of date", "engine failed". An unexpected category uses "couldn't analyse".
- **The error message, remedy and advice stay unchanged.** The detail follows the message and the advice still closes the page, because the error page already renders detail then advice; no presentation code changes. For errors that have a remedy, the error page already omits the advice; that behaviour does not change.
- **No persistence.** The Misses live only on the Searcher and in the raised AppError; nothing is written to disk, sent anywhere, or kept after the search ends. Pressing Retry after the initial Surprise search starts a new Searcher and a new list. Retrying a failed Skip continues the same Searcher, so its report covers that whole search; Skip never re-analyses a Candidate page.
- **No glossary term or ADR.** **Miss**, **Candidate page**, **Surprise pick**, **Primary video**, **Engine**, **Page URL** and **Fallback scan** already carry the vocabulary; the change is easy to reverse.
- **Versioning.** Minor bump to 1.11.0 with a matching tag at implementation, per the repo's versioning rule.
- **The other four features from the same grilling are not part of this spec:** Show all formats superset, notification Open, thumbnail request context, and Fallback duplicate runs are separate issues.

## Testing Decisions

- **What makes a good test:** drive the Searcher's public `next_pick` with a fake analyse and a seeded random, then check the raised `AppError`'s category and detail. Never inspect the Searcher's private Miss list. For the GUI, drive the real window in the existing smoke check with a fake analyse and check the error page's rendered description. The existing seams are the only seams: the Searcher offline seam and the GUI smoke seam. No new seam is added.
- **Offline tests** (prior art: the discovery tests with fake fetch/analyse, seeded Random and AppError categories):
  1. A search with one `no_video` page, one 60-second video and one `network` failure raises `no_surprise`, with the site heading, the three lines and their reasons in the detail.
  2. A too-short video shows its length; a video with no known length says "length unknown".
  3. A search whose every try is `network` raises `network` with all tried pages in the detail.
  4. A search whose every try is `engine_outdated` raises `engine_outdated` with all tried pages in the detail.
  5. `engine_missing` and `cancelled` carry no Miss list.
  6. A search with more than five Misses shows the five most recent plus an `Earlier:` summary counting the rest by reason.
  7. A Skip that runs out of Candidate pages raises `no_more_candidates` with the Misses accumulated since the Searcher was created.
  8. A search that finds a Surprise pick after some Misses exposes no list; a later Skip that fails includes those earlier Misses.
  9. A new Searcher after Retry starts with an empty list.
  10. The detail is plain text; a page URL with `&` or `<` is escaped when the error page renders it.
- **GUI smoke check** (prior art: the existing Surprise and error-page flows, with the fake analyse that returns `no_video` or a short Primary video): the `no_surprise` error page shows the site heading, the recent Miss lines and, when more than five Misses were recorded, the earlier summary. The error page's existing action is still present. No new smoke harness.
- **Manual check:** run a real Surprise search that ends in "Couldn't find…" and read the Miss list; the exact screen can be screenshotted for the `fewer-surprise-misses` triage.

## Out of Scope

- A structured "What was tried" expander or a Copy details button; the first slice uses the error page's existing description.
- Showing the list on `engine_missing`, `cancelled`, `invalid_url` or `no_candidates`.
- Changing which links are Candidate pages, the five-try budget, the ten-minute minimum, the Miss rule or the error categories.
- Remembering Misses between searches or across app launches; the list belongs to the Searcher.
- Logging the list to disk, sending it anywhere, or adding telemetry.
- The four other features from the same grilling: Show all formats superset, notification Open, thumbnail request context, and Fallback duplicate runs.
- A new permission, network call, dependency or saved file.

## Further Notes

- Decisions come from the grilling session of 2026-12-08; all recommendations were accepted.
- The feature unblocks `fewer-surprise-misses`; the real case behind that issue found about 24 of site-c's 64 Candidate pages were real videos.
- The four other features from the same grilling are separate issues: show-all superset, notification Open, thumbnail request context, and Fallback duplicate runs. They are not part of this spec.
- No new glossary term and no ADR: the change is easy to reverse and uses existing vocabulary.
- The error page already escapes `AppError.detail`, so the Miss list needs no markup handling of its own.
