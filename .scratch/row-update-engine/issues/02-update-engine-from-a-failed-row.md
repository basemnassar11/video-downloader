# 02: Update engine from a failed download's row

**What to build:** A failed Queued download whose error calls for a newer Engine (`engine_outdated`, `engine_error`) shows an Update engine button beside Retry. Pressing it runs the same Update engine as the menu, with its usual toasts. When the update ends, either updated or already up to date, that one Queued download is retried and continues from where it stopped, but only if it is still failed and still listed. If the update fails, a toast gives the error's message, the window stays where it is, and the row stays failed with both buttons. While any Engine update runs, every row's Update engine is off and Retry stays pressable. The row's text and the failure notification use the error table's own advice, the same as the error page. An update started from a row never touches the error page's rerun. Spec: `.scratch/row-update-engine/spec.md`.

**Blocked by:** 01 (Make room in the window module)

**Status:** ready-for-agent

- [ ] Failed rows with the `update_engine` remedy show Update engine; failed rows of other categories, and waiting, running, finished or cancelled rows, don't
- [ ] The button's accessible label names the video, like Retry and Cancel
- [ ] A successful or "already up to date" update retries only the pressed row; other failed rows stay failed
- [ ] A row retried by hand, or removed by Clear finished, during the update is not retried when the update ends
- [ ] A failed update shows a toast, keeps the current page (the Downloads page stays visible), and leaves the row failed with both buttons
- [ ] While any Engine update runs (from the menu, the error page, the toast or a row), every row's Update engine is insensitive; Retry is not
- [ ] The error page's Update engine and its rerun behave as before, including when a row's update ends while the error page is showing
- [ ] Row text for `update_engine` categories is the error table's own advice; the offline error-table test is updated to match
- [ ] New GUI smoke flow beside the Download queue flows, with `core.update_engine` faked (no run touches GitHub), covering each criterion above
- [ ] All offline tests and the GUI smoke check pass; every staged file is under the cap
- [ ] `VERSION = "1.10.0"`, tagged `v1.10.0`
