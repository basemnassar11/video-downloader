# Notify when a download finishes in the background

Status: ready-for-agent

## Problem

The app is used alongside a browser (PRODUCT.md, Operating Context): the user starts a download and switches away. Nothing tells them when a Queued download finishes or fails; they have to come back and look. There is no `Gio.Notification` anywhere in the repo, and `item_changed` (`app.py:321`) only refreshes the row.

## Proposal

When a Queued download finishes or fails while the window isn't focused, the app sends one desktop notification for it. Clicking it brings the window up on the Downloads page.

## First slice

The whole feature: one `send_notification` call from `item_changed` and one app action to show the Downloads page.

## Evidence

- `app.py:321`: `item_changed`, where a row's status change lands
- `packaging/build-deb.sh:21`: the .deb installs a `.desktop` file under the app ID, which GNOME needs to show the app's notifications
- https://github.com/NickvisionApps/Parabolic: GNOME completion notifications

## Comments

### Grilling decisions (2026-12-03)

1. Only for finished and failed, never cancelled; only when the window isn't focused.
2. One notification per Queued download, no buttons. Clicking it presents the window on the Downloads page. An Open button may come later.
3. No setting in the app; GNOME Settings → Notifications already has a switch for each app.
4. Copy: "Downloaded" / *video title*; "Download failed" / *video title · error message* (the same message the row shows).
5. No ADR. Version 1.8.0, tag `v1.8.0`, after resume-failed-download (1.7.0).

Spec: [spec.md](spec.md).
