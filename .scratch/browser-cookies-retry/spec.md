# Spec: Browser sign-in

Status: ready-for-agent

## Problem Statement

When a user pastes a Page URL for a video that needs signing in, the app stops at a dead end: "This video needs you to sign in, or is private." with the advice "Only public videos can be downloaded." and no button. That includes YouTube's "Sign in to confirm you're not a bot" check, which hits signed-out users on ordinary public videos. Most of the time the user is already signed in to that site in their own web browser, since they copied the link from it. The app never uses that sign-in, so the user has to give up or fall back to the terminal.

## Solution

When the Engine reports a sign-in error, the error page offers a button naming the user's browser, for example "Try with Chrome sign-in". Pressing it analyses the same Page URL again using that browser's sign-in, and the user goes on to pick a Format and download as usual. The browser's sign-in is used only for that one Primary video, only after the user presses the button, and is never remembered. If the site still wants sign-in, the error page explains it with no button. If the app couldn't use the browser's sign-in at all, a separate error says so and tells the user what to do.

## User Stories

1. As a user who hits a sign-in error, I want a button that uses my browser's sign-in, so that I can still download a video I'm allowed to watch.
2. As a user, I want the button to name my browser, so that I know exactly whose sign-in is about to be used.
3. As a user, I want my browser's sign-in to be used only when I press the button, so that nothing reads my browser behind my back.
4. As a user who pressed the button, I want the same Page URL analysed again without pasting it, so that it takes one click.
5. As a user, after a successful Browser sign-in, I want the usual details page with Formats, so that the rest of the flow is unchanged.
6. As a user, I want the download of that Primary video to use the same Browser sign-in, so that a download doesn't fail after the analysis worked.
7. As a user whose Queued download failed, I want Retry to keep the Browser sign-in, so that retrying doesn't hit the sign-in wall again.
8. As a user, I want the next Page URL I paste to start without my browser's sign-in, so that it's never reused for something I didn't ask about.
9. As a user, I want the Browser sign-in never saved between launches, so that nothing from my browser lingers in the app.
10. As a user whose video still needs sign-in after a Browser sign-in, I want a plain explanation with no button, so that I'm not stuck pressing the same button again and again.
11. As a user whose browser couldn't be read (no profile, locked keyring, unreadable browser), I want an error that says "Couldn't use Chrome's sign-in." and "Open Chrome, sign in to the site, then try again.", so that I know the problem is on my machine, not the site.
12. As a user with no supported browser, I want no button at all, so that I'm never offered something that can't work.
13. As a user who set `VDL_BROWSER`, I want that browser used instead of my desktop's default, so that I can choose which sign-in is used.
14. As a user whose default browser is Firefox, I want Firefox's sign-in used, so that it works with the browser I actually use.
15. As a user whose default browser is Chrome, I want Chrome's sign-in to work after installing the app, so that I don't have to install anything by hand.
16. As a user, I want the Fallback scan never to use my browser's sign-in, so that only the Engine sees it.
17. As a user of Surprise me, I want Surprise picks never to use my browser's sign-in, so that it's never read automatically.
18. As a user with Clipboard watch on, I want the Clipboard prompt never to trigger a Browser sign-in, so that copying a link doesn't read my browser.
19. As a user, I want Escape and Cancel to work during a Browser sign-in analysis as they do for any analysis, so that I can back out.
20. As a user, I want Back on the sign-in error page to return to the paste screen as today, so that I can paste a different link.
21. As a user, I want the error page's wording to use the app's usual short, plain voice, so that it feels like the rest of the app.

## Implementation Decisions

