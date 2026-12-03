# Spec: Retry a failed download from where it stopped

Status: ready-for-agent
Issue: [Retry a failed download from where it stopped](issue.md)

## Problem Statement

When a Queued download fails partway (the network drops, the disk fills, the Engine errors mid-stream), the app throws away everything it had already downloaded. Pressing Retry starts the download again from zero, and adds a second row for the same video. Surprise picks are always ten minutes or more, so a failure late in a download means fetching most of a large file again, and pressing Retry twice starts two copies of the same download.

## Solution

A failed Queued download keeps its partial files for the rest of the session. Retry runs the same Queued download again, in the same row, and the Engine continues from the bytes it already has; the progress bar picks up where the failed attempt stopped. Cancel still throws a download away, and Clear finished and quitting tidy up the partial files of failed downloads. Nothing else on screen changes.

## User Stories

1. As a user whose download failed at 80% when my network dropped, I want Retry to continue from 80%, so that I don't download the whole video again.
2. As a user whose disk filled up mid-download, I want Retry to continue once I've freed space, so that the failure costs me only the missing part.
3. As a user whose download failed on an Engine error, I want Retry to reuse what was already downloaded, so that a one-off glitch doesn't cost the whole file.
4. As a user downloading a merged video+audio Format, I want both streams to continue from where they stopped, so that resuming works for every kind of Format.
5. As a user whose download failed after both streams finished but while merging, I want Retry to only redo the merge, so that it finishes in seconds.
6. As a user downloading an Audio-only format converted to MP3, I want Retry to continue the download too, so that resuming doesn't depend on the Format kind.
7. As a user, I want Retry to keep the failed download in its own row, so that the list doesn't grow a second row for the same video.
8. As a user, I want the row's Retry button to disappear once I press it, so that I can't start the same download twice by accident.
9. As a user, I want the retried row to show "Waiting" and then its progress, so that I can see it is running again.
10. As a user, I want the progress bar of a retried download to start near where it stopped, so that I can see the earlier progress wasn't lost.
11. As a user with Parallel downloads off and other downloads waiting, I want a retried download to wait its turn behind them, so that Retry never jumps the queue.
12. As a user with Parallel downloads on, I want a retried download to start as soon as a slot is free, so that it behaves like any other Queued download.
13. As a user whose retry fails again, I want Retry to stay available and keep continuing from the furthest point reached, so that each attempt makes progress.
14. As a user whose retry finishes, I want the file to land in the Save folder under the usual name, never overwriting an existing file, so that resuming changes nothing about saving.
15. As a user who cancels a running download, I want its partial files removed, so that Cancel still means "throw it away".
16. As a user who cancels a retried download, I want its partial files removed too, so that Cancel behaves the same on every attempt.
17. As a user who presses Clear finished, I want the partial files of the failed downloads it clears removed, so that no hidden folders pile up in my Save folder.
18. As a user who quits with failed downloads in the list, I want their partial files removed, so that quitting leaves my Save folder clean.
19. As a user who quits while downloads are still running, I want the quit to cancel them and remove their partial files as today, so that quitting behaves as before.
20. As a user who changed the Save folder after a download failed, I want Retry to continue into the folder that download was started with, so that the partial files are found.
21. As a user, I want the error a failed download shows to stay the same, so that I still know why it failed before I press Retry.
22. As a user whose site no longer serves the same file (an expired link, a changed video), I want Retry to still finish or fail with a clear error, so that a resume never leaves a broken file in my Save folder.
23. As a user who never has a download fail, I want nothing to change, so that resuming costs me nothing.

## Implementation Decisions

- **Core download** gains an optional temporary folder to reuse. Without one it creates one inside the Save folder, as today. On success or cancel it removes the folder; on any other failure (an AppError other than `cancelled`, or an unexpected error) it leaves the folder and its partial files in place, and makes the folder known to the caller so it can be passed back on Retry. The exact way it is handed back (an attribute on the raised error, or a callback) is left to the implementer.
- **The Engine resumes by itself:** yt-dlp continues partial files by default when it runs with the same output folder and output name. The app adds no flag and changes no output name.
- **The Download queue** gains "retry a failed item": only an item whose status is `failed` can be retried; it goes back to `waiting`, keeps its identity, gets a fresh cancel event and joins the back of the pool that matches the current Parallel downloads setting. Retrying any other item does nothing. Its `started` flag and change reports behave as for a new item.
- **The window** remembers each failed Queued download's temporary folder alongside its row and passes it back to Core when that item is retried. The row's Retry calls the queue's retry instead of adding a new Queued download. Clear finished removes the temporary folders of the items it clears; quitting removes those of all failed items after every download has been cancelled.
- **The Queued download keeps its own Save folder and Format**: Retry uses the ones it was started with, never the window's current ones.
- **No sweep at launch:** a crash can leave a hidden temporary folder behind, as it can today.
- **Glossary:** Queued download now says "A failed one can be retried; it continues where it stopped."
- **No ADR:** easy to reverse.
- **Versioning:** 1.6.10 for the pure-move prefactor, 1.7.0 when Retry reuses the row, 1.7.1 when it continues from partial files, each with a matching tag (see `issues/`).

## Testing Decisions

- **What makes a good test:** it drives a public seam (Core's download, the Download queue, or the real window) and checks what the user would see: whether a file arrives, whether partial files exist, which status an item has, how many rows there are. It never checks private names or how the folder is handed back.
- **Core download, offline, real Engine against the local fixture server:** a download that fails leaves its temporary folder and partial files; a download given a folder that already holds a partial file finishes and the saved file is complete (proving it continued from the partial file, for example by checking the fixture server saw a ranged request or by placing a partial file whose content must be kept); a cancelled download leaves no temporary folder. Prior art: the saved-file-name tests, which run the real Engine on local fixtures.
- **Download queue, offline:** retrying a failed item puts it back to waiting at the back, runs it again and keeps it the same item; retrying a waiting, running, finished or cancelled item does nothing; a retried item follows the Parallel downloads setting. Prior art: the existing queue tests with their fake runs.
- **GUI smoke check (regression):** the existing retry-and-clear flow checks that Retry reuses the failed row and adds no new row.

## Out of Scope

- Pause and resume of a running download, and keeping partial files after Cancel.
- Keeping partial files between sessions, or cleaning up leftover temporary folders at launch.
- Moving a retried download to the front of the queue, or any queue reordering.
- Re-analysing the Page URL on Retry.
- New error categories or messages.

## Further Notes

- Decisions come from the grilling session recorded in the issue's Comments (2026-12-03).
- A server that ignores ranged requests makes the Engine start the file over; that is still correct, just not faster.
