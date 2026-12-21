# Spec: Audio only and Local conversion

Status: done

## Problem Statement

A user who wants just the sound of a video has to scroll to the bottom of a long Format list to find the MP3 and M4A rows, and often misses them. The default pre-selection is a 720p video, so the easy path always saves a video file.

A user who already has a video or audio file on this device and wants it as MP3 or M4A has no way to do that in the app. They need a terminal and ffmpeg, which is exactly what the app exists to avoid.

## Solution

**Audio only.** The details page gets an "Audio only" switch beside "Show all formats". With it on, the Format list shows only Audio-only formats and the MP3 row starts selected. With it off, the list and the 720p default are exactly as today. The app remembers the switch between sessions. For a video with no sound the switch is greyed out and says why, without forgetting the remembered setting.

**Local conversion.** The paste screen gets a quiet "Convert a file…" button. It opens a file chooser for video and audio files. The app reads the file, then shows a small page with the file name, its duration, a "Convert to" choice (MP3 or M4A), the Save folder and a Convert button. The conversion is a Queued download. It shows its Progress on the Downloads page and can be cancelled and retried like any other. It finishes as an MP3 or M4A file in the Save folder under a name that never overwrites anything, and the original file is never changed.

## User Stories

The 48 numbered user stories are in [user-stories.md](user-stories.md).

## Implementation Decisions

### Domain

- **Glossary (done in the grilling session):** **Audio only** and **Local conversion** were added. **Queued download** now reads "a Primary video and a chosen Format, or a Local conversion; written to the Save folder", and its Retry sentence notes that a Local conversion starts again.
- The MP3/M4A choice of a Local conversion is **not** a Format: the glossary defines a Format as a rendition of the Primary video. It has no glossary term. In the UI it is the "Convert to" group, and in code the value is called `ext` (never `fmt`).
- No ADR: none of these decisions is hard to reverse.

### Audio only

- New headless functions in the Format curation module, re-exported from Core:
  - `shown(video, show_all, audio_only) -> (formats, default)`: the list the details page draws and the Format it pre-selects.
    - The Show all merge moves here unchanged from the window: curated first, then raw Formats whose id isn't already listed.
    - With `audio_only`, it keeps only Formats of kind `audio-only`.
    - The default: with `audio_only`, the curated MP3 conversion row. Otherwise today's rule, the default Format of the curated list, falling back to the expanded list only when the curated list is empty.
  - `has_sound(video)`: false only when every raw Format the Engine reported is `video-only`. An unknown codec counts as sound, which matches the existing `has_codec`.
- `curate()` and `default_format()` don't change.
  - Known and left alone: on a silent video `curate()` still builds MP3/M4A rows from the silent stream. This is a separate existing bug, outside this spec.
  - The prototype's worry about re-encoding an MP3 page was checked and doesn't apply: the Engine copies the stream when the source is already MP3.
- The window's Format-list fill only draws rows from `shown()`.
- The Audio only `Adw.SwitchRow` sits in the options group beside Show all formats.
  - On each new video: sensitive and set to the remembered value when `has_sound`. Otherwise off, insensitive, with the subtitle "This video has no sound".
  - Only a flip by the user writes the setting. A programmatic set on a new video doesn't.
  - Show all formats keeps its current behaviour: reset to off on each new video, not remembered.
- Settings: a boolean `audio_only` in the existing `[save]` group, read by a `remembered_audio_only()` next to the Parallel downloads reader, false when unset or unreadable. It's written with the existing `remember()`.

### Local conversion: headless module

