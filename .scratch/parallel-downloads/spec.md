# Spec: Download queue and Parallel downloads

Status: ready-for-agent
Blocked by: `.scratch/remember-save-folder` (it creates the settings file this feature adds to)

## Problem Statement

The app handles one video at a time. After pressing Download, the user is stuck on a full-screen "Downloading" page until the file finishes or they cancel it. They can't analyse the next Page URL meanwhile. A user saving several videos has to wait for each one in turn, even when the server is slow and their connection is mostly idle. Nothing stops two downloads from producing the same file name. Today the Engine would skip the second file as "already downloaded" and report the first file as the result.

## Solution

Pressing Download adds a Queued download to a **Download queue** and returns the user to the paste screen, so they can analyse the next video straight away. A header button with a count opens the Downloads page. On that page every Queued download has its own progress bar, status and Cancel button. A new **Parallel downloads** setting in the header menu decides how many run at once: one at a time in order when it is off (the default), up to three when it is on. Cancelling one download never affects the others. A download never overwrites a file in the Save folder. If the name is taken, it is saved as "Title (2)", "Title (3)" and so on.

## User Stories

1. As a user, I want pressing Download to add the video to a list and take me back to the paste screen, so that I can analyse the next video while this one downloads.
2. As a user, I want a short "Added to downloads" toast, so that I know the download was accepted.
3. As a user, I want a header button that shows how many downloads are waiting or running, so that I can see at a glance that work is in progress.
4. As a user, I want that button to open a Downloads page, so that I can follow every download in one place.
5. As a user, I want each row to show the video title, the chosen Format, a progress bar, speed and time left, so that each download reports its own Progress.
6. As a user, I want a row to show "Merging" or "Converting" while ffmpeg works, as the old Downloading page did, so that a stalled-looking bar is explained.
7. As a user, I want waiting rows labelled "Waiting", so that I can tell them apart from running ones.
8. As a user with Parallel downloads off, I want downloads to run one at a time in the order I added them, so that the app behaves as it does today.
9. As a user with Parallel downloads on, I want up to three downloads to run at once, so that slow servers don't hold up the rest.
10. As a user with Parallel downloads on, I want a fourth download to wait until one of the three finishes, so that my connection and disk aren't overloaded.
11. As a user, I want to turn Parallel downloads on or off from the header menu, so that I don't need a separate preferences window.
12. As a user, I want Parallel downloads to be off the first time I use the app, so that nothing changes until I opt in.
13. As a user, I want the app to remember my Parallel downloads choice between launches, alongside the Save folder, so that I set it once.
14. As a user who changes the setting while downloads are running, I want running downloads to carry on untouched and only waiting ones to follow the new setting, so that nothing is interrupted.
15. As a user, I want to cancel one running download without stopping any other, so that I can drop a single video I no longer want.
16. As a user, I want cancelling a waiting download to remove it before it starts, so that it never uses bandwidth.
17. As a user, I want a cancelled download to leave no partial files in my Save folder, as cancelling does today.
18. As a user, I want a finished row to offer "Open" and "Show in folder", so that I can reach the file as I could from the old Done page.
19. As a user, I want a failed row to show the same plain-language error the app shows today, plus a "Retry" button, so that one failure doesn't make me start over.
20. As a user, I want Retry to queue the same video and Format again, so that I don't have to re-analyse.
21. As a user, I want a "Clear finished" button, so that I can tidy the list during a long session.
22. As a user, I want the list to start empty each launch, so that the app doesn't turn into a history I didn't ask for.
23. As a user who downloads the same video twice, I want the second file saved as "Title (2)", so that my first file is never overwritten.
24. As a user who downloads two different videos with the same title, I want both kept under distinct names, so that I don't lose one.
25. As a user who downloads one video in two Formats with the same extension, I want both files kept, so that I can compare them.
26. As a user who already has "Title.mp4" in the Save folder from an earlier session, I want a new download of that title saved as "Title (2).mp4", so that old files are safe too.
27. As a user, I want the finished row's file name to be the name actually written, so that "Open" opens the right file.
28. As a user, I want each Queued download to use the Save folder chosen when I pressed Download, so that changing the folder afterwards doesn't move files already queued.
29. As a user who closes the window while downloads are waiting or running, I want a "Cancel N downloads and quit?" confirmation, so that I don't lose work by accident.
30. As a user who confirms quitting, I want every download stopped and its partial files removed, so that no Engine process keeps running after the app is gone.
31. As a user who closes the window with nothing running, I want it to close without a question.
32. As a user, I want Escape to stop cancelling downloads, so that one key press can't silently stop a download among several.
33. As a user, I want Escape to keep cancelling an analysis in progress, as it does today.
34. As a keyboard user, I want every row button and the header button reachable with Tab and labelled for screen readers, so that the queue is usable without a mouse.
35. As a user, I want analysing a new Page URL to work while downloads run, so that the queue and analysis don't block each other.
36. As a user, I want a missing-ffmpeg or save-failed error to fail only that row, so that other downloads carry on.

