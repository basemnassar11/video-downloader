# 03: Convert a file to MP3, end to end

**What to build:** A user can turn a video or audio file on this device into an MP3 in the Save folder: a **Local conversion**.

1. **The button:** the paste screen gets a quiet, always-sensitive "Convert a file…" button under Surprise me. It opens a file chooser filtered to video and audio files.
   - Cancelling the chooser does nothing.
   - A file with no local path gets the toast "Choose a file on this computer".
2. **Reading the file:** "Reading the file…" (with Cancel) shows while the file is probed.
   - A file with no sound goes to the error page: "That file has no sound to convert."
   - A damaged or unreadable file: "Couldn't read that file.", with ffmpeg's reason as detail.
   - A missing ffmpeg or ffprobe: the existing `ffmpeg_missing` error.
3. **The convert page:**
   - It shows the file name, its duration and a "Convert to" group. MP3 is selected; M4A is shown but greyed out until ticket 04.
   - The shared Save to row with Change… changes the one Save folder, and both pages' rows follow.
   - Start over and Escape go back to the paste screen.
4. **Convert:**
   - The same writable-folder check and toast as Download.
   - It then adds a Queued download, toasts "Added to downloads" and returns to the paste screen.
5. **The Downloads row:**
   - It shows the file name and "Audio · MP3 (converted)".
   - While running: "Converting · N%", or "Converting…" when the duration is unknown.
   - Cancel leaves no partial file. Retry on a failure starts again from the beginning. A cancelled item has no Retry.
   - When it ends: Open and Show in folder, and the notification says "Converted" or "Conversion failed". Update engine never shows.
6. **Safety and quitting:**
   - The output is named after the source file, with "name (2).mp3" on a clash, and the source is never modified.
   - Quitting counts and stops running conversions like downloads.

**How it's built:**
- **The headless `convert` module** (no GTK; it must pass the no-GTK import test):
  - `probe(path) -> (duration, audio_codec)` and `to_audio(path, ext, folder, on_progress, cancel) -> saved path`.
  - Encoding for this ticket: MP3 only, libmp3lame at VBR quality 2, first audio stream, no video.
  - Progress from `-progress pipe:1`, as `out_time_us / duration` through Core's Progress with phase `converting`, clamped to 100.
  - It writes into a fresh `.vdl-` temp folder inside the Save folder, then claims the name with Core's existing claim function (imported, not copied). The temp folder is removed on success, failure and cancel.
  - Cancel reuses the Engine module's process-cancel watcher and kill helpers.
  - Every path is passed through `os.path.abspath` as its own argv item, with no shell.
- **Error table:** two new categories with no remedy, `no_audio` and `unreadable_file` (wording in the spec).
- **The new GUI module, `local_conversion`** (added to the test's GUI set), built like the Surprise module, holds the button action, the probe, the convert page and the enqueue. The main window gains only the button and a delegate.
- **The row's progress text:** only a converting phase below 100% shows the percent, so the Engine's own convert step is unchanged.

Spec: `.scratch/audio-only-local-conversion/spec.md` (Local conversion; user stories 13–45, 48).

**Blocked by:** 01 (Make room for Local conversion)

**Status:** ready-for-agent

- [ ] "Convert a file…" sits on the paste screen, always sensitive; the chooser filters video and audio; cancelling does nothing; a non-local file gets the toast
- [ ] "Reading the file…" with Cancel; `no_audio`, `unreadable_file` and `ffmpeg_missing` show on the error page with Back, and nothing is queued
- [ ] The convert page shows the file name, the duration, "Convert to" (MP3 selected, M4A greyed out), the shared Save to row, Start over and Convert; Escape returns to the paste screen
- [ ] Convert checks the Save folder like Download, queues a Queued download, toasts and resets
- [ ] The row shows "Audio · MP3 (converted)", "Converting · N%" (or "Converting…" without a duration), Cancel, Retry from 0% on failure, no Retry when cancelled, Open and Show in folder when finished, and never Update engine
- [ ] Notifications say "Converted" / "Conversion failed" for a Local conversion; the download wording is unchanged
- [ ] `convert` is headless and passes the no-GTK import test; `no_audio` and `unreadable_file` are in the error table with no remedy, and the error-table test covers them
- [ ] New offline conversion test (skips without ffmpeg), with clips built by ffmpeg lavfi (`testsrc` + `sine`, 2 s) plus a silent clip and a junk file:
  - MP3 output, codec checked with ffprobe; progress never goes backwards and ends at 100
  - `no_audio` on the silent clip, `unreadable_file` on the junk file
  - Cancel mid-run raises `cancelled` and leaves no `.vdl-` folder and no output
  - The source's bytes and modification time don't change
  - A second conversion into the same folder gives "name (2).mp3"
  - A source named "-clip ünï.mp4" converts
  - An empty PATH raises `ffmpeg_missing`
- [ ] New convert GUI smoke, which calls the post-pick handler with a fixture path in place of the dialog: Reading → convert page → Convert → a finished row with Open; Cancel of a running conversion; the `no_audio` error page; wired into the GUI smoke runner and runnable with `--only convert`; the full GUI smoke passes before commit
- [ ] No `VERSION` bump (that's ticket 05)
