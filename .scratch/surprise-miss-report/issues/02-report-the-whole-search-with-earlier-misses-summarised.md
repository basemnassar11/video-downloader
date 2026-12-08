# 02: Report the whole Surprise search, with earlier Misses summarised

**What to build:** Misses persist across `next_pick` calls on one Searcher. When a search ends without a Surprise pick, the error page shows the five most recent Misses, then one `Earlier: <n> Misses · <reason counts>` line when more than five were recorded. The counts reuse each reason's label with any duration dropped, so "shorter than ten minutes (4:32)" counts as "shorter than ten minutes". The list also appears on `no_more_candidates` when Skip runs out of Candidate pages, and on a Skip whose every try failed with the same network or outdated-Engine cause. A Surprise pick after earlier Misses shows no list; a later failing Skip includes those earlier Misses. Retry builds a new Searcher, so the list resets. The current call's outcomes still decide the uniform error category and the `no_surprise` versus `no_more_candidates` choice; the Miss rule is unchanged.

**Blocked by:** 01 (Show the Misses of a failed Surprise search)

**Status:** done

- [x] Misses persist across `next_pick` calls on one Searcher, in tried order, including the tries of earlier Skips.
- [x] At most five Misses print; when more than five exist, one `Earlier: <n> Misses · <reason counts>` line prints after them, counting every earlier Miss by reason with duration suffixes dropped.
- [x] With five or fewer Misses, no earlier line appears.
- [x] `no_more_candidates` shows the Misses from every call and keeps its message.
- [x] A Skip whose every try is `network` or `engine_outdated` shows all its Misses.
- [x] A Surprise pick found after earlier Misses exposes no list; a later failing Skip includes those earlier Misses.
- [x] A new Searcher after Retry starts with an empty list.
- [x] Which error is raised and the Miss rule are unchanged; the current call's outcomes still decide the uniform category and the `no_surprise` versus `no_more_candidates` choice.
- [x] Offline tests cover: more than five Misses gives five plus the summary counts; exactly five gives no summary; a cross-Skip `no_more_candidates`; a pick followed by a failing Skip; a fresh Searcher after Retry.
- [x] The GUI smoke check drives Surprise then Skip so both calls miss; the error page shows five recent lines and the earlier summary.
- [x] Minor bump to 1.11.0 with a matching tag at implementation, per the repo's versioning rule. Staged files stay under the 5,000-token cap; if a file approaches it, split it in a pure-move commit first.

## Comments

The summary counts reasons in first-seen order and singularises a lone earlier Miss (`Earlier: 1 Miss · 1 no video`). `RECENT_MISSES` in `discovery.py` names the five-line window. Smoke evidence: `tools/gui_smoke.py /tmp/out --only miss_report` reached `details` after two Misses and then `error` with five lines and `Earlier: 2 Misses · 2 no video`.
