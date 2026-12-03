# 04: Make Chrome's sign-in readable: the .deb depends on python3-secretstorage

**What to build:** After installing the app with the .deb, a Browser sign-in with Chrome (or another Chromium-family browser) can decrypt all of the browser's cookies. The Engine runs under the system `python3` and needs the `secretstorage` module to fetch the browser's key from the GNOME keyring. Without it, about half of Chrome's cookies couldn't be decrypted (1206 of 2345, measured 2026-12-03).

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] The .deb's Depends includes `python3-secretstorage`, and the built package installs cleanly with apt
- [ ] Manual check: after install, the Engine reads Chrome cookies with no "could not be decrypted" count (scratch output file, deleted straight after; no network request)
- [ ] The packaging smoke checks pass
- [ ] `VERSION` is 1.5.2 and tagged `v1.5.2`