- A new headless module, `convert` (stdlib only, no GTK; it must pass the existing no-GTK import test). Its interface:
  - `probe(path) -> (duration, audio_codec)`:
    - Runs ffprobe as JSON on the first audio stream and the container duration. `duration` is seconds, or None when unknown.
    - No audio stream raises `no_audio`. ffprobe failing or reporting an unreadable file raises `unreadable_file`, with ffprobe's last stderr line as detail. No ffprobe raises `ffmpeg_missing`.
  - `to_audio(path, ext, folder, on_progress, cancel) -> saved path`, with `ext` either `"mp3"` or `"m4a"`:
    - Probes again, so a Retry works on its own and a file changed since the pick is caught.
    - Encoding:
      - MP3: libmp3lame, VBR quality 2.
      - M4A: stream copy when the source audio codec is AAC, otherwise AAC at 192k.
    - It always maps the first audio stream only and drops video.
    - ffmpeg runs with `-nostdin`, `-progress pipe:1` and `-nostats`.
    - Progress comes from `out_time_us` divided by the duration, reported through Core's existing Progress with phase `converting`. The percent is clamped to 100. With an unknown duration, percent is None.
    - It writes into a fresh hidden temp folder inside the Save folder, the same `.vdl-` prefix Core's download uses, as `<source stem>.<ext>`. It then claims the final name with Core's existing exclusive-claim function: imported and reused, not copied or moved. No `-y` is needed, because the temp folder starts empty.
    - It removes the temp folder on success, failure and cancel. A conversion keeps no partial file, because it can't resume.
    - Cancel reuses the Engine module's existing process-cancel watcher and kill helpers. A cancelled run raises `cancelled`.
    - ffmpeg exiting non-zero raises `unreadable_file`, with ffmpeg's last stderr line as detail; a full disk or a Save folder gone mid-run raises `save_failed` instead.
    - Creating the temp folder or claiming the name failing raises `save_failed`.
    - No ffmpeg raises `ffmpeg_missing`.
  - Paths:
    - Every path is passed through `os.path.abspath` as its own argv item. No shell, and no `--` tricks.
    - A name with a leading "-" therefore becomes "/…/-name" and can't be read as an option.
    - The source is only ever an input and is never opened for writing.
- Error table: two new categories with no remedy.
  - `no_audio`: "That file has no sound to convert.", with the advice "Choose a video or audio file with sound."
  - `unreadable_file`: "Couldn't read that file.", with the advice "It may be damaged, or in a format ffmpeg can't open."
  - `ffmpeg_missing` is reused as it is.

### Local conversion: window

- **Prefactor first, as its own pure-move commit:**
  - The paste screen's builder moves out of the main window module into the page builders.
  - A download row is built from a title and a quality line, instead of a Primary video and a Format.
  - Nothing changes for the user. This keeps the main window module well under the 5,000-token pre-commit cap.
