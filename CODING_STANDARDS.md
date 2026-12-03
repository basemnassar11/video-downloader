# Coding Standards

Judgement-call standards for code review (mechanical rules are enforced by `ruff` and `.githooks/pre-commit`).

## Architecture & Module Seams
- **Headless Core:** `core.py`, `engine.py`, `formats.py`, and `fallback.py` stay stdlib-only and never import GTK/Adwaita (`gi`).
- **Narrow seams:** Pass a small context object or shared helper across module boundaries rather than multi-argument callback clumps.
- **No duplicated transport setup:** Reuse shared helpers for `User-Agent`, `Referer`, and `CookieJar` opener construction instead of repeating them across modules.

## Vocabulary & Testing
- **Domain language:** Use the exact terms in `GLOSSARY.md`.
- **Public-seam tests:** Test Core behavior through `core.analyse` and `core.download` against local HTTP fixtures in `test_fixtures.py`, not against private helpers.
- **Negative checks leave a trace:** a test or smoke check that something did *not* happen ("not retried", "no button") uses a fake that records the forbidden action, so the check fails when the guard is removed.
- **Pure-move splits:** When splitting a file for the 5,000-token cap, keep the split in its own pure-move commit separate from feature changes.
