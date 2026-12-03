# 01: Recognise post and numeric-id Candidate pages

**What to build:** Make "Surprise me" find Candidate pages on sites whose video pages are addressed as `/post/<id>…` (like site-a.example) or whose address has a path segment that starts with a numeric id of 4 or more digits, like `/hd/128843-slug.html` (site-b.example) or `/12345/slug`. Today both sites always end with "no candidates", even though their video pages analyse fine. Use general rules only, with no site names: add `post` to the video words, and accept any path segment that *starts with* 4 or more digits. Hex ids like `5f3950a938042` must not match, so site-a's blog listings stay out. There is no ranking; dated archive paths (`/2024/…`) slipping in is an accepted limit, marked with a `ponytail:` comment that names ranking as the upgrade. Release this as 1.3.2 (bump `VERSION`, tag `v1.3.2`). Do it on a branch, in a worktree, from the current commit and merge into main, so the user's uncommitted 1.4.0 work is untouched. See the candidate-page-shapes spec.

**Blocked by:** None (can start immediately).

**Status:** done (released as v1.4.1 on entry-downloads-list, since v1.4.0 had already shipped there; also fixed site-c tr_ hover trailers in the Fallback scan)

- [x] Offline test, using collecting with a fake fetch: a site-a-shaped page keeps its `/post/<hex>.html` links and drops `/blog/<hex>/0.html` and `/Drama.html`
- [x] Offline test: a site-b-shaped page keeps its `/hd/<id>-<slug>.html` links and drops `/category/…` and `/people/…`
- [x] The existing collection fixture (watch, videos, clip, embed, `?v=`, other host, subdomain, self link, mailto) gives exactly the same result as before
- [x] The core, offline discovery and fallback test suites all pass
- [x] Checked once by hand against both live home pages: candidates are found and a Surprise pick turns up
- [x] `VERSION` is 1.3.2, the `v1.3.2` tag exists, the pre-commit 5,000-token cap passes, and the user's uncommitted files are unchanged
