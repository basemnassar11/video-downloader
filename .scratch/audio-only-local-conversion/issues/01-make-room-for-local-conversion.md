# 01: Make room for Local conversion (pure move)

**What to build:** Nothing changes for the user. This ticket only moves code, so the Audio only and Local conversion tickets can land without pushing the main window module past the 5,000-token pre-commit cap:
- The paste screen's builder (the link entry, Find video, Surprise me and the entry page's Downloads list) moves out of the main window module into the page builders.
- A Downloads row is built from a title and a quality line instead of a Primary video and a Format. The download path passes the video's title and the Format's description title, so every row looks exactly as before.

Land it as its own pure-move commit, separate from any feature change, as `CODING_STANDARDS.md` requires. Spec: `.scratch/audio-only-local-conversion/spec.md` (Implementation Decisions, "Prefactor first").

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] The paste screen is built by the page builders; the main window module only calls it, and keeps the window attributes the rest of the app and the smokes use (entry, entry page, the buttons' behaviour)
- [ ] A Downloads row takes a title and a quality line; every row, the entry page's Downloads list and the notifications show the same text as before
- [ ] No behaviour, copy or layout change: the offline suite passes, and the full GUI smoke passes with PNGs matching the previous run
- [ ] One pure-move commit; no `VERSION` bump or tag
