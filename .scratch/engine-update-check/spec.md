# Spec: Offer a newer Engine before it goes out of date

Status: ready-for-agent
Issue: [Offer a newer Engine before it goes out of date](issue.md)

## Problem Statement

Sites change, and an old Engine stops extracting their videos. Today the user learns their Engine is out of date only when Find video fails, or when a Surprise search uses up its tries on an outdated Engine and gives up. Updating is then a detour through the error page or the menu, after the failure has already cost them time.

## Solution

Once a day, when the app opens, it quietly checks whether a newer Engine has been released. If one has, a toast says "A newer engine is available" and offers Update, which runs the same Update engine as the menu. Nothing is installed unless the user presses it, and a check that fails shows nothing.

## User Stories

1. As a user, I want to be told when a newer Engine is out, so that I can update before a video fails.
2. As a user, I want the update to run only when I press Update, so that nothing changes without my say.
3. As a user, I want Update in the toast to do exactly what Update engine in the menu does, including its "up to date" toast, so that there is one way updating behaves.
4. As a user who ignores the toast, I want it to go away by itself, so that it never blocks me.
5. As a user who opens the app many times a day, I want at most one check a day, so that the app doesn't contact GitHub on every launch.
6. As a user who ignored the toast today, I want to be told again tomorrow if I still haven't updated, so that I'm not told only once.
7. As a user offline, I want a failed check to show nothing, so that a check never looks like an error.
8. As a user offline, I want a failed check not to count as today's check, so that the app checks again next launch.
9. As a first-time user, I want no check right after the Engine was downloaded, since it is already the newest.
10. As a user whose Engine is up to date, I want no toast.
11. As a user whose Engine is newer than the latest release (for example after a manual update to a nightly), I want no toast, so that I'm never offered a downgrade.
12. As a user who pastes a link right after launch, I want the check not to slow down or block Find video or Surprise me, so that it stays out of my way.
13. As a user who starts an Update engine from the menu before the check returns, I want no toast offering what is already under way.
14. As a user whose Engine file is missing or broken, I want the check to stay silent, so that setup and the error page handle it as today.
15. As a user, I want the remembered check time kept in the app's existing settings file, so that settings stay in one place.
16. As a user whose settings file can't be read or written, I want the app to work normally, so that a settings problem never stops a download.
17. As a user who prefers the keyboard, I want the toast's Update button reachable like any other toast button, so that the offer is usable without a mouse.

## Implementation Decisions

- **Engine module (stdlib only):** one function, "is there a newer Engine?", that returns the newer version string or nothing. It reads the latest release's version from where GitHub's latest-release link redirects (a tag such as `2026.11.20`), reads the local Engine's version, and compares them. Any failure (no network, no Engine, an unexpected answer) returns nothing; it never raises to the window.
- **Newer means:** the release version compares greater than the local one, comparing the dotted numbers as numbers (versions are `YYYY.MM.DD`, optionally with a further `.N`).
- **Window:** after setup succeeds on a launch that did not just download the Engine, if the remembered check time is missing or more than a day old, run the check in the background. Remember the time only when the check got an answer from the server, using the window's existing settings store. If it reports a newer version and no Engine update is under way, show the toast "A newer engine is available" with an Update button that starts the existing Update engine.
- **No new error category, no error page:** the check is silent on every failure.
- **No ADR:** the check goes to the same host the app already uses for the Engine, and is easy to reverse.
- **Versioning:** minor bump to 1.9.0 with a matching tag, after Notify (1.8.0).

## Testing Decisions

- **What makes a good test:** it calls the public "is there a newer Engine?" function, or drives the real window, and checks the answer or the toast, never the URL parsing or settings keys themselves.
- **Engine, offline:** against the local fixture server standing in for GitHub's redirect and a fake local Engine that prints a version: older local version gives the newer one; same, newer or `.N` cases give nothing; a server error, a missing Engine or an unreachable host give nothing. Prior art: the offline tests that point Core at the local fixture server and a temporary Engine data directory.
- **GUI smoke check:** with the check faked to report a newer version, the toast appears; with a check time of today in the isolated settings file, no check runs; on a first-run launch, no check runs. Prior art: the smoke check's isolated settings and its fake searcher.

## Out of Scope

- Updating automatically, or offering a specific version.
- Checking more than once a day, or again while the app stays open.
- An in-app setting to turn the check off.
- Checking ffmpeg or the app itself for updates.
- Showing release notes.

## Further Notes

- Decisions come from the grilling session recorded in the issue's Comments (2026-12-03).
- The redirect has not been checked against the live site yet; the implementer confirms the latest-release link still redirects to a tag URL before relying on it.