- **New GUI module, `local_conversion`** (added to the test's GUI set), built like the Surprise module: functions that take the window. It holds:
  - The "Convert a file…" action:
    - A `Gtk.FileDialog` with one filter for `video/*` and `audio/*`.
    - Cancelling the dialog does nothing. A file with no local path gets the toast "Choose a file on this computer".
  - The probe:
    - Runs in the background, using the existing background helper and the window's cancel token, under the analysing page titled "Reading the file…".
    - Errors go to the existing error page. Cancel and Escape return to the paste screen.
  - The convert page, a column page like the details page:
    - The file name as `title-3` and "Duration m:ss" in `dim-label`, with no thumbnail.
    - A "Convert to" `Adw.PreferencesGroup` with two radio `Adw.ActionRow`s: MP3, which starts selected and isn't remembered, and M4A.
    - A Save to row: an `Adw.ActionRow` with Change…, using the same folder picker.
    - Start over and Convert (the one `suggested-action`).
    - The Save folder setter updates both pages' Save to rows. Escape on this page returns to the paste screen.
  - Convert:
    - It runs the same writable-folder check and toast as Download.
    - It then queues `run(cancel) = convert.to_audio(path, ext, folder, …)` through the Download queue's `submit`, toasts "Added to downloads" and resets.
    - The row's title is the file name. Its quality line is "Audio · MP3 (converted)" or "Audio · M4A (converted)", the same wording the Format description uses.
- The paste screen's "Convert a file…" button is `flat` + `pill` under Surprise me, and always sensitive. The main window gains only the button and a one-line delegate.
- The Downloads row:
  - Its progress text shows "Converting · N%" when the phase is converting and the percent is below 100. Otherwise "Converting…", which is unchanged for the Engine's own convert step, since that reports 100.
  - Its notification says "Converted" or "Conversion failed" for a Local conversion, and "Downloaded" or "Download failed" otherwise.
  - Update engine never shows, because neither new category has the `update_engine` remedy.
- Quitting: no change. The quit question counts every active Queued download, and cancelling all of them waits for each run to return, so ffmpeg is stopped before the window closes.

### Version and docs

- README: one bullet under Use for Audio only, one for Local conversion.
- `VERSION` goes to 1.12.0 with tag `v1.12.0` once, when the last feature ticket lands. The pure-move commit doesn't bump.
- No new dependencies. ffmpeg and ffprobe are already in the package's `Depends:` (Debian ships ffprobe in the ffmpeg package).

## Testing Decisions

- **What makes a good test here:** it drives a public seam and checks what the user would see: the listed Formats and the pre-selection, a file in the Save folder, its codec, the error category. It never reaches into private helpers. A negative check ("no partial file", "source untouched", "setting not written") inspects the thing that would be wrong (the folder listing, the source's bytes and modification time, the settings file), so the check fails if the guard is removed.
- **Seam 1, Audio only:** `core.analyse` on local fixture pages, then `shown()` and `has_sound()`.
  - The DASH multi-resolution page, with separate audio:
    - Audio only off: today's list with the paired 720p selected.
    - Audio only on: only Audio-only formats, with the curated MP3 selected.
    - Both on: curated audio rows first, then the raw audio streams.
  - The plain single-file video page: the same three cases.
  - A new silent fixture (a video-only clip behind a page): `has_sound` is false.
  - Prior art: the default-format offline test, and the Show all formats checks.
- **Seam 2, Local conversion:** `convert.probe` and `convert.to_audio` only, in a new offline test module.
  - The test builds its own clips with ffmpeg lavfi (`testsrc` + `sine`, 2 seconds) in a temp folder: with AAC sound, with MP3 sound, silent, and a junk file.
  - It covers:
    - MP3 output and M4A output, checking the codec with ffprobe.
    - M4A from AAC is a copy, while M4A from MP3 is re-encoded. The check is the output codec and that the copy finishes, not timing.
    - The last progress report reaches 100, and percents never go backwards.
    - `no_audio` on the silent clip, and `unreadable_file` on the junk file.
    - Cancel mid-run raises `cancelled` and leaves no `.vdl-` folder and no output.
    - The source's bytes and modification time don't change.
    - Converting twice into the same folder gives "name (2).mp3".
    - A source named "-clip ünï.mp4" converts.
    - A missing ffmpeg, by emptying PATH, raises `ffmpeg_missing`.
  - It skips when ffmpeg isn't installed.
  - Prior art: the Core tests that build lavfi clips through the shared fixture helpers, and the resume and queue offline tests for cancel.
- **The error table:** the existing error-table offline test picks up the two new categories, checking that each has a message and no remedy.
- **Seam 3, GUI:** the existing `gui_smoke` harness drives the real window and saves a PNG of each state. Run it before committing GUI changes.
  - The extended formats smoke:
    - The switch on, off, and greyed out on the silent page.
    - Remembered across a fresh window, where the settings file is what's checked.
    - A silent video doesn't overwrite the setting.
  - The new convert smoke:
    - It calls the post-pick handler with a fixture path, standing in for the file dialog.
    - It checks "Reading the file…", the convert page, Convert to a finished row with Open, Cancel of a running conversion, and the `no_audio` error page.
- The Download queue gets no new tests, because `submit(run)` is already covered and conversions use it unchanged.

## Out of Scope

- Batch conversion, or several files at once.
- More output types (WAV, FLAC, Opus), bitrate or quality settings, trimming, metadata or cover art.
- Drag-and-drop of files onto the window.
- Fixing `curate()` building MP3/M4A rows from a silent stream.
- Remembering the "Convert to" choice, or Show all formats.
- Resuming a failed conversion (Retry starts again).

## Further Notes

- A throwaway prototype of both parts (an HTML state walk-through) settled these points:
  - "No Audio-only Formats" never happens, which led to the `has_sound` rule.
  - The temp output must be a folder, because the claim takes its name from the temp file.
  - Absolute paths make a leading "-" harmless.
  - Retry on a conversion starts again.
- Tickets come next via `/to-tickets`. The proposed breakdown:
  1. The pure move.
  2. Audio only.
  3. Convert a file to MP3, end to end.
  4. M4A.
  5. Release 1.12.0.
