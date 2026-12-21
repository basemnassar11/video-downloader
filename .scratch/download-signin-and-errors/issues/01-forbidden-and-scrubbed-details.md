# 01: Split `HTTP Error 403` into `forbidden` with scrubbed plain error details

**What to build:** Stop misreporting `HTTP Error 403` as a private/sign-in-only video, and surface a short, plain-language reason wherever a `login_required` or `forbidden` error is shown — including the entry page's one-line **Downloads** summary row and the **Surprise me** Miss report.

**Blocked by:** None (can start immediately).

**Status:** done

- [ ] An Engine error line with `HTTP Error 403` (and no sign-in, bot-check, or authentication wording on the same line) classifies as `forbidden` with message `"The site blocked this download."`, static remedy `"update_engine"`, and advice `"Update the engine, then try again."`.
- [ ] `HTTP Error 401`, sign-in, log-in, cookies, private video, members-only, bot-check, and authentication lines still classify as `login_required` with message `"This video needs you to sign in, or is private."`, no static remedy, and advice `"Only public videos can be downloaded."`.
- [ ] Both `forbidden` and `login_required` carry a short, scrubbed plain-language `detail` (for example, `"HTTP Error 403: Forbidden"`, `"HTTP Error 401: Unauthorized"`, `"YouTube asked to confirm you're not a bot"`, `"This video is private"`, `"Members-only video"`, `"Age-restricted video"`).
- [ ] URLs, credentials, cookie values, and `--cookies` / `--cookies-from-browser` CLI hints never appear in `detail`; if nothing clean remains, `detail` is empty.
- [ ] **Find video** still runs the **Fallback scan** when the Engine raises `forbidden`, and still reports `forbidden` if the **Fallback scan** finds no video.
- [ ] **Surprise me** Miss reports label `forbidden` accurately (for example, `"access blocked"`) instead of `"sign-in needed"`.
- [ ] The error page and **Queued download** rows show `Update engine` for `forbidden` (with `Retry` also available on failed **Queued download** rows).
- [ ] Entry-page recent **Downloads** summary rows display `<message> — <detail>` (single line, ellipsized) when a failed error has a non-empty `detail`, and `<message>` alone otherwise; non-failed rows keep their existing single-line subtitle.
- [ ] Offline error-table, Core, and Miss-report tests cover the new classification, fallback precedence, scrubbing, and summary formatting; existing `forbidden`-expects-`login_required` assertions (including the find-video GUI smoke check) are updated to expect `forbidden`.
