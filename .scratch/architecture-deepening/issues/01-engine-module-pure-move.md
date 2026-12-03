# 01: Engine module (pure move)

**What to build:** Move the Engine's code out of Core into a new Engine module, with no change in behaviour. That is the error type and the table of error categories, the patterns that classify Engine errors, running the Engine with cancel watching and process killing, and installing and updating the Engine. Core re-imports what it still uses, so every other caller keeps working unchanged. Spec: `.scratch/architecture-deepening/spec.md`.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] The new Engine module holds the error type, the category table, the classification patterns, the Engine runner, cancel watching, process killing, and Engine install and update; Core imports them from it
- [ ] The commit only moves code and fixes imports, nothing else (check with `git diff --stat` and by reading the diff)
- [ ] Tests that check classification and Engine install/update import from the Engine module
- [ ] All offline tests pass, and the GUI smoke check passes because the Window imports moved names
- [ ] Every staged file is under the 5,000-token pre-commit cap
- [ ] `VERSION = "1.6.1"`, tagged `v1.6.1`
