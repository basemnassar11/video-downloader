# 02: Browser sign-in: retry a sign-in video with the browser's sign-in

**What to build:** When the Engine reports a sign-in error (`login_required`), the error page shows "Try with <Browser> sign-in", naming the user's browser. The browser is `VDL_BROWSER`, else the desktop's default browser. Pressing it analyses the same Page URL again with the Engine reading that browser's sign-in, and the user carries on to the details page as usual. The resulting Queued download, and its Retry, use the same Browser sign-in. The next Page URL starts without it, and nothing is saved between launches. If no supported browser is found, or the failed analysis was already a Browser sign-in, the page shows the advice with no button. The Fallback scan, Surprise me and Clipboard watch never use it. See `.scratch/browser-cookies-retry/spec.md` and ADR 0002.

**Blocked by:** 01 (Move error page behaviour into the pages module).

**Status:** ready-for-agent

- [ ] Core can name the browser to use (Engine name or none): from `VDL_BROWSER`, else the desktop default browser, else none. Unknown browsers give none
- [ ] An analysis with a browser passes `--cookies-from-browser <browser>` to the Engine. The same Primary video's download and Retry pass it too, and an analysis without a browser never does
- [ ] Fallback scan Engine calls never carry the browser
- [ ] The `login_required` error page shows "Try with <Browser> sign-in" when a browser is found. It is hidden when none is found and after a failed Browser sign-in
- [ ] The fake Engine fixture records its arguments. New offline Core tests (in their own test file) cover the cases above, including `VDL_BROWSER` and a stub desktop-default lookup
- [ ] New GUI smoke cases (in their own file, since the main smoke check is near the size cap) drive the forbidden test page: the button appears with `VDL_BROWSER=chrome`, is absent with no browser, and is absent after a second sign-in error
- [ ] `VERSION` is 1.5.0 and tagged `v1.5.0`
