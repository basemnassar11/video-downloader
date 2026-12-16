# Show all formats keeps the curated Formats

Status: done
Spec: [spec.md](spec.md)

## Problem

Turning on "Show all formats" on the details page replaces the curated Format list with `video.all_formats` (`app.py:192`). That list holds only the Engine's raw Formats (`core.py:71`), while the curated list (`formats.curate`, `formats.py:80-109`) is what pairs separate video and audio streams into one Format, adds the best Audio-only Format, and adds the MP3 and M4A Audio-only conversion Formats. With the switch on, those MP3/M4A rows disappear, video-only streams appear unpaired, and `core.default_format` (`formats.py:112-118`, called at `app.py:193`) can pre-select a silent 720p video-only stream on any site with separate streams (DASH/YouTube-like pages). A user who turns on the switch to inspect or pick a specific Format can therefore download a video with no sound without noticing. The GUI smoke only toggles the switch and asserts nothing about the rows (`tools/gui_smoke.py:149-152`); the hardening smoke only checks that the switch enables Download when `formats` is empty (`tools/smoke_hardening.py:59-63`).

This was already found in code review and recorded as the runner-up in `.scratch/surprise-miss-report/issue.md:32`.

## Proposal

"Show all formats" should show the curated Formats unchanged (paired video+audio rows, the best Audio-only Format, and the MP3/M4A Audio-only conversion Formats) followed by the extra raw Formats the Engine reported that are not already in the curated list. The pre-selected Format should come from the curated list by the usual rule (720p, else nearest below, else lowest), so turning the switch on never pre-selects a silent video-only stream. The default list and the ten-minute Surprise pick rules stay unchanged.

## First slice

In `Window.fill_formats` (`app.py:187-205`), build the expanded list from `video.formats` plus any `video.all_formats` entry whose `id` is not already there, and choose the default with `core.default_format(video.formats)` (falling back to the expanded list only when the curated list is empty). Add a check that a DASH fixture with the switch on still lists MP3/M4A and leaves the paired 720p row selected. Presentation only; no new dependency or Core change. Bump `VERSION` and tag per `AGENTS.md`.

## Evidence

- `.scratch/surprise-miss-report/issue.md:32`: records the Show all formats defect and its size S
- `app.py:187-205`: `fill_formats`; line 192 swaps to `all_formats`, line 193 picks the default from it
- `core.py:71`: `all_formats` is only `format_from_raw(f)` over raw Engine formats
- `formats.py:80-109`: `curate` pairs streams and adds the MP3/M4A Audio-only conversion Formats
- `formats.py:112-118`: `default_format` picks a height row, so raw video-only rows can win
- `tools/gui_smoke.py:149-152`: the smoke toggles Show all without asserting rows or choice
- `tools/smoke_hardening.py:59-63`: only checks Download sensitivity when `formats=[]`
- `test_core.py:125-127`: confirms `all_formats` is raw Engine formats only

## Considered and set aside

- Load thumbnails with the video's request context: `app.py:173` uses a bare `urllib.request.urlopen` (default Python user agent, no Referer or cookies) while Fallback scan posters can sit behind the same Referer/cookie gate as the video (`fallback.py:241-242`, `engine.py:101-114`, `core.py:44`); also breaks `CODING_STANDARDS.md:8`. Real, S, runner-up.
- Remember tried Candidate pages between Surprise presses: every press builds a fresh `Searcher` (`surprise.py:18`), so a downloaded or skipped video can come back; noted in `.scratch/row-update-engine/issue.md:31`, S, no repeat report yet.
- Add OPUS, FLAC and WAV Audio-only conversion Formats: Parabolic offers them (https://github.com/NickvisionApps/Parabolic), but `formats.py:104` only makes MP3/M4A; comparable-tool evidence only.
- Open the finished file from its notification: deferred in `.scratch/download-done-notification/issue.md:28` and `.scratch/surprise-miss-report/issue.md:33`; saves one click.
- Embed metadata and thumbnails in the saved file: Parabolic and Open Video Downloader offer it (https://github.com/NickvisionApps/Parabolic, https://github.com/jely2002/youtube-dl-gui); no repo evidence and needs Format/ffmpeg decisions.
- Miss report link credentials and site label: already filed as `.scratch/miss-report-site-label/issue.md` (`ready-for-agent`).
- Subtitles: `wontfix` in `.scratch/subtitles/issue.md`.
- Playlists, download history, browser cookies/sign-in, filename templates, speed limits and pause/resume: out of scope or ruled out by the map, specs and ADRs.

## Comments

### Grilling decisions (2026-12-16)

1. **List:** Show all formats lists the curated Formats first in their current order (paired rows, best Audio-only row, MP3/M4A conversion rows), then every raw Engine Format whose `id` is not already in the curated list. Raw video-only streams of a paired height stay visible. Only raw extras are filtered; curated MP3/M4A rows share the source audio row's id and are never dropped.
2. **Default:** The pre-selected Format always comes from `core.default_format(video.formats)`; only when the curated list is empty does it fall back to `default_format` over the expanded list, keeping Download enabled when curated Formats are missing.
3. **Toggling:** Keep the current reset-to-default behavior on each toggle; preserving the selection across a toggle is out of scope.
4. **Layer:** Presentation-only in `Window.fill_formats` (`app.py`). `PrimaryVideo.all_formats` stays raw Engine formats and Core is unchanged.
5. **Records and version:** No new glossary term ("Format" and "Audio-only format" cover it), no ADR (easy to reverse), patch bump `VERSION` 1.11.0 → 1.11.1 with tag `v1.11.1` at implementation.
6. **Check:** New `tools/smoke_formats.py` flow wired into `tools/gui_smoke.py`, replacing the existing bare Show all toggle and runnable with `--only formats`. It opens `dash/multi.mpd` with Find video, checks the curated 720p paired row is selected, turns Show all on and checks MP3/M4A rows and raw extra rows remain with the paired 720p still selected, then turns it off and checks the curated list returns.
