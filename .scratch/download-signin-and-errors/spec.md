# Spec: Browser sign-in and clearer download errors

Status: ready-for-agent

## Problem Statement

When a user finds a video with **Find video** and starts a download (for example, choosing an **Audio-only format** with the **Audio only** switch on), the download can fail and appear in the **Downloads** list as `"This video needs you to sign in, or is private."` — even when **Find video** just succeeded and returned the video's title and **Formats**.

That single dead-end message hides two distinct problems:

1. The Engine's error classification collapses `HTTP Error 403`, sign-in prompts, bot checks, members-only walls, and genuinely private videos into one `login_required` message and throws away the Engine's own error reason. On the entry page's recent **Downloads** list, the user only sees the first line of the row text, with no clue whether the video was blocked (`403`), hit a bot check, or is actually private.
2. There is no escape hatch when a video genuinely needs the user's browser session (including YouTube's bot check). **Browser sign-in** was removed alongside **Find video** when **Surprise me** became the only flow, and was left out when **Find video** returned. Now neither the error page nor a failed **Queued download** row offers to retry with the user's browser sign-in, and the `.deb` no longer depends on `python3-secretstorage`, which Chrome needs to decrypt its keyring-protected cookies.

## Solution

Split `HTTP Error 403` out from sign-in errors, attach a short scrubbed plain-language reason line to both categories (showing it right on the entry page's summary row as well as inside the **Downloads** page), and restore explicit, per-video **Browser sign-in** for both the analysis error page and failed **Queued download** rows.

- A `403` response without sign-in or bot-check wording is reported as `forbidden` (`"The site blocked this download."`) with the `Update engine` remedy (and `Retry` on a **Queued download** row).
- A sign-in, `401`, private, members-only, or bot-check failure stays `login_required` with a plain detail line (such as `"YouTube asked to confirm you're not a bot"`, `"This video is private"`, or `"Members-only video"`), never raw Engine URLs, credentials, or CLI flags.
- When a supported desktop browser is available and the user has not already tried **Browser sign-in** for that **Primary video**, both the `login_required` error page and a failed `login_required` **Queued download** row offer `"Try with <Browser> sign-in"`.
- Pressing that button uses the browser's sign-in for that one **Primary video** only (re-analysing on the error page, or retrying the same **Queued download** row in place), never saves it, never passes it to the **Fallback scan**, and never uses it inside **Surprise me**.
- The changes apply uniformly to all **Formats** (video and **Audio-only format** alike).

## User Stories

See [user-stories.md](user-stories.md).

## Implementation Decisions

### Domain docs and versioning

- Add a new ADR (`0006`) reopening **Browser sign-in** alongside **Find video** (recording why ADR 0005's removal of **Browser sign-in** is superseded while keeping **Clipboard watch** removed), and add a one-line superseding note to ADR 0005.
- Restore the **Browser sign-in** term in the glossary (do not add implementation error categories such as `forbidden` or `browser_signin_failed` to the glossary).
- Bump the app `VERSION` from `1.12.0` to `1.13.0` and create a matching `v1.13.0` git tag.

### Engine error classification and plain detail

- In the Engine module, split `HTTP Error 403` out from `login_required`:
  - `browser_signin_failed` (checked first, **only when a browser was requested** in the request context): matches missing browser cookies database, keyring/`secretstorage` failures, or unreadable browser cookie errors. Message: `"Couldn't use <Browser>'s sign-in."` (or a neutral fallback if browser display name isn't supplied); advice: `"Open <Browser>, sign in to the site, then try again."`; static remedy: `None`. A partial decryption warning is not an error.
  - `login_required`: matches `HTTP Error 401`, sign in / log in / cookies / private video / members-only / bot-check / authentication lines. Message stays `"This video needs you to sign in, or is private."`, static remedy: `None`, advice stays `"Only public videos can be downloaded."`.
  - `forbidden`: matches `HTTP Error 403` when sign-in / bot-check / authentication wording is not present on the same line. Message: `"The site blocked this download."`, static remedy: `"update_engine"`, advice: `"Update the engine, then try again."`.
- Add a small pure detail scrubber in the Engine module for `login_required` and `forbidden` errors:
  - Maps common known reasons to short plain phrases (for example: bot check → `"YouTube asked to confirm you're not a bot"`, private video → `"This video is private"`, members-only → `"Members-only video"`, age-restricted → `"Age-restricted video"`, `HTTP Error 403` → `"HTTP Error 403: Forbidden"`, `HTTP Error 401` → `"HTTP Error 401: Unauthorized"`).
  - Strips URLs, credentials, cookie values, and `--cookies` / `--cookies-from-browser` CLI hints before attaching any fallback detail, and falls back to empty detail if nothing clean remains.
- Keep `engine_outdated`, `engine_error`, `engine_missing`, and `network` remedies unchanged, and add `forbidden` → `"update_engine"` to the error table test expectation.
- Note that `browser_signin_failed` is formatted with the requested browser's display name (for example, `"Chrome"`, `"Firefox"`, `"Chromium"`, `"Brave"`) when raised from a **Browser sign-in** attempt.

### Browser detection and request context

- In the Engine module (re-exported from Core), restore `signin_browser() -> str | None` and `BROWSER_NAMES`:
  - Check `VDL_BROWSER` first (mapping command names to the Engine's browser names), else run `xdg-settings get default-web-browser` and map desktop IDs to `firefox`, `chrome`, `chromium`, or `brave`. Unknown values or missing `xdg-settings` return `None`.
  - Stays stdlib-only with no GTK dependency.
- Extend `RequestContext` with `browser: str | None = None`.
  - When `context.browser` is set, the Engine invocation adds `--cookies-from-browser <browser>`.
  - When `context.browser` is unset, `--cookies-from-browser` is never passed.
  - `_classify` receives whether a browser was requested (and its display name) so `browser_signin_failed` can never trigger on an anonymous run.
- In Core:
  - `analyse(page_url, cancel=None, browser=None)` attaches `browser` to the **Primary video**'s `RequestContext` when calling the Engine. The **Fallback scan** is still called without `browser`.
  - Include `"forbidden"` in `_FALLBACK_CATEGORIES` so a `403` page still tries the **Fallback scan** and still outranks a `"no_video"` scan result.
  - `download(...)` already passes `video.request_context` to the Engine, so both the **Queued download** and its `Retry` carry `browser` automatically.
- In the Discovery module:
  - Add `"forbidden"` to the Miss-report reason map (e.g. `"access blocked"`) so **Surprise me** reports `403` misses accurately. **Surprise me** never passes `browser`.
- In packaging:
  - Re-add `python3-secretstorage` to the `.deb` `Depends:` line so Chrome and Chromium cookies encrypted with GNOME keyring can be decrypted.

### Error page UI

- In the pages/window modules, when showing `login_required`:
  - If `signin_browser()` returns a browser and the failed analysis did not already use **Browser sign-in**, show a suggested-action button labelled `"Try with <Browser> sign-in"`.
  - Clicking it analyses the same **Page URL** again with `browser=<detected browser>`, keeping `Cancel` and `Escape` behaviour unchanged.
  - When no browser is found or **Browser sign-in** was already attempted for that failure, show the plain advice text and no **Browser sign-in** button.
  - `forbidden` uses the existing `update_engine` remedy button.
  - `browser_signin_failed` shows its message, advice, and `Back` with no **Browser sign-in** or retry button.
- Do not persist `browser` to settings or across **Page URLs**.

### Downloads page and entry summary UI

- In the Downloads page module:
  - Add a `"Try with <Browser> sign-in"` button to each `DownloadRow`, with an accessible label naming the download.
  - Keep track on the row/video whether **Browser sign-in** has already been tried for that **Primary video** (including when the initial **Find video** already used **Browser sign-in**).
  - Show the button only when `status == "failed"`, `error.category == "login_required"`, `signin_browser()` returns a browser, and **Browser sign-in** has not already been tried on that **Primary video**.
  - Pressing `"Try with <Browser> sign-in"` updates that row's **Primary video** request context to include `browser` (without affecting any other download or future **Page URL**), keeps `row.partial` in place, and re-queues the same row (`retry()`), refreshing its status to waiting immediately.
  - `Retry` remains visible on all failed rows (including after `browser_signin_failed` or a second `login_required`) and continues carrying the row's `browser`.
  - `Update engine` continues to appear whenever `error.remedy == "update_engine"`, which now includes `forbidden`.
- On the entry page's one-line **Downloads** summary row:
  - Bind the subtitle to show `<message> — <detail>` when the failed error has a non-empty `detail` (still single-line, ellipsized by GTK if long), and `<message>` alone otherwise. Non-failed statuses keep showing their single line as today.

### Audio-only uniformity

- Do not add an audio-only-only workaround or format-switching fallback unless reproducing the reported YouTube **Page URL** proves the failure is specific to audio-only format selection.

## Testing Decisions

- Tests verify external behaviour only: Engine command-line arguments, returned error categories and scrubbed detail text, Miss-report reasons, and visible GTK widget labels/visibility/actions. No test reads real browser cookies.
- **Core / Engine seam (headless, `unittest`):**
  - `test_error_table_offline.py`: verify `forbidden` is in `MESSAGES` with remedy `"update_engine"`, and verify `browser_signin_failed` has no static remedy.
  - `test_core.py` (using the existing `fake_engine` fixture, extended to record argv if not already):
    - `HTTP Error 403` maps to `forbidden` with scrubbed detail (`"HTTP Error 403: Forbidden"`) and still runs **Fallback scan** / outranks `"no_video"`.
    - `HTTP Error 401`, bot checks, private, and members-only lines map to `login_required` with scrubbed plain detail and no URLs or `--cookies-from-browser` text.
    - `browser_signin_failed` lines classify as `browser_signin_failed` **only** when `browser` is set; the same text without `browser` never produces `browser_signin_failed`.
    - `--cookies-from-browser <browser>` reaches the Engine for both `analyse(..., browser=...)` and subsequent `download(...)`, is absent when `browser` is `None`, and is absent from **Fallback scan** Engine calls.
    - `signin_browser()` respects `VDL_BROWSER`, stubbed `xdg-settings` desktop IDs (`firefox_firefox.desktop`, `google-chrome.desktop`, unknown), and missing `xdg-settings`.
  - `test_miss_report_offline.py` / `test_discovery_offline.py`: verify `forbidden` gets its Miss-report label and never triggers **Browser sign-in**.
- **GUI seam (`tools/gui_smoke.py` + smoke modules):**
  - Update `smoke_find_video.py` for `forbidden/page` → `forbidden` (with `Update engine` remedy), and cover `login_required` (e.g. a `401` fixture or faked `AppError`) with `VDL_BROWSER=chrome`, with no browser, and after a failed **Browser sign-in** attempt (button hidden; `browser_signin_failed` advice-only).
  - Add/extend a failed-row smoke flow (alongside `smoke_row_update.py` prior art) verifying:
    - `forbidden` row shows `Update engine` and `Retry`, and entry-page summary row shows `<message> — <detail>`.
    - `login_required` row shows `"Try with Chrome sign-in"` when `VDL_BROWSER=chrome`, retries in place carrying `browser` and preserving `partial`, hides the button after one **Browser sign-in** try, and keeps `Retry` carrying `browser` after `browser_signin_failed` or a second `login_required`.
    - No **Browser sign-in** button appears when no supported browser is detected or when **Find video** already used **Browser sign-in**.
- Per repo rules, run `python3 tools/gui_smoke.py <png-dir>` before committing any GUI changes.

## Out of Scope

- Snap Chromium profile discovery (`~/snap/chromium/common/chromium` is not searched by the Engine and hits `browser_signin_failed`).
- A persistent setting, menu toggle, or browser picker for **Browser sign-in**.
- Passing browser cookies to the **Fallback scan**, **Surprise me**, or restoring **Clipboard watch**.
- Importing a `cookies.txt` file, entering passwords, or signing in inside the app.
- Bypassing DRM, geo-blocks, or CAPTCHAs.
- Audio-only format fallback / re-selecting another stream when `audios[0]` fails (revisit only if reproducing the reported **Page URL** shows an audio-only-specific defect).

## Further Notes

- **Measured reproduction (2026-12-21, Engine `2026.12.12`):**
  - **Page URL:** `https://www.youtube.com/watch?v=DtivMo76qCg` (`خانوك يا احمد | باسم الكربلائي`, curated **Audio-only formats**: `140` raw m4a, `140` → mp3, `140` → m4a).
  - `core.analyse` succeeded (`rc: 0`).
  - `core.download` on format `140` failed intermittently: in a 5-try check on raw m4a, **2 of 5 tries failed** (and 3 of 5 succeeded) with raw Engine stderr:
    `ERROR: unable to download video data: HTTP Error 403: Forbidden`
    which the app currently misclassifies as `login_required` (`"This video needs you to sign in, or is private."`). Converted `mp3` and `m4a` both succeeded on their single try in the earlier run, confirming the failure is an intermittent `HTTP Error 403: Forbidden` rather than a private video or an MP3/M4A conversion bug.
  - Every run also logged this Engine warning:
    `WARNING: [youtube] No supported JavaScript runtime could be found. Only deno is enabled by default; to use another runtime add --js-runtimes RUNTIME[:PATH] to your command/config. YouTube extraction without a JS runtime has been deprecated, and some formats may be missing.`
  - With `--js-runtimes node` (Node is installed on this machine), **5 of 5** tries downloaded format `140` cleanly. Small sample size, so it is not yet bundled into this spec's scope — consider adding a decision to auto-pass `--js-runtimes` when `deno`/`node` is available on `PATH` (and/or adding a small retry/backoff on transient `403`s).
- Environment note measured on this machine (2026-12-21): default browser is `google-chrome.desktop`, Engine version is `2026.12.12`, and `python3-secretstorage` is currently **not** installed (`ModuleNotFoundError: No module named 'secretstorage'`).
- Existing prior design to borrow from (superseded when ADR 0003 removed it): `.scratch/browser-cookies-retry/spec.md` and git commits `da0f0ba`, `b203e46`, `bb56335`, and `b7c7c63`.
