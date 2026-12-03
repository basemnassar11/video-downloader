# 01: Surprise me

**What to build:** A "Surprise me" button next to Analyse. It takes the pasted Page URL, fetches that page (reusing the Fallback scan's fetch) and collects Candidate pages: same-host links (ignoring "www.") whose path looks like a video page (watch, video, videos, v, embed, clip, or a `v=` query). In random order it analyses up to 5 of them with Core's normal analyse (Engine first, then the Fallback scan), showing "Checking video N of 5…" with Cancel (Escape works too), until one has a Primary video. The pick fills the usual details page (title, thumbnail, Formats) with an extra Skip button. Download queues it like any other video; nothing is downloaded automatically. Skip draws another untried candidate from the same list, with a fresh budget of 5. The errors are clear: "No video links found on this page", "Couldn't find a video on this site after 5 tries" and "No more videos to try on this page". Discovery is a new headless module with an injectable fetch, analyse and `random.Random`. See the surprise-pick spec.

**Blocked by:** parallel-downloads 05 (Parallel downloads setting), which delivers the Download queue and the 1.1.0 release this one follows.

**Status:** done

- [x] Offline test (same module as the queue tests): collecting keeps same-host video-looking links and drops other hosts, other subdomains, non-video paths, the page itself and duplicates
- [x] Offline test: with a seeded Random and a fake analyse, the first success is returned and only candidates were analysed
- [x] Offline test: when every analyse fails, exactly 5 distinct candidates are tried, then the "no video found" error is raised
- [x] Offline test: a page with no matching links raises "no Candidate pages" without analysing anything
- [x] Offline test: Skip never re-analyses a tried URL, and "no more candidates" is raised when the list runs out
- [x] A failed analyse on one candidate counts as a try and the search continues; Cancel stops it promptly
- [x] The GUI smoke script serves a fixture page that links to the fixture videos, presses Surprise me and sees the details page with Skip visible
- [x] VERSION bumped to 1.2.0 (the coordinator creates the `v1.2.0` tag after merging)
