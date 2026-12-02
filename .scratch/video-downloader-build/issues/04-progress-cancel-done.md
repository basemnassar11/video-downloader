# 04: Full progress, cancel and done state

Spec: [Video Downloader spec](../../video-downloader/spec.md)

**What to build:** During a download the user sees percentage, speed, time remaining and a phase label ("Downloading", "Merging"). Cancel (button or Escape) stops the download and deletes its partial and fragment files. Analysis can be cancelled too. When it finishes, the done state offers "Open file", "Show in folder" and "New download". Only one download runs at a time, and the start button is disabled while one is running.

**Blocked by:** 01

**Status:** done

- [x] `on_progress` reports percent, speed, ETA and phase
- [x] Tripping `cancel` mid-download raises `cancelled` and leaves no partial files in the target folder (test uses a throttled local server so the download is in flight)
- [x] Cancelling analysis returns the window to URL entry
- [x] The done state's Open file / Show in folder / New download actions work
- [x] Enter starts analysis; Escape cancels
