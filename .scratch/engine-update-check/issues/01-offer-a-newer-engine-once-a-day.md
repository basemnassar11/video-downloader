# 01: Offer a newer Engine once a day

**What to build:** Once a day, when the app opens, it checks in the background whether a newer Engine has been released. If one has, a toast says "A newer engine is available" with an Update button that runs the existing Update engine. Nothing installs on its own; a failed check shows nothing and doesn't count as the day's check; there is no check on the launch that just downloaded the Engine, none when the local Engine is the same or newer, and no toast while an Engine update is already under way. Spec: `.scratch/engine-update-check/spec.md`.

**Blocked by:** `.scratch/resume-failed-download/issues/01` (Make room under the staged-file cap), for the settings module. Lands after `.scratch/download-done-notification/issues/01` so versions stay in order (1.7 → 1.8 → 1.9); if built alongside it, rebase onto it before tagging.

**Status:** ready-for-agent

- [ ] First, confirm against the live site that GitHub's latest-release link for the Engine still redirects to a version tag URL; if it doesn't, stop and record what it does in this ticket's Comments
- [ ] The Engine module (stdlib only) answers "is there a newer Engine?" with the newer version or nothing; any failure gives nothing and never raises to the window
- [ ] Versions compare as dotted numbers (`YYYY.MM.DD`, optionally `.N`): only a greater release version counts
- [ ] The window runs the check after setup, at most once a day, never on a first-run launch, without blocking Find video or Surprise me; the check time is stored in the existing settings file only when the server answered
- [ ] When newer and no Engine update is running, the toast appears with Update, which starts the same Update engine as the menu
- [ ] Offline tests, against the local fixture server standing in for the redirect and a fake local Engine printing a version: older → newer version; same, newer, `.N` → nothing; server error, missing Engine, unreachable host → nothing
- [ ] Smoke check: a faked newer version shows the toast; a check time of today in the isolated settings means no check; a first-run launch means no check
- [ ] All offline tests and the GUI smoke check pass; every staged file is under the cap
- [ ] `VERSION = "1.9.0"`, tagged `v1.9.0`
