# 05: One main-loop handoff

**What to build:** The background module gains `on_main(fn, *args)`, which runs `fn` on the GLib main loop and always returns false to GLib, so a callback never runs twice. The background runner itself, the Surprise wiring and the Window use it for results, failures and progress updates. No other module calls GLib's idle handoff directly. Spec: `.scratch/architecture-deepening/spec.md`.

**Blocked by:** 04

**Status:** ready-for-agent

- [ ] `grep -n idle_add` finds only the background module
- [ ] A callback that returns a truthy value (for example `cond and widget.call()`) runs once
- [ ] The GUI smoke check passes; Engine setup progress, Download queue progress and "Checking video N of 5" still update
- [ ] All offline tests pass; every staged file is under the cap
- [ ] `VERSION = "1.6.5"`, tagged `v1.6.5`
