# AGENTS.md

## Agent skills

### Issue tracker

Issues are tracked as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Versioning

For any change to the app, bump `VERSION` in `core.py` and create a matching git tag (`v<VERSION>`).

## Guardrails

Staged files are capped at 5,000 tokens (`bytes / 4`) by `.githooks/pre-commit`; split files approaching the cap in a pure-move commit before adding feature changes.
