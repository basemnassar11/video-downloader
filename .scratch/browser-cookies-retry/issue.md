# Retry a sign-in video with the browser's cookies

Status: ready-for-agent

## Problem

When the Engine reports a sign-in wall, the app dead-ends. `login_required` maps to "This video needs you to sign in, or is private." with the advice "Only public videos can be downloaded." (`core.py:29-30`), and it has no error button (`app.py:180-181`, `BUTTONS` has no `login_required` entry). The `login_required` signal matches any yt-dlp line that mentions sign in, cookies, private video, members-only or HTTP 401/403 (`core.py:60`). That includes YouTube's "Sign in to confirm you're not a bot. Use --cookies-from-browser…" check, which hits signed-out users on ordinary public videos.

The user is usually already signed in to that site in their browser, since Clipboard watch assumes they copy links from it. The Engine can read those cookies itself (`--cookies-from-browser`), but the app never offers this. The v1 spec left it out only for v1 ("error only in v1", `.scratch/video-downloader/spec.md:157`). The map still lists it under Not yet specified ("Cookies-from-browser for login-only content… revisit once the error taxonomy settles", `.scratch/video-downloader/map.md:29`). The error taxonomy has been stable since v1.0.

## Proposal

On the `login_required` error page, show a button such as "Try with browser sign-in". Pressing it runs the analysis of the same Page URL again, and the Queued download that follows it, with the Engine's `--cookies-from-browser <browser>` flag. The browser is chosen as in Decision 2 below. Nothing is persisted: the choice applies to that one Primary video, the same way the ephemeral request context in `_engine_context_args` (`core.py:173`) is passed to both analysis and download. If no supported browser is found, or the retry still fails, the error page shows the plain-language error as it does today (Product principle 4). The cookies are read only after the user presses the button (principle 3).

## First slice

Core: an optional `browser` argument on `analyse`/`download` that adds `--cookies-from-browser`, carried in the existing request context on `PrimaryVideo`. GUI: one `BUTTONS` entry for `login_required` that calls a `retry_with_browser` method, and a new action string in `MESSAGES`. Offline test: the flag reaches the Engine command line for analysis and download, and stays off when the button is not pressed.

## Evidence

- `core.py:29-30`: the `login_required` message dead-ends ("Only public videos can be downloaded.")
- `core.py:60`: the signal includes `cookies` and `HTTP Error 40[13]`, which is yt-dlp's own pointer to `--cookies-from-browser`
- `app.py:180-181`: no button for `login_required`
- `.scratch/video-downloader/spec.md:157`, `.scratch/video-downloader/map.md:29`: deferred from v1, still Not yet specified
- `docs/adr/0001-headless-chromium-fallback-render.md`: browser detection already exists in Core
- https://github.com/NickvisionApps/Parabolic: "Cookies from browser" setting
- https://github.com/unrud/video-downloader: supports password-protected videos

## Decisions (grilling, 2026-12-03)

Recorded in `docs/adr/0002-browser-cookies-on-explicit-request.md`; term **Browser sign-in** added to `GLOSSARY.md`.

1. Offered only as a button on the `login_required` error page, with no setting.
2. Browser: `VDL_BROWSER`, else the desktop default (`xdg-settings get default-web-browser`) mapped to the Engine's name (firefox, chrome, chromium, brave). The button is hidden when the Engine doesn't support that browser.
3. Lifetime: one Primary video (its analysis, Queued download and Retry). Never saved.
4. Engine only, never the Fallback scan. A second `login_required` after a Browser sign-in shows advice and no button.
5. Surprise me and Clipboard watch are unchanged.

6. Chrome: add `python3-secretstorage` to the .deb `Depends` (`packaging/build-deb.sh:31`). The Engine runs under the system `python3` (`#!/usr/bin/env python3`), so this makes Chrome's keyring-encrypted cookies readable.
7. The button names the browser: "Try with Chrome sign-in".
8. New category `browser_signin_failed` for when reading the browser itself fails (no profile, locked keyring, unreadable browser): "Couldn't use Chrome's sign-in." / "Open Chrome, sign in to the site, then try again." `login_required` stays for "the site still wants sign-in".
9. Version: minor bump 1.4.2 → 1.5.0, tag `v1.5.0`.

10. Known limit: snap Chromium keeps its profile in `~/snap/chromium/common/chromium`, which the Engine doesn't search, so it gets `browser_signin_failed`. Pass that profile path to the Engine later if it comes up.

Fact check: Firefox (snap) read 590/590 cookies. Chrome (this machine's default browser) read 2345, but 1206 could not be decrypted because the Engine's Python lacks `secretstorage`.

## Considered and set aside

- Subtitles (Parabolic, Unrud offer them): only comparable-tool evidence, no pain in this repo. M size, needs Format/UI design.
- Filename template (map, Not yet specified): low value now that never-overwrite (`4591071`) prevents clobbering.
- Real ad filter list (`fallback.py:16` ponytail): its own trigger ("if ads slip through in practice") has not fired.
- Structured error matching instead of regexes (`core.py:56` ponytail): debt with no reported misclassification yet.
- Playlists and download history: out of scope in the map and the parallel-downloads spec.

## Comments