- The decision and its privacy boundary are recorded in ADR 0002 (browser cookies only on explicit per-video request). It narrows the opaque-video-fallback spec's "never import browser cookies" rule only for this user-pressed action. Every automatic path stays cookie-free.
- **Choosing the browser (Core):** a new public Core function, `signin_browser()`, returns the Engine's name for the browser to use, or none. Order: the `VDL_BROWSER` environment variable (mapped from a command name to the Engine's name), else the desktop's default browser from `xdg-settings get default-web-browser` (desktop id mapped to firefox, chrome, chromium or brave), else none. Unknown browsers give none. The GUI uses this to show and label the button. It stays stdlib-only (no GTK), like the rest of Core.
- **Analysis (Core):** `analyse` takes an optional `browser` argument. When it is given, the Engine analysis gets `--cookies-from-browser <browser>`. The Fallback scan is still called the same way when the Engine fails, but without the browser.
- **Carrying the browser:** the resulting Primary video carries the browser in its existing request context, next to the Referer, User-Agent and cookie jar. `download` adds `--cookies-from-browser` whenever the request context names a browser. So the Queued download and its Retry use it, and nothing else does. Nothing is written to the settings file.
- **New error category `browser_signin_failed`:** message "Couldn't use <browser>'s sign-in.", advice "Open <browser>, sign in to the site, then try again." The Engine lines that signal it (no cookies database found, secretstorage or keyring errors, failure to read the browser) are matched before `login_required`. They must come first because `login_required` already matches any line mentioning cookies, and the first match wins. A partial decryption warning is not an error.
- **Error page (GUI):** `login_required` gets a button labelled "Try with <Browser> sign-in" when `signin_browser()` finds a browser and the failed analysis was not already a Browser sign-in. Otherwise the advice is shown as text, as today. Pressing it starts a normal analysis of the last Page URL with the browser set. `browser_signin_failed` shows its advice as text with no button.
- **Browser display names:** a small map from the Engine name to the name shown to the user (firefox → Firefox, chrome → Chrome, chromium → Chromium, brave → Brave).
- **Packaging:** the .deb's Depends gains `python3-secretstorage`. The Engine runs under the system `python3`, and without that module about half of Chrome's cookies can't be decrypted (measured 2026-12-03: 1206 of 2345).
- **Glossary:** the UI copy and code use the term Browser sign-in.
- **Version:** minor bump 1.4.2 → 1.5.0, tag `v1.5.0`.

## Testing Decisions

- Tests check external behaviour only: what the Engine is asked to do, which error category comes back, and what the window shows. They don't check private helpers.
- **Core seam (main):** `analyse` → `download`, using the existing `fake_engine` fixture, extended so the fake script also records the arguments it was called with. Cases:
  - `--cookies-from-browser chrome` reaches the Engine for both the analysis and the download when `browser="chrome"`.
  - The flag is absent when no browser is given.
  - The flag is absent from the Fallback scan's Engine calls.
  - Recorded browser-read failure lines become `browser_signin_failed`, and a plain sign-in line still becomes `login_required`.
- **`signin_browser()`:** tested by setting `VDL_BROWSER`, and by putting a stub `xdg-settings` on the PATH that prints a desktop id (`firefox_firefox.desktop`, `google-chrome.desktop`, an unknown one), plus the case with none.
- **GUI seam:** `tools/gui_smoke.py`, using the local test server's forbidden page (already `login_required`, as in the Core error tests). Cases:
  - With `VDL_BROWSER=chrome`, the error page shows "Try with Chrome sign-in".
  - With no browser found, there is no button.
  - After pressing it and getting `login_required` again, there is no button.
- **Prior art:**
  - The `Errors` and `Download` classes in the Core tests (recorded Engine stderr mapped to categories, `fake_engine`).
  - The smoke check's error-page states (the network error's Retry button check).
- No test reads real browser cookies. The real-machine check was done by hand during design.

## Out of Scope

- Snap Chromium: it keeps its profile in `~/snap/chromium/common/chromium`, which the Engine doesn't search. It gets `browser_signin_failed`. Passing that profile path to the Engine comes later, if needed.
- A setting or menu toggle for Browser sign-in, or remembering it between Page URLs or launches.
- Picking a browser profile or Firefox container, and a browser picker on the button.
- Using browser cookies in the Fallback scan, Surprise me or Clipboard watch.
- Importing a cookies.txt file, entering passwords, or signing in from inside the app.
- Bypassing DRM, geo-blocks or CAPTCHA challenges.

## Further Notes

- Measured on the target machine (2026-12-03, Engine 2026.11.23): snap Firefox read 590/590 cookies. Chrome (the desktop default) read 2345, but 1206 couldn't be decrypted before `python3-secretstorage` was installed.
- The issue holding the decisions and evidence is `.scratch/browser-cookies-retry/issue.md`.
- The work is a GUI change, so run the GUI smoke check before committing (AGENTS.md).
