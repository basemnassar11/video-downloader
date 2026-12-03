# 01: 10-minute minimum for Surprise picks

**What to build:** Surprise me never offers a Primary video shorter than 10 minutes, or one whose length is unknown. Such a Candidate page is passed over: it uses up one of the tries, and the search draws the next random Candidate page. When nothing qualifies, the user sees the existing "couldn't find" / "no more videos" errors, reworded with "of 10 minutes or more". Spec: `.scratch/surprise-only-flow/spec.md`. Commit without a VERSION bump (ticket 06 bumps the version).

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Core has `SURPRISE_MIN_DURATION = 600` next to `SURPRISE_ATTEMPTS` (which stays 5)
- [ ] The Searcher takes `min_duration` (default: the Core constant); a candidate with a duration that is `None` or below it is passed over like a failed candidate and is never drawn again
- [ ] `no_surprise` reads "Couldn't find a video of 10 minutes or more on this site after 5 tries." / "Try again, or paste a different page."
- [ ] `no_more_candidates` reads "No more videos of 10 minutes or more to try on this page." / "Paste a different page."
- [ ] `no_surprise` fires when the budget is spent or the first search runs out; `no_more_candidates` fires when a Skip runs out; `cancelled` still propagates
- [ ] The "Checking video N of 5…" callback counts passed-over candidates
- [ ] GLOSSARY Surprise pick: "A Primary video at least ten minutes long, found by checking random Candidate pages, offered to the user to download or skip. It is never downloaded automatically."
- [ ] Offline Searcher tests with a fake `analyse`: short then long returns the long one; an unknown duration is passed over; all short → `no_surprise`; Skip runs out → `no_more_candidates`; passed-over candidates are counted and never redrawn
