# Spec: Notify when a download finishes in the background

Status: ready-for-agent
Issue: [Notify when a download finishes in the background](issue.md)

## Problem Statement

The user copies a link in their browser, starts a download in the app and goes back to the browser. Nothing tells them when the Queued download is done, or when it failed and needs a Retry. They have to keep switching back to check, and a failure can sit unnoticed until they do.

## Solution

When a Queued download finishes or fails and the window isn't the focused window, the app sends one desktop notification for it: "Downloaded" with the video's title, or "Download failed" with the title and the reason. Clicking the notification brings the window up on the Downloads page. While the user is looking at the app, no notification is sent.

## User Stories

1. As a user browsing while a video downloads, I want a notification when it is done, so that I know without checking.
2. As that user, I want the notification to name the video, so that I know which download finished.
3. As a user whose download failed in the background, I want a notification saying it failed and why, so that I can go back and press Retry.
4. As that user, I want the reason to match what the download's row shows, so that the app tells one story.
5. As a user looking at the app when a download finishes, I want no notification, so that I'm not told what I can already see.
6. As a user who has the window open but behind my browser, I want the notification, so that "open" doesn't mean "watched".
7. As a user who minimised the window, I want the notification, so that minimising doesn't hide the news.
8. As a user who cancelled a download, I want no notification for it, so that I'm not told what I just did.
9. As a user who quits with downloads running, I want no notifications for the downloads the quit cancels, so that quitting is quiet.
10. As a user with Parallel downloads on, I want one notification per download, so that each finished video is accounted for.
11. As a user whose retried download finishes, I want its notification to replace the earlier "failed" one, so that stale failures don't linger.
12. As a user, I want clicking a notification to bring the window to the front, so that I can act on it right away.
13. As a user, I want clicking a notification to show the Downloads page, so that I land on the list of rows it is about.
14. As a user in the middle of a Surprise search when I click a notification, I want the search to keep running, so that a notification never cancels my work.
15. As a user who doesn't want notifications, I want GNOME's per-app switch to turn them off, so that the app needs no setting of its own.
16. As a user, I want notifications in the app's short, plain voice, so that they read like the rest of the app.
17. As a user who uses only the keyboard, I want nothing in the window to change, so that notifications add no new steps.

## Implementation Decisions

- **GUI only.** Core and the Download queue are unchanged.
- **Trigger:** when a row's Queued download changes to `finished` or `failed` and the window is not active (its focus state, not its visibility). `cancelled` never notifies.
- **Notification:** a GLib/Gio desktop notification sent through the application, with one id per Queued download so a later notification for the same download (after a Retry) replaces the earlier one.
- **Copy:** finished: title "Downloaded", body the video title. Failed: title "Download failed", body the video title, " · ", and the error message the row shows.
- **Click:** the notification's default action is a new application action that presents the window and switches it to the Downloads page, the same page the header's downloads button shows. It does not cancel or reset anything under way.
- **No buttons** on the notification and no setting in the app.
- **Desktop file:** the installed .deb already ships a desktop entry under the app ID, which GNOME needs to show the app's notifications. No packaging change.
- **No ADR:** easy to reverse.
- **Versioning:** minor bump to 1.8.0 with a matching tag, after Resume (1.7.0).

## Testing Decisions

- **What makes a good test:** it drives the real window and checks what was sent (title, body, how many) and what was shown after a click, not how the window decides.
- **GUI smoke check (the one seam):** the smoke check's own application records every notification it is asked to send. With the window inactive, a finished and a failed download each send one notification with the right title and body; with the window active, none is sent; a cancelled download sends none; activating the notification's action shows the Downloads page. Prior art: the smoke check's existing download, retry-and-clear and cancel flows, which already run fake downloads through the real window.
- **Manual:** with the installed .deb, start a download, switch to another window, check the notification appears and that clicking it opens the Downloads page.

## Out of Scope

- An Open or Show in folder button on the notification.
- An in-app setting to turn notifications off.
- Notifications for analysis, Surprise picks or Engine updates.
- Keeping the app running after its window closes.
- Sounds, badges or a count on the app icon.

## Further Notes

- Decisions come from the grilling session recorded in the issue's Comments (2026-12-03).
- Run from the repo without the installed desktop entry, GNOME may not show the notifications; the installed .deb does.
