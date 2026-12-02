# 03: Download queue, one at a time

**What to build:** Pressing Download adds a Queued download to the Download queue, shows an "Added to downloads" toast and returns the user to the paste screen, where they can analyse the next video straight away. A header button showing the count of waiting and running downloads opens the Downloads page, which replaces the old full-screen Downloading and Done pages. Each row shows the title, the Format, its own Progress (bar, speed, time left, Merging or Converting), and a Cancel button that stops only that download. Cancelling a waiting row removes it before it starts. A finished row offers Open and Show in folder. A failed row shows the usual plain-language error. Downloads run strictly one at a time in the order they were added. Closing the window while anything is waiting or running asks "Cancel N downloads and quit?" and, if confirmed, cancels everything and leaves no Engine process running. Escape no longer cancels downloads, but still cancels an analysis. The queue lives in a new headless module (no GTK) built on `concurrent.futures.ThreadPoolExecutor`, with one cancel Event per Queued download. See the parallel-downloads spec.

**Blocked by:** 01 (Move page building out of the GUI module).

**Status:** done

- [x] A new offline test module checks, with a fake download callable, that downloads run one at a time in the order added, that cancelling a running one leaves the others to finish, and that a cancelled waiting one is never called
- [x] Each Queued download uses the Save folder in effect when Download was pressed
- [x] The analyse → details → Download flow works while another download runs
- [x] An error in one row (for example ffmpeg missing) fails only that row
- [x] The quit confirmation appears only when something is waiting or running; after confirming, no Engine process remains
- [x] The header button and row buttons can be reached with Tab and have accessible labels
- [x] The GUI smoke script checks the toast, the header count and a row reaching finished; the old Downloading and Done checks are replaced
- [x] VERSION bumped to 1.0.7 (the coordinator creates the `v1.0.7` tag after merging)
