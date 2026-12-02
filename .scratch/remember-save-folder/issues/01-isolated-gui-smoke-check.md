# 01: Track the GUI smoke check with isolated settings

**What to build:** Commit the existing GUI smoke script, which drives the real window through every state against the local fixtures, so the coming Save folder checks have a tracked home. Before it builds any window, it points the XDG config directory at a fresh temporary folder, just as the fixtures already isolate the Engine data directory. Running it then can never read or overwrite a developer's real app settings. The app itself does not change, so there is no version bump.

**Blocked by:** None (can start immediately).

**Status:** done

- [x] The smoke script is tracked in git, as its own commit, separate from feature changes.
- [x] `XDG_CONFIG_HOME` points at a fresh temporary directory before the first Window is built.
- [x] `python3 tools/gui_smoke.py` still reaches every state and exits 0 on a machine with a display, yt-dlp and ffmpeg.
- [x] The staged files pass the pre-commit token cap and ruff.
