# 03: browser_signin_failed: tell the user when their browser can't be read

**What to build:** When a Browser sign-in fails because the Engine couldn't read the browser itself (no cookies database or profile, a keyring or secretstorage error, an unreadable browser), the user sees "Couldn't use <Browser>'s sign-in." with the advice "Open <Browser>, sign in to the site, then try again.", and no button. A site that still wants sign-in after a working Browser sign-in keeps showing the plain sign-in error. A partial decryption warning is not an error.

**Blocked by:** 02 (Browser sign-in).

**Status:** ready-for-agent

- [ ] Recorded Engine lines for a missing cookies database and for a keyring or secretstorage failure become `browser_signin_failed`. They are matched before `login_required`, which also matches any line mentioning cookies
- [ ] A plain sign-in line still becomes `login_required`, and a partial-decryption WARNING alone causes no error
- [ ] The error page names the browser in both the message and the advice, and shows no button
- [ ] Offline Core tests cover the new mapping
- [ ] `VERSION` is 1.5.1 and tagged `v1.5.1`
