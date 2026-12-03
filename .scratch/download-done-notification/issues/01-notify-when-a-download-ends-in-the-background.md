# 01: Notify when a download finishes or fails in the background

**What to build:** When a Queued download finishes or fails while the window isn't the focused window, the app sends one desktop notification for it: "Downloaded" with the video title, or "Download failed" with the title, " · " and the error message the row shows. A cancelled download, including one cancelled by quitting, never notifies. Each Queued download has its own notification id, so after a Retry its new notification replaces the old one. Clicking a notification brings the window to the front on the Downloads page without cancelling anything under way. No buttons, no setting. Spec: `.scratch/download-done-notification/spec.md`.

**Blocked by:** `.scratch/resume-failed-download/issues/02` (Retry reruns the same Queued download in its row), for one Queued download per row across a Retry; it also needs that effort's ticket 01 for room under the cap.

**Status:** resolved

- [x] Finished and failed downloads notify only while the window is not active; cancelled ones never do
- [x] Title and body match the spec's copy; the failure body uses the same error message as the row
- [x] One notification id per Queued download; a retried download's notification replaces its earlier one
- [x] The notification's default action presents the window on the Downloads page and leaves analysis, Surprise searches and downloads running
- [x] The smoke check's application records every notification it is asked to send, and checks: inactive window → one notification each for a finished and a failed download with the right text; active window → none; cancelled → none; activating the action shows the Downloads page
- [ ] Manual check with the installed .deb: start a download, switch away, see the notification, click it, land on the Downloads page (left for a human; not run by the implementing agent)
- [x] All offline tests and the GUI smoke check pass; every staged file is under the cap
- [x] `VERSION = "1.8.0"`; the `v1.8.0` tag is left to the integrator
