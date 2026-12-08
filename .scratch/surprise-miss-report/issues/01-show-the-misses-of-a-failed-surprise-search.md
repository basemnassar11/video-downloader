# 01: Show the Misses of a failed Surprise search

**What to build:** When a Surprise search's first run ends without a Surprise pick — the five-try budget is spent, or every try failed the same way with a network or outdated-Engine error — the error page shows a `Tried on <site>:` heading and one line per Miss: the Candidate page's path and query, then a short reason. The reasons are fixed phrases: no video; shorter than ten minutes (m:ss); length unknown; sign-in needed; copy-protected; not available here; network failure; engine out of date; engine failed. An unexpected category reads "couldn't analyse". The list appears on `no_surprise` and on a uniform `network` or `engine_outdated`, and never for `engine_missing`, `cancelled`, `invalid_url` or `no_candidates`. The error's message, advice and existing Retry or Update engine action are unchanged. A first call records at most five Misses, so this slice needs no earlier-Misses summary.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] The Searcher records one Miss per try in the call that ended: the Candidate page URL, the failure's category or "passed over", and the Primary video's duration when one is known.
- [x] The detail names the site once (`Tried on <site>:`, host with port) and lists each Miss in tried order as `path?query · reason`; a Miss on a different host names that host on its line.
- [x] The nine fixed reason phrases render as specified; a too-short Primary video shows its length as m:ss; an unknown length says "length unknown"; an unexpected category reads "couldn't analyse".
- [x] The list appears on `no_surprise` and on a uniform `network` or `engine_outdated`; it never appears for `engine_missing`, `cancelled`, `invalid_url` or `no_candidates`.
- [x] An error with no recorded Misses adds no detail.
- [x] The error's message, advice and existing action are unchanged; the detail is plain text and the existing error page escapes it.
- [x] Offline tests through `next_pick` with a fake analyse and a seeded random cover: mixed reasons, a too-short video with its length, an unknown length, a uniform network failure, a uniform outdated-Engine failure, and no list for `engine_missing` and `cancelled`.
- [x] The GUI smoke check's `no_surprise` error page shows the heading and the Miss lines, with the existing action still present.
- [x] No VERSION bump in this commit. Staged files stay under the 5,000-token cap; if a file approaches it, split it in a pure-move commit first.

## Comments

Implemented with 02 in one pass; the Miss recording, the reason table and the list renderer are shared, so the split is in review history only. The new tests live in `test_miss_report_offline.py` because adding them to `test_discovery_offline.py` pushed that file past the 5,000-token cap (it now imports the existing `Pick`, `First` and `many` helpers). `tools/smoke_miss_report.py` drives the state and is wired into `tools/gui_smoke.py`.
