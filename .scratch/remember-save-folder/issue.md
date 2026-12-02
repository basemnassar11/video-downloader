# Remember the save folder between sessions

Status: done
Spec: [spec.md](spec.md)

## Problem

Every launch resets the save folder to the XDG Downloads directory (`app.py:96-97`), and a folder picked with "Change…" (`app.py:282-291`) lives only in `Window.folder` for that session. A user who keeps videos in, say, `~/Videos/Saved` has to reopen the folder picker on every launch, every time. The original spec pushed this out of v1 ("Remembering settings between sessions beyond the default folder", `.scratch/video-downloader/spec.md:158`) and the map parks it under Not yet specified ("Settings persistence: remembered save folder…", `.scratch/video-downloader/map.md`). Since then, every release has gone to Fallback scan work (`git log -- app.py` shows no GUI feature change since `679aad9`/`b020771`).

## Proposal

The GUI remembers the last folder the user picked in "Save to" and starts with it next time. If that folder no longer exists or can't be written to, it falls back to the Downloads directory, as it does today. This is presentation state, so it stays in `app.py`: Core (`core.py`, `formats.py`, `fallback.py`) keeps no settings and imports no GTK (CODING_STANDARDS.md "Headless Core").

Storage: a `GLib.KeyFile` at `$XDG_CONFIG_HOME/video-downloader/settings.ini` (`GLib.get_user_config_dir()`). It is already installed through PyGObject, unlike `Gio.Settings`, which would need a compiled schema and a packaging change in `packaging/build-deb.sh`.

## First slice

- In `pick_folder`'s success path, write `folder=` to the key file.
- In `Window.__init__`, read it, and use it only if `os.path.isdir(p) and os.access(p, os.W_OK)`; otherwise use the current Downloads default.
- A missing or corrupt key file means "use the default", never an error.
- Manual check, added to the GUI checklist (no GUI tests, per the spec): pick a folder → restart → "Save to" shows it; delete that folder → restart → Downloads.

## Evidence

- `app.py:96-97`: folder recomputed from `DIRECTORY_DOWNLOAD` on every launch
- `app.py:282-291`: `pick_folder` sets `self.folder` in memory only
- `.scratch/video-downloader/spec.md:158`: persistence out of scope for v1
- `.scratch/video-downloader/map.md`, Not yet specified: "Settings persistence: remembered save folder, filename template, overwrite behaviour on existing file"
- https://github.com/unrud/video-downloader: comparable GTK yt-dlp front end that keeps its settings in gsettings

## Considered and set aside

- Cookies-from-browser for login-only content: the most valuable runner-up (Parabolic and Unrud both offer it, and the map lists it), but it reads browser cookie stores, which is a privacy decision that ADR-level triage should make first. Size M.
- Subtitle download/embed (Parabolic, Unrud): new Format/UI surface, and no user evidence in the repo yet.
- Overwrite behaviour on an existing file (map, Not yet specified): what yt-dlp currently does when the file already exists is unverified. Needs a research ticket before a feature.
- Clipboard auto-paste on launch (map, Desktop integration): Ctrl+V into the entry already covers story 2, so the gain is small.
- `core.py:50` text-matching error `_SIGNALS` ceiling: no recorded breakage, so it's speculative for now.

## Comments

### Grilling decisions (2026-12-03)

1. **Scope**: only the Save folder. Filename template, overwrite behaviour, "Show all formats" and the last-used Format are not remembered; they stay on the map's Not yet specified list.
2. **When**: the folder is saved the moment the user picks it in "Save to", whether or not a download follows.
3. **Missing at launch**: if the stored folder is missing or can't be written to, this session uses Downloads silently. The stored path is kept, so a removable drive's folder comes back once the drive is plugged in again. Only a new pick replaces it.
4. **Storage**: `GLib.KeyFile` at `GLib.get_user_config_dir()/video-downloader/settings.ini`, read and written by `app.py` only. Any read or write error is ignored and never shown to the user. Core stays unaware. `apt remove` leaves the file behind, as it does the Engine copy.
5. **Check**: `tools/gui_smoke.py` points `XDG_CONFIG_HOME` at a temporary folder and adds a round-trip check (pick folder → new `Window` → same Save folder). `tools/` gets committed along with the feature.
6. **Vocabulary**: "Save folder" added to `GLOSSARY.md`.

No ADR: this is easy to reverse.
