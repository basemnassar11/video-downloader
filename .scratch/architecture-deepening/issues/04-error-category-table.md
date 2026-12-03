# 04: One error category table: message, remedy, advice

**What to build:** Each entry in the error category table carries a message, a remedy kind (`retry`, `update_engine`, `setup` or none) and advice text. The error page shows a button for any remedy kind other than none, with a fixed label for each kind ("Retry", "Update engine", "Set up"), and shows the advice when there is no button. A download row shows the advice; for `update_engine` it shows "Update engine from the menu, then Retry." Delete the error page's separate button table, its method-name `getattr`, and the download row's reverse lookup. Correct `cancelled` and `engine_missing` so that no advice text is a button name. The remedies stay as today: `engine_outdated` and `engine_error` update the Engine, `engine_missing` sets up, `network` retries. Spec: `.scratch/architecture-deepening/spec.md`.

**Blocked by:** 03

**Status:** ready-for-agent

- [ ] The category table is the only place that maps a category to its remedy
- [ ] An offline test checks that every category has a message, a remedy kind from the allowed set, and advice text that is not one of the button labels
- [ ] The markup offline tests still pass; the download row's text for `engine_outdated` and `save_failed` is checked
- [ ] The GUI smoke check passes, and the error-page PNGs show the same buttons as in 1.6.3
- [ ] All offline tests pass; every staged file is under the cap
- [ ] `VERSION = "1.6.4"`, tagged `v1.6.4`
