# 02: Restore Browser sign-in detection, Engine/Core propagation, and error-page action

**What to build:** Bring back explicit, per-video **Browser sign-in** across docs, packaging, Engine, Core, and the error page so a user who hits `login_required` during **Find video** can retry that single **Page URL** using their desktop browser's sign-in and carry it through the details page, **Queued download**, and `Retry`.

**Blocked by:** 01: Split `HTTP Error 403` into `forbidden` with scrubbed plain error details.

**Status:** done

- [ ] **Browser sign-in** is restored in the project glossary (without adding implementation error category names), ADR `0006` records reopening **Browser sign-in** alongside **Find video** while keeping **Clipboard watch** removed, and ADR `0005` carries a one-line superseding note.
- [ ] The `.deb` package depends on `python3-secretstorage` so Chrome and Chromium keyring-encrypted cookies can be decrypted.
- [ ] Headless browser detection (`signin_browser()` and `BROWSER_NAMES`, re-exported from Core) reads `VDL_BROWSER` first, else `xdg-settings get default-web-browser` mapped to `firefox`, `chrome`, `chromium`, or `brave`, and returns `None` for unknown browsers or missing `xdg-settings` (stdlib-only, no GTK).
- [ ] `RequestContext` carries an optional `browser` field; Engine calls pass `--cookies-from-browser <browser>` if and only if `context.browser` is set.
- [ ] `analyse` accepts an optional `browser` argument and attaches it to the resulting **Primary video**'s request context so `download` and its `Retry` inherit it; the **Fallback scan** and **Surprise me** never receive `browser`, and nothing is saved to settings or reused for the next **Page URL**.
- [ ] Browser-read failures (missing cookies database, locked keyring / `secretstorage` error, unreadable browser cookies) classify as `browser_signin_failed` (`"Couldn't use <Browser>'s sign-in."` / `"Open <Browser>, sign in to the site, then try again."`, no static remedy) **only** when `context.browser` was requested; anonymous runs never produce `browser_signin_failed`, and partial decryption warnings are not errors.
- [ ] On the `login_required` error page, `"Try with <Browser> sign-in"` is shown only when a supported browser is detected and the failed attempt did not already use **Browser sign-in**; pressing it re-analyses the same **Page URL** with that browser while keeping `Cancel` and `Escape` working.
- [ ] On the `browser_signin_failed` error page, only the message, advice, and `Back` appear (no **Browser sign-in** or retry button).
- [ ] Dedicated offline tests (keeping the main Core test module comfortably under the 5,000-token pre-commit cap) verify `signin_browser()`, `--cookies-from-browser` propagation/absence, **Fallback scan** exclusion, and the `context.browser` guard on `browser_signin_failed`.
- [ ] GUI smoke checks verify the error page with a detected browser, with no browser, after a second `login_required` (button hidden), and on `browser_signin_failed` (advice-only).
