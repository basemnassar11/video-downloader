# 01: Clipboard watch

**What to build:** A checkable "Watch clipboard" item in the header menu, off by default and remembered in the same settings file (`clipboard_watch`). When it is on and the window becomes active, the app reads the clipboard with GTK's API (no polling, no new dependency). If it holds a new http(s) link that passes Core's existing URL check, an "Analyse this video?" Clipboard prompt (an `Adw.Banner` showing the link) appears, on the paste screen only. "Analyse" fills the URL field and starts the normal analysis; the close button dismisses it. A link that was prompted, dismissed or analysed, or that was already in the clipboard when the setting was turned on, never prompts again this session. Nothing is fetched before the user accepts, and clipboard contents are never written to disk. On Wayland, the prompt appears when the user returns to the app. See the clipboard-watch spec.

**Blocked by:** surprise-pick 01 (Surprise me), for release order (1.3.0 follows 1.2.0) and the menu-toggle pattern from parallel-downloads 05.

**Status:** ready-for-agent

- [ ] GUI smoke check: with the setting on, an http link on the clipboard plus an active-state change reveals the banner showing the link
- [ ] GUI smoke check: after dismissing, focusing again does not reveal it; a new link does
- [ ] GUI smoke check: "Analyse" fills the field and reaches the analysing or details page
- [ ] GUI smoke check: plain text, or the setting off, reveals nothing
- [ ] The prompt never appears on the details or analysing pages; it appears once the user is back on the paste screen if the link is still new
- [ ] An empty or unreadable clipboard, or one holding an image, is ignored with no error
- [ ] Turning the setting off hides any visible prompt
- [ ] VERSION bumped to 1.3.0 with a matching `v1.3.0` tag
