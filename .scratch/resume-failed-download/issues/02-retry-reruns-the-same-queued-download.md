# 02: Retry reruns the same Queued download in its row

**What to build:** Pressing Retry on a failed Queued download runs that same Queued download again, in its own row, instead of adding a second row. It goes back to "Waiting" at the back of the queue (following the Parallel downloads setting) and its Retry button disappears until it fails again, so it can't be started twice. The download still starts from zero in this ticket; continuing from partial files is ticket 03. Spec: `.scratch/resume-failed-download/spec.md` (stories 7–13, 21).

**Blocked by:** 01 (Make room under the staged-file cap)

**Status:** ready-for-agent

- [ ] The Download queue can retry a failed item: it goes back to waiting, keeps its identity, gets a fresh cancel, joins the back of the pool matching the current Parallel downloads setting, and reports its changes as a new item would
- [ ] Retrying a waiting, running, finished or cancelled item does nothing
- [ ] A retried item uses the Primary video, Format and Save folder it was started with, never the window's current ones
- [ ] The row's Retry uses the queue's retry; no new row is added, and the row shows "Waiting", then its progress
- [ ] Offline queue tests cover retry of a failed item, the no-op cases and the Parallel downloads setting, using the existing fake runs
- [ ] The smoke check's retry-and-clear flow checks that Retry reuses the failed row and the row count is unchanged
- [ ] All offline tests and the GUI smoke check pass; every staged file is under the cap
- [ ] `VERSION = "1.7.0"`, tagged `v1.7.0`
