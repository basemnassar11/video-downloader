# 01: Make room in the window module (pure move)

**What to build:** Move code, with no change in behaviour, so ticket 02 has room under the 5,000-token pre-commit cap. The window module is at about 4,700 tokens (18,803 bytes), and 02 adds to it. Move the window's Engine update code (Update engine and its error-page rerun, the Engine busy state, and the daily Engine check) out of the window module into a new small module that the window uses. Spec: `.scratch/row-update-engine/spec.md`.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] The Engine update code lives in its own module; the menu's Update engine, the error page's Update engine (with its rerun), the toast's Update and the daily check behave exactly as before
- [x] The commit only moves code and fixes imports and references, nothing else (check with `git diff --stat` and by reading the diff)
- [x] All offline tests pass, and the GUI smoke check passes
- [x] Every staged file is under the 5,000-token pre-commit cap, and the window module has at least 800 tokens of headroom
- [x] `VERSION = "1.9.2"`, tagged `v1.9.2`
