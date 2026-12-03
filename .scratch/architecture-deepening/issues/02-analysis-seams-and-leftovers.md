# 02: One Fallback scan seam, one shared fetch, leftovers gone

**What to build:** The Fallback scan becomes `scan(url, cancel, engine_analyse)`. It imports the Engine module for everything else, and its four other injected arguments go away. The Engine module gains one fetch that carries a page's cookies and Referer. The Fallback scan's media-URL resolution, its HTML fetch and Format curation's container probe all use it, and the duplicated probe code is deleted. Format curation keeps only Format logic, and the private user-agent name it exported to the Fallback scan moves to the Engine module. Also delete the code left over from the removed flows: analysis re-ranking the Engine's original error over the Fallback scan's "no video", analysis checking the URL itself (the Page URL check stays for Candidate page collection), the from-the-Fallback-scan flag on a Primary video, and the generic remembered-flag helper, which folds into the Parallel downloads setting. Spec: `.scratch/architecture-deepening/spec.md`.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] The Fallback scan takes exactly the page URL, the cancel token and `engine_analyse`; Core passes its Engine analysis
- [ ] One shared fetch with page context, in the Engine module; no other module builds that request by hand
- [ ] Format curation no longer takes an error class or makes HTTP requests itself
- [ ] All four leftovers are deleted, with the tests that only checked them
- [ ] New offline Fallback scan tests use a fake `engine_analyse` and the fixtures' local HTTP server: at most 5 candidates tried, at most 3 iframes, render first when the player is empty (the render step can be faked or skipped when no Chromium is installed)
- [ ] The existing end-to-end Fallback tests still pass
- [ ] All offline tests pass; the GUI smoke check passes, because the Window's settings changed
- [ ] Every staged file is under the 5,000-token pre-commit cap
- [ ] `VERSION = "1.6.2"`, tagged `v1.6.2`
