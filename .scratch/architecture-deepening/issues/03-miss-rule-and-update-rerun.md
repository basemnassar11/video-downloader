# 03: The Surprise search reports a broken Engine; an update runs the search again

**What to build:** The Surprise search stops treating every failure as a Miss. A missing Engine ends the search at once with `engine_missing`. An outdated Engine or a network failure ends it with that category only when every try in the search failed with that same category. Every other failure on a Candidate page is a Miss, as today: no video, sign-in, DRM, geo-blocked, an unknown Engine error, too short or of unknown length. Cancelled still ends the search at once, and a mix of failures still gives `no_surprise` / `no_more_candidates`. When Update engine succeeds and was started from the error page, the Window runs its retry action, which is the same search, instead of resetting. Spec: `.scratch/architecture-deepening/spec.md`.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] The Miss rule lives in the Surprise search and nowhere else
- [ ] Offline Searcher tests with a fake `analyse`: `engine_missing` on try 1 ends the search after one call; `engine_outdated` on all 5 gives `engine_outdated`; `network` on all 5 gives `network`; a mix of network and no video gives `no_surprise`; one network failure then a long video returns the pick; a Skip whose every try is `engine_outdated` gives `engine_outdated`; cancelled still propagates
- [ ] An Update engine success from the error page reruns `retry`; from the menu on any other page, behaviour is unchanged; an update failure still lets Retry retry the update
- [ ] The GUI smoke check passes, and its PNG of the Surprise error page with `engine_outdated` shows the Update engine button
- [ ] All offline tests pass; every staged file is under the cap
- [ ] `VERSION = "1.6.3"`, tagged `v1.6.3`
