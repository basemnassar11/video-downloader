# 01: Move error page behaviour into the pages module (pure move)

**What to build:** No user-visible change. How the error page is filled in from an error, which error categories get a button, and what the button does all move out of the GUI window module into the GUI pages module. This is a pure move, done so the window module has room under the pre-commit size cap for the Browser sign-in button. Following the earlier pure-move commit, there is no version bump. Start only after the user's uncommitted window, pages and smoke-check work is committed, so the move doesn't get mixed up with it.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Every error page looks and behaves exactly as before: same titles, descriptions, button labels and button actions, and Back still returns to the paste screen
- [ ] The commit only moves code, with no behaviour change, and every staged file stays under the pre-commit cap
- [ ] The offline tests and the GUI smoke check pass, and the smoke check's error-page PNGs match those taken before the move
