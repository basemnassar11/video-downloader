# AGENTS.md

## Agent skills

### Issue tracker

Issues are tracked as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## GUI check

GUI change (any module in the `GUI` set of `test_core.py`): run `python3 tools/gui_smoke.py <png-dir>` before committing (~2 min, needs a display); while iterating, add `--only <name>` to run just `tools/smoke_<name>.py`. It drives every state of the real window and saves a PNG of each: use those PNGs as the screenshots for design work.

## Versioning

For any change to the app, bump `VERSION` in `core.py` and create a matching git tag (`v<VERSION>`).

## Releases

When asked for a release: one GitHub release per batch of work, tagged at the newest version, not one per tag. Build the `.deb` with `sh packaging/build-deb.sh` (needs the tag) and attach it: `gh release create v<VERSION> dist/video-downloader_<VERSION>_all.deb --latest --notes-file <notes>`. Model the notes on the previous release (`gh release view`): a one-line summary ending "Covers <first> to <last>.", then **New**, **Fixes**, **Under the hood**, and **Install** with the `apt install` line and dependencies.

## Guardrails

Staged files are capped at 5,000 tokens (`bytes / 4`) by `.githooks/pre-commit`; split files approaching the cap in a pure-move commit before adding feature changes.