## Implementation Decisions

- **Glossary:** use Download queue, Queued download, Parallel downloads, Progress, Save folder and Format as defined in the glossary. Don't use job, task or worker in user-facing text, comments or docs.
- **Before any feature change:** a commit that only moves the setup, details and error page building out of the GUI module into a new GUI pages module, so that every staged file stays under the pre-commit size cap. Later GUI additions (the Downloads page, row widget) go in their own small modules if the GUI module gets close to the cap.
- **New headless module for the Download queue** (no GTK import, like Core). Its interface:
  - built with a fixed limit of 3 for parallel mode;
  - `submit(run)` takes a callable that receives its own cancel `threading.Event`, and returns a Queued download handle with `cancel()` and a status of waiting, running, finished, failed or cancelled;
  - a way to set parallel on or off, which applies to items that have not started yet;
  - a `cancel_all()` used when the app quits.
- **How the limit works:** it uses the standard library's `concurrent.futures.ThreadPoolExecutor`. The queue keeps two executors, one with a single worker and one with three. Each new item goes to whichever executor matches the setting at the time it is submitted. When the setting changes, every waiting item is cancelled from its old executor and submitted to the new one, keeping their order. Running items are never moved. In parallel mode at most three run at once, and with the setting off only one does. Mixing the two during a switch is acceptable: briefly, up to three running plus one more can overlap.
- **Cancel isolation:** every Queued download has its own `threading.Event`, passed to Core's `download` exactly as the GUI does today. Cancelling a waiting item cancels its future so it never starts. Cancelling a running item sets only its own Event.
- **The GUI** keeps one queue per window. Each row is fed through `GLib.idle_add` from that download's own Progress callback. The old Downloading and Done pages and the single `cancel` slot for downloads are removed. Analysis keeps its own separate cancel handling.
- **No overwrite (Core change):** `download` already writes into a private temp folder inside the Save folder. It changes so the Engine leaves the finished file in that temp folder. Core then moves it into the Save folder itself:
  - under a module-wide lock, it picks the first free name among "Title.ext", "Title (2).ext", "Title (3).ext" and so on;
  - it claims that name with an exclusive create, so neither another download in this process nor an existing file is ever overwritten;
  - it returns the path actually written. Core's `download` signature does not change.
- **Settings:** `parallel_downloads` is a boolean key in the same settings file and group as the remembered Save folder, default false. Read and write errors are swallowed in the same way.
- **UI:** a checkable "Parallel downloads" item in the header menu (a stateful `Gio` action), a header button labelled with the count of waiting and running items (hidden when the count is zero), a Downloads page with a "Clear finished" button, and an "Added to downloads" toast.
- **Quit:** the window's close request asks for confirmation when any item is waiting or running, then calls `cancel_all()` and waits for the Engine processes to end before closing.
- **Versioning:** bump VERSION to 1.1.0 and tag `v1.1.0`.

## Testing Decisions

- **A good test** checks only behaviour that can be seen from outside: how many items run at once, which ones started or finished, which files exist. It never checks executor internals or private attributes.
- **New offline test module** (shared with the Surprise pick spec), using a fake download callable that records when it starts and blocks on a release Event:
  1. With parallel on and five items submitted, exactly three are running at the peak, and all five finish once released.
  2. With parallel off, only one is ever running and items start in the order they were submitted.
  3. Cancelling one running item ends it as cancelled, and the others still finish.
  4. Cancelling a waiting item means its callable is never called.
  5. Switching from off to on while items are waiting lets the waiting ones start up to the new limit.
- **Core seam (the existing real-Engine test suite against the local fixtures server):** downloading the same fixture twice into one Save folder leaves two files ("X.ext" and "X (2).ext"), each a valid media file, and the first one unchanged. Prior art: the existing download tests in the Core test module.
- **GUI seam (the existing smoke script):** add a download and check the toast, the header count and a row reaching finished. Turn Parallel downloads on, build a new Window, and check it starts with the setting on.
- **Manual checklist:** queue three long downloads with the setting on, cancel the middle one, and check the other two finish. Close the window mid-download and check the confirmation appears and no Engine process is left running.

## Out of Scope

- Download history kept between launches, and one-click re-download from it.
- A configurable limit (it is fixed at 3), bandwidth caps and pause/resume.
- Reordering the queue by drag.
- A preferences dialog.
- Downloading several Formats of one video in one action.

## Further Notes

- Decisions come from the grilling session of 2026-12-03 (Q2–Q6, Q11–Q17).
- Order of work: the app split, then the remembered Save folder (1.0.5), then this spec (1.1.0).
