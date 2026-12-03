# 04: Surprise me is the only way in

**What to build:** The paste screen offers only the link field and Surprise me (the suggested button); Enter runs Surprise me. Find video, direct analysis, Clipboard watch and the window's Browser sign-in offer are gone. A Surprise pick still shows on the details page with Download and Skip. Spec: `.scratch/surprise-only-flow/spec.md`. Commit without a VERSION bump.

**Blocked by:** 01 (the smoke run needs the Searcher's `min_duration` set to 0 for the short fixture videos)

**Status:** ready-for-agent

- [ ] No Find video button; Surprise me is `suggested-action`; Enter in the link field runs Surprise me
- [ ] The window's direct analysis and sign-in actions are removed; the error page never offers a Browser sign-in
- [ ] Clipboard watch is removed: no menu toggle, no Clipboard prompt; an old setting in the settings file is ignored
- [ ] Retry, Cancel and Escape still work on a Surprise search
- [ ] The GUI smoke test reaches every state (details, DASH/paired, downloads, errors) through Surprise me on fixture pages that link to the test videos, with `min_duration=0`; the clipboard checks are deleted
- [ ] `python3 tools/gui_smoke.py <png-dir>` passes
- [ ] GLOSSARY: Clipboard watch and Clipboard prompt removed
- [ ] PRODUCT.md, DESIGN.md and README describe the Surprise-only flow (voice example "Surprise me", Enter runs Surprise me, no Clipboard banner)
- [ ] ADR 0003 "Surprise me is the only flow" records the decision, the 10-minute minimum with unknown lengths counted as too short, and the removals that follow from it
- [ ] Every staged file is under the 5,000-token pre-commit cap
