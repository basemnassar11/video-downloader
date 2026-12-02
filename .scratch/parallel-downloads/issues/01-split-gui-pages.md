# 01: Move page building out of the GUI module (pure move)

**What to build:** Prefactor only, with no behaviour change. Move the code that builds the setup, details and error pages out of the GUI module into a new GUI pages module, so the queue, Surprise and Clipboard work can be added without pushing any staged file past the 5,000-token pre-commit cap. The app looks and behaves exactly as before. It is a pure-move commit, so there is no version bump.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Every page shows the same widgets and the same behaviour as before (the GUI smoke script passes unchanged)
- [ ] The commit only moves code: no logic changes mixed in
- [ ] Every staged file is under the pre-commit cap, and the GUI module has clear headroom for the coming features
- [ ] Core still imports no GTK (the architecture test passes)
