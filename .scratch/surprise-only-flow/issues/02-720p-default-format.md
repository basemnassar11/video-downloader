# 02: 720p is the default Format

**What to build:** When a Surprise pick is shown, its Format list pre-selects 720p. With no 720p row, it pre-selects the closest height below 720; if every height is above 720, the lowest. The same rule applies when Show all formats is on. The user can still pick any row. Spec: `.scratch/surprise-only-flow/spec.md`. Commit without a VERSION bump.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] A pure function in the Format curation module returns the Format to pre-select from a list
- [ ] It considers only rows with video and a known height; Audio, mp3/m4a and "Source" rows are never chosen
- [ ] No row has a height → the first row; empty list → `None`
- [ ] The window's Format list marks that row active and makes it the choice, for both the curated and the all-formats lists
- [ ] Offline tests: 720 among 1080/720/480; 1080/480/360 → 480; 1440/1080 → 1080; audio rows ignored; no heights → first; empty → `None`
- [ ] The details-page states in the GUI smoke run show the 720p (or fallback) row selected
