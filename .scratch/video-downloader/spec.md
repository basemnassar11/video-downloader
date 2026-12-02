# Spec: Video Downloader (Ubuntu desktop app)

Status: ready-for-agent
Map: [Video Downloader](map.md)

> Several decisions below are **defaults pending a map ticket**. They are marked _(unverified, pending ticket NN)_. If that ticket resolves differently, the ticket wins and this spec must be updated.

## Problem Statement

A user on Ubuntu finds a video on a web page and wants to keep a copy. Doing this today means installing command-line tools, learning yt-dlp flags, reading cryptic format tables, and figuring out why a download failed (bad link? no video? needs login?). Browser extensions are unreliable and often grab ads or thumbnails instead of the video the user actually meant. There is no simple native desktop app where they paste a link, see what's available, pick a quality, and get the file.

## Solution

A native GTK4 / libadwaita desktop app. The user pastes a Page URL. The app finds the Primary video on that page (using the Engine, and falling back to a Fallback scan of the page's HTML when the Engine finds nothing), then shows its title, duration, thumbnail, and a list of Formats, including Audio-only formats, with container, resolution/quality, frame rate, codecs, bitrate and approximate size. The user picks a Format and a save folder and downloads it with a progress bar showing percentage, speed and time remaining, and can cancel at any time. Failures are explained in plain language with a suggested next step. The app installs with a single command or as a .deb.

## User Stories

1. As a user, I want to paste a Page URL into a single input field, so that I don't have to learn any command-line tool.
2. As a user, I want the app to accept a URL from my clipboard with a paste shortcut, so that getting started takes one keystroke.
3. As a user, I want the app to reject obviously invalid links immediately, so that I know I copied the wrong thing.
4. As a user, I want to see an "analysing" state while the page is examined, so that I know the app is working.
5. As a user, I want to cancel analysis of a slow page, so that I am not stuck waiting.
6. As a user, I want the app to find the Primary video on the page, so that I get the video I came for, not an ad or a thumbnail.
7. As a user pasting a link to a page with a playlist, I want the app to pick the single video the link refers to, so that I don't accidentally download a whole playlist.
8. As a user on a site the Engine doesn't support, I want the app to still find a plain `<video>` / `<source>` or direct .mp4/.m3u8 link on the page, so that ordinary embedded videos still work.
9. As a user, I want to see the video's title, so that I can confirm it is the right video.
10. As a user, I want to see the video's duration, so that I can judge how big the download will be.
11. As a user, I want to see the video's thumbnail, so that I can visually confirm it is the right video.
12. As a user, I want to see a list of available Formats, so that I can choose the quality I want.
13. As a user, I want each Format to show its container (MP4, WebM, …), so that I can pick one my player supports.
14. As a user, I want each Format to show its resolution and a quality label (360p, 720p, 1080p, 4K), so that I understand quality at a glance.
15. As a user, I want each Format to show its frame rate, so that I can pick 60fps when it matters.
16. As a user, I want each Format to show video and audio codecs, so that I can pick a compatible or efficient encoding.
17. As a user, I want each Format to show bitrate, so that I can compare quality between similar resolutions.
18. As a user, I want each Format to show an approximate file size, so that I know whether I have room and time.
19. As a user, I want sizes that are unknown to be shown as unknown (not 0 or blank), so that I am not misled.
20. As a user, I want a video-only stream to be offered already paired with the best audio, so that I never end up with a silent video by accident.
21. As a user, I want the shown size of a paired Format to include its audio, so that the estimate matches the final file.
22. As a user, I want Audio-only formats offered, so that I can save just the sound of a talk or song.
23. As a user, I want the Format list curated by default (one row per resolution plus audio-only rows), so that I am not overwhelmed by dozens of near-identical entries.
24. As an advanced user, I want a toggle to show every raw Format, so that I can pick an exact stream.
25. As a user, I want a sensible Format preselected (best quality), so that I can download with one click.
26. As a user, I want to choose a save folder with the native folder picker, so that the file goes where I expect.
27. As a user, I want the save folder to default to my Downloads folder, so that I don't have to pick it every time.
28. As a user, I want the saved file named after the video title, so that I can find it later.
29. As a user, I want to start the download with one button, so that the flow is obvious.
30. As a user, I want a progress bar with percentage, so that I know how far along it is.
31. As a user, I want to see download speed, so that I can tell if my connection is the bottleneck.
32. As a user, I want to see estimated time remaining, so that I can plan around it.
33. As a user, I want a visible "merging" step when video and audio are combined, so that the bar sitting at 100% doesn't look frozen.
34. As a user, I want to cancel a running download, so that I can stop a mistake or a slow transfer.
35. As a user, I want a cancelled download to leave no partial files behind, so that my folder isn't littered with junk.
36. As a user, I want a clear "done" state with a button to open the file or its folder, so that I can use the video immediately.
37. As a user, I want to start over with a new URL after finishing, so that I can download several videos one after another.
38. As a user, I want only one download at a time, with the start button disabled while one is running, so that the app's behaviour stays predictable.
39. As a user who pasted an invalid link, I want a message saying the link isn't a valid web address, so that I can fix it.
40. As a user whose page has no video, I want a message saying no video was found on that page, so that I stop retrying.
41. As a user on login-only content, I want a message saying the video requires signing in, so that I understand it's not a bug.
42. As a user on DRM-protected content, I want a message saying it is protected and cannot be downloaded, so that I don't keep trying.
43. As a user on geo-blocked content, I want a message saying it isn't available in my region, so that I understand the cause.
44. As a user with no network, I want a message saying the page couldn't be reached, so that I check my connection.
45. As a user whose Engine is out of date and failing, I want the error to suggest updating the Engine, so that I have a fix to try.
46. As a user, I want an "Update engine" action in the app, so that I can fix site breakages without a new app release.
47. As a user launching the app for the first time, I want the app to fetch the Engine automatically with visible progress, so that setup needs no terminal.
48. As a user without network on first launch, I want a clear message that the Engine could not be fetched, so that I know to retry later.
49. As a user whose ffmpeg is missing, I want a message saying so, so that I can reinstall it.
50. As a user whose save folder is not writable or full, I want a message saying so, so that I pick another folder.
51. As a user, I want install by running one command, so that setup is trivial.
52. As a user, I want a .deb I can install with the software centre or apt, so that it behaves like any other Ubuntu app.
53. As a user, I want the app in my applications menu with an icon, so that I can launch it like any other app.
54. As a user, I want uninstalling the package to remove the app cleanly, so that nothing is left in system directories.
55. As a user, I want the app to follow the system light/dark theme, so that it fits my desktop.
56. As a keyboard user, I want every action reachable by keyboard (Enter to analyse, Escape to cancel), so that I don't need the mouse.

## Implementation Decisions

**Stack**
- Python 3 (system interpreter), GTK4 + libadwaita through PyGObject. No PyQt.
- The Engine is yt-dlp; ffmpeg (system package) merges separate video and audio streams and does audio extraction.

**Engine provisioning** _(unverified, pending ticket 01)_
- The app uses a **private copy** of yt-dlp, not the apt package (the apt package goes stale and sites break).
- The private copy is the official standalone yt-dlp release file, stored in the user's data directory under the app's folder. It is fetched on first run and updated through yt-dlp's own self-update (`-U`), triggered by the "Update engine" action.
- First run with no Engine present shows a setup state that downloads it, with progress and a retry on failure.

**Process architecture** _(unverified, pending ticket 07)_
- The Engine runs as a **subprocess**, not imported. Analysis uses its JSON info-dump output; downloads use a machine-readable progress template that emits one JSON line per progress update.
- Cancel = terminate the subprocess, then delete the partial / fragment files for that download.
- Subprocess I/O is read off the GTK main thread; updates are posted back to the main loop. The UI never blocks.
- Playlist URLs are analysed with "no playlist" behaviour, so a single video is returned.

**Modules** (smallest viable count)
- **Core** — no GTK imports. Public interface:
  - `analyse(page_url) -> PrimaryVideo` or raises a typed `AppError`.
  - `download(primary_video, format, folder, on_progress, cancel) -> saved_path` or raises `AppError`. `on_progress` receives percent, speed, ETA and a phase (downloading / merging). `cancel` is a token the GUI can trip.
  - `ensure_engine(on_progress)` / `update_engine()` for provisioning.
  - Internally: Engine invocation, conversion of yt-dlp's raw format data into the Format list, the Fallback scan, and the mapping from Engine errors to categories.
- **GUI**: one libadwaita application window. It is a thin layer: it calls Core and renders the states. No logic in it beyond presentation.
- **Packaging**: build script for the .deb plus a one-command install script.

**Domain shapes**
- `PrimaryVideo`: title, duration (may be unknown), thumbnail URL (may be absent), source page URL, list of `Format`, and whether it came from the Engine or the Fallback scan.
- `Format`: id (the Engine selector to download it, which may be a video+audio pair), kind (video+audio / video-only-paired / audio-only), container, width/height, quality label, fps, video codec, audio codec, bitrate, approximate size (may be unknown), and whether the size is exact or estimated.
- `AppError` categories: `invalid_url`, `no_video`, `login_required`, `drm_protected`, `geo_blocked`, `network`, `engine_outdated`, `engine_missing`, `ffmpeg_missing`, `save_failed`, `cancelled`. Each has a fixed user-facing message and a suggested action. Unknown Engine failures map to a generic error that shows the Engine's last error line and suggests updating the Engine. _(Exact signal → category mapping pending ticket 05.)_

**Format list** _(unverified, pending ticket 04)_
- Default view, curated: one row per distinct resolution (best stream at that height, preferring MP4/H.264 when quality is tied), each video-only stream paired with the best audio; then Audio-only rows (best native audio, plus MP3 and M4A conversion options).
- Toggle to "show all formats" lists every raw Engine format.
- Paired size = video size + audio size; when either is unknown, size shows "unknown"; Engine estimates are labelled "~".
- Quality label from height: 144p … 1080p, 1440p, 4K (2160), 8K (4320).
- Default selection: highest-quality curated row.

**Fallback scan** _(unverified, pending tickets 03 and 06)_
- Runs only when the Engine reports no video / unsupported URL.
- Fetches the page HTML and collects candidates from `<video src>`, `<video><source src>`, and direct links ending in .mp4 / .webm / .m3u8 (resolved against the page URL).
- Ranking: skip URLs on a short built-in ad/tracker domain list; prefer `<video>` elements over bare links; among `<video>`, prefer the first one in the document with explicit dimensions, otherwise the first.
- The chosen candidate URL is handed back to the Engine for analysis and download, so Formats, progress and merging work the same way.
- No video found by either path raises `no_video`.

**GUI flow** _(unverified, pending ticket 09)_
- A single window that steps through states: URL entry → analysing (cancellable) → details (thumbnail, title, duration, Format list, folder picker, Download) → downloading (progress, speed, ETA, phase, Cancel) → done (Open file / Show in folder / New download) or error (message + action). Engine setup state on first run. "Update engine" in the app menu.
- Save folder defaults to the XDG Downloads directory; chosen with the native GTK file dialog. Filename comes from the title via the Engine's output template (sanitised by the Engine).
- One download at a time.

**Packaging** _(unverified, pending ticket 08)_
- .deb built with `dpkg-deb` from a build script in the repo. Depends on: python3, python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1, ffmpeg.
- Installs the app code under a private lib directory, a launcher on PATH, a .desktop entry and an icon.
- The Engine is **not** shipped in the .deb; it is fetched on first run into the user's data directory.
- The one-command install script builds the .deb and installs it with apt (pulling its dependencies).

## Testing Decisions

- **One seam: Core's public interface** (`analyse`, `download`, plus `ensure_engine`). Tests assert only on what that interface returns, raises and reports: never on internal helpers, command-line arguments, or yt-dlp internals.
- **Real Engine, local fixtures.** Tests start a local HTTP server serving fixture pages and media. Short test videos (and a small HLS stream) are generated with ffmpeg at test time; nothing large is committed. Fixtures:
  - a page with a plain `<video>` / `<source>` → `analyse` returns a PrimaryVideo with at least one Format;
  - a page with only a direct .mp4 link, and one with a .m3u8 link → found via the Engine's generic handling or the Fallback scan;
  - a page with an ad-domain video plus the real video → the real one is chosen;
  - a page with no video → `no_video`;
  - a 404 page and an unreachable host → `network` / `no_video` as appropriate;
  - a malformed URL → `invalid_url` without touching the network;
  - a 403 / auth-required response → `login_required`.
- **Download behaviour:** `download` of a fixture produces the file in the target folder; `on_progress` is called with increasing percent ending at completion; tripping `cancel` mid-download raises `cancelled` and leaves no partial files in the folder.
- **Format list:** given the Engine's info for a fixture with separate video and audio streams, the curated list pairs each video with audio, includes Audio-only formats, sums sizes, and shows unknown sizes as unknown. Captured Engine JSON from a real multi-format site may be stored as a small fixture to test this conversion without network.
- **Error categories that can't be reproduced locally** (DRM, geo-block, Engine outdated) are tested by feeding the captured Engine error text through the same Core path (via a fake Engine executable that prints a recorded message and exits non-zero), not by mocking Python internals.
- **What makes a good test:** it would still pass if Core were rewritten internally with the same behaviour; it runs offline; it is fast (seconds).
- **GUI** gets no automated tests; manual checklist: each state renders, keyboard shortcuts work, light/dark theme.
- **Packaging** check: build the .deb, `dpkg-deb --info` / `--contents` show the expected files and Depends; install in a clean container and launch.
- **Prior art:** none, the repo is new. The tests use Python's stdlib `unittest` plus stdlib `http.server`; no extra test dependencies.

## Out of Scope

- Rendering pages in a headless browser to find videos.
- Playlist or multi-video downloads.
- Download queue or parallel downloads.
- Flatpak / Snap packaging.
- Downloading DRM-protected content (it is detected and explained, never circumvented).
- Signing in / cookies-from-browser for login-only content (error only in v1; on the map's Not yet specified list).
- Remembering settings between sessions beyond the default folder (on Not yet specified).

## Further Notes

- Vocabulary follows `GLOSSARY.md`: Page URL, Primary video, Format, Audio-only format, Engine, Fallback scan.
- All nine map tickets are still open; this spec fills their gaps with defaults (marked above). The three research tickets (01, 02, 03) should ideally be resolved before implementation of Engine provisioning, the Fallback scan and the error mapping starts.
- The target system is Ubuntu 26.04 LTS (Python 3.14, GTK 4.22, libadwaita 1.9).
- Implementation tickets: `.scratch/video-downloader-build/issues/` (01–07).
