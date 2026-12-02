# 01: Walking skeleton: paste a Page URL, download a plain video

Spec: [Video Downloader spec](../../video-downloader/spec.md)

**What to build:** The thinnest end-to-end path. The user launches the GTK4/libadwaita window, pastes the Page URL of a page with a plain `<video>`/`<source>`, presses Enter, sees the title and a raw list of Formats, picks one and downloads it to their Downloads folder with a percentage progress bar. Core (no GTK imports) exposes `analyse(page_url)` and `download(primary_video, format, folder, on_progress, cancel)` and drives the Engine as a subprocess (JSON info dump; JSON progress lines), reading its output off the GTK main thread. Until Engine provisioning lands, Core uses the private Engine if present, otherwise yt-dlp on PATH. This ticket also sets up the test harness: a stdlib `unittest` suite with a local `http.server` serving fixture pages and short videos generated with ffmpeg at test time.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] `analyse` on the plain-`<video>` fixture page returns a PrimaryVideo with a title and at least one Format
- [x] `download` of that Format writes the file into the target folder, and `on_progress` reports increasing percent up to completion
- [x] The GTK window does paste → analyse → list → download → "done", and the UI never freezes during analysis or download
- [x] Tests run offline with `python3 -m unittest` and finish in seconds
- [x] The app runs from the repo with one documented command
