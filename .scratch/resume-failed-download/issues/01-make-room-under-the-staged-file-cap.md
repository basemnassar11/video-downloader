# 01: Make room under the staged-file cap (pure move)

**What to build:** Move code, with no change in behaviour, so the next three features have room under the 5,000-token pre-commit cap. The window module is at about 4,440 tokens and the GUI smoke check at about 4,450, and Resume, Notify and Engine check all add to both. Move the settings helpers (where the settings file lives, loading it, the remembered Save folder and Parallel downloads, and storing one setting) out of the window module into a new settings module that the window imports. Move the Download queue flows of the smoke check (queue, retry-and-clear, cancel-waiting, result-while-on-Downloads, hanging download, quit, Parallel downloads setting) into a sibling file that the smoke check uses. Spec: `.scratch/resume-failed-download/spec.md`; also unblocks `.scratch/download-done-notification/` and `.scratch/engine-update-check/`.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] The settings helpers live in their own module; the window imports them and behaves exactly as before
- [x] The smoke check's Download queue flows live in a sibling file and still run, in the same order, from the smoke check
- [x] The commit only moves code and fixes imports, nothing else (check with `git diff --stat` and by reading the diff)
- [x] All offline tests pass, and the GUI smoke check passes
- [x] Every staged file is under the 5,000-token pre-commit cap, and the window module and the smoke check each have at least 800 tokens of headroom
- [x] `VERSION = "1.6.10"` (the orchestrator tags after merging)
