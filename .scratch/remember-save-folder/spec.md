# Spec: Remember the Save folder between sessions

Status: done
Issue: [Remember the save folder between sessions](issue.md)

## Problem Statement

A user who keeps downloaded videos somewhere other than their Downloads folder has to open the folder picker again on every launch, because the app forgets the Save folder when it closes. The original spec left settings persistence out of v1, and the map lists it under "Not yet specified". Each extra pick is a small chore, and if the user forgets it, files land in Downloads by mistake and have to be moved by hand.

## Solution

The app remembers the last Save folder the user picked and starts with it next time. If that folder is missing or can't be written to at launch (for example, a removable drive that isn't plugged in), the app quietly uses Downloads for that session but keeps the remembered folder, so it comes back once the drive returns. Only a new pick replaces it. Nothing else is remembered.

## User Stories

1. As a user who saves videos to a folder of my own, I want the app to start with that folder next time, so that I don't have to pick it on every launch.
2. As a user, I want the folder remembered as soon as I pick it in "Save to", so that it sticks even if I close the app before downloading.
3. As a user who has never picked a folder, I want the Save folder to stay my Downloads folder, so that the first-run experience is unchanged.
4. As a user who picks a different folder later, I want the new pick to replace the old one, so that the app always follows my latest choice.
5. As a user who dismisses the folder picker without choosing, I want the remembered folder to stay as it was, so that cancelling the dialog changes nothing.
6. As a user whose remembered folder was deleted, I want the app to fall back to Downloads, so that a download never fails because of a folder that no longer exists.
7. As a user whose remembered folder is on a removable drive that isn't plugged in, I want the app to use Downloads for now without an error, so that I can still download.
8. As that same user, I want my drive folder to come back once the drive is plugged in again, so that one session without the drive doesn't make me pick the folder again.
9. As a user whose remembered folder became read-only, I want the app to fall back to Downloads, so that I don't hit a "Couldn't save to that folder" error on my first download.
10. As a user, I want the "Save to" row to always show the folder actually in use, so that I can see where the file will go before downloading.
11. As a user, I want the app to start normally even if its remembered settings are missing, empty or corrupt, so that a damaged settings file never stops me downloading.
12. As a user whose home configuration folder is read-only, I want picking a folder to still work for this session, so that failing to remember the folder never blocks a download.
13. As a user, I want no error message or toast about remembering the folder, so that a detail of the app's memory never interrupts me.
14. As a user who uninstalls the app, I accept that the small settings file stays in my home folder, as the app's private Engine copy does, so that uninstalling behaves the way it does today.
15. As a user running two windows or launches one after another, I want the most recently picked folder to win, so that the behaviour is predictable.
16. As a keyboard user, I want the folder picker to work exactly as before, so that remembering the folder adds no new steps.

## Implementation Decisions

- **Only the GUI changes.** Remembering the Save folder is presentation state and lives entirely in the GUI module. Core (analysis, Formats, Fallback scan) is untouched, keeps no settings and still imports no GTK. Core's `download` already takes the folder as an argument.
- **Storage:** a `GLib.KeyFile` (INI format) at `<XDG config dir>/video-downloader/settings.ini`, located with GLib's user-config-dir lookup so that `XDG_CONFIG_HOME` is honoured. It has one group with one key holding the folder path. It needs no new dependency, no GSettings schema and no packaging change.
- **Rejected options:** `Gio.Settings`, because it needs a compiled schema installed by the .deb and by the run-from-repo path. A JSON file in Core's data directory, because it mixes a GUI setting with the private Engine binary and moves state into Core.
- **New Window method `set_folder(path)`:** sets the Save folder in use, updates the "Save to" row and writes the path to the settings file. The folder dialog's success callback calls it. Dismissing the dialog does not call it.
- **Startup:** when the Window is built, it reads the stored path. It uses that path only if it is an existing directory the user can write to; otherwise it uses the current default (XDG Downloads, else home). A failed check does **not** remove or overwrite the stored path.
- **Errors:** any error reading or writing the settings file (missing file, unreadable or corrupt content, a config directory that can't be created) is swallowed and the default is used. These errors are never shown to the user. The settings directory is created when the first write needs it.
- **Saving:** the folder is written when the user picks it, not when a download completes. The last write wins and there is no locking.
- **Vocabulary:** "Save folder" is now defined in GLOSSARY.md. Use it in code comments and docs.
- **Versioning:** bump the app's `VERSION` to 1.0.5 and tag `v1.0.5`, as AGENTS.md requires.

## Testing Decisions

- **One seam: the real Window,** driven by the GUI smoke script in `tools/` (currently untracked; it gets committed with this feature). Core's unittest suite is unaffected and needs no new tests, because Core does not change.
- **Isolation:** the smoke script points `XDG_CONFIG_HOME` at a fresh temporary directory before building any Window, just as the test fixtures point `VDL_DATA_DIR` at a temporary Engine directory. This keeps it from reading or overwriting the developer's real settings.
- **Checks, all through public Window behaviour:**
  1. Call `set_folder(tmp)` on a Window, build a new Window, and check that its Save folder is `tmp`.
  2. Remove `tmp`, build a new Window, and check that its Save folder is the default (Downloads or home).
  3. Recreate `tmp`, build a new Window, and check that its Save folder is `tmp` again, proving the stored path was kept.
- **What makes a good test here:** it would still pass if the storage format changed. It checks only which Save folder a freshly built Window starts with, never the file's contents or key names.
- **Prior art:** the smoke script already drives every Window state against local fixtures and fails with a non-zero exit when a state isn't reached. The new checks add to its failures list the same way.
- **Manual GUI checklist addition:** pick a folder with the real dialog, restart the app, and check that "Save to" shows that folder.

## Out of Scope

- Remembering the filename template, overwrite behaviour, the "Show all formats" switch or the last-chosen Format (these stay on the map's Not yet specified list).
- A preferences dialog or any settings UI beyond the existing "Save to" row.
- Telling the user (toast or banner) that the remembered folder was unavailable.
- Removing the settings file on package uninstall.
- Moving any settings into Core.

## Further Notes

- The decisions come from the grilling session recorded in the issue's Comments (2026-12-03).
- The smoke script builds the Window inside its own application subclass, so it can build several Windows in a row without touching the user's running app instance.
