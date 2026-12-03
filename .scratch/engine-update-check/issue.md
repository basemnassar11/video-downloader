# Offer a newer Engine before it goes out of date

Status: ready-for-agent

## Problem

Sites change and an old yt-dlp stops extracting them. The app finds out only when an analysis or Surprise search fails with `engine_outdated`, and then offers Update engine on the error page (`.scratch/architecture-deepening/issues/03-miss-rule-and-update-rerun.md`). Otherwise the Engine is updated only from the menu (`engine.py:158`, `update_engine`). A Surprise search can use up several tries on an outdated Engine before it gives up.

## Proposal

At launch, at most once a day, the app checks whether a newer Engine has been released. If one has, a toast offers it, and its Update button runs the existing Update engine. Nothing is installed without the user pressing it.

## First slice

The whole feature: one function that reads the latest release's version, a once-a-day check at launch in the window, and a toast.

## Evidence

- `engine.py:158`: Update engine runs only on request
- `engine.py:62-73`: `engine_outdated` from "Unable to extract", "nsig", "signature"
- `engine.py:128`: the Engine already comes from GitHub's latest release
- https://github.com/NickvisionApps/Parabolic: offers a yt-dlp update when a newer version is available

## Comments

### Grilling decisions (2026-12-03)

1. Check at launch, at most once a day. A failed check shows nothing. The time of the last check goes in the existing `settings.ini`.
2. Offer, never install on its own (Product principle 3): toast "A newer engine is available" with an Update button.
3. No check on the launch that has just downloaded the Engine for the first time.
4. No ADR: the check goes to the same host the app already uses for the Engine. Version 1.9.0, tag `v1.9.0`, after download-done-notification (1.8.0).

Spec: [spec.md](spec.md).
