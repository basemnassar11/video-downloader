# 02: Remember the Save folder between sessions

**What to build:** A Save folder the user picks in "Save to" is remembered the moment they pick it, and the next launch starts with it. At launch, if that folder is missing or can't be written to, the app uses the default (Downloads, else home) for that session without any message, but keeps the remembered path. Once the folder is back (for example, a drive plugged in again), it is used again. Only a new pick replaces it. Dismissing the picker changes nothing. Any trouble reading or writing the settings file is ignored, so the default is used and downloads are never blocked. Only the GUI changes; Core stays settings-free and has no GTK. See the spec's Implementation Decisions for the storage choice (a KeyFile in the XDG config directory) and the `set_folder` entry point.

**Blocked by:** 01 (Track the GUI smoke check with isolated settings).

**Status:** done

- [x] The folder dialog's success path goes through one Window method that sets the Save folder, updates the "Save to" row and remembers the path. Dismissing the dialog does not call it.
- [x] A newly built Window starts with the remembered Save folder when it exists and is writable; otherwise it starts with the default.
- [x] An unavailable remembered folder is not removed or overwritten.
- [x] A missing, empty or corrupt settings file, or a config directory that can't be written to, never raises and never shows anything to the user.
- [x] The smoke script checks, through Window behaviour only: pick → new Window has that folder; folder removed → new Window has the default; folder recreated → new Window has it again. It exits non-zero if any check fails.
- [x] Core modules are unchanged, and the unittest suite (`python3 -m unittest`) still passes.
- [x] `VERSION` is bumped to 1.0.5 and tagged `v1.0.5`.
- [x] The manual GUI checklist passes: pick a folder with the real dialog, restart, and "Save to" shows it.
