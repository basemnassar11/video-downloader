# Coding Standards

Judgement-call standards for code review (mechanical rules are enforced by `ruff` and `.githooks/pre-commit`).

## Architecture & Module Seams
- **Headless Core:** `core.py`, `formats.py`, and `fallback.py` stay stdlib-only and never import GTK/Adwaita (`gi`).
- **Narrow seams:** Pass a small context object or shared helper across module boundaries rather than multi-argument callback clumps.
- **No duplicated transport setup:** Reuse shared helpers for `User-Agent`, `Referer`, and `CookieJar` opener construction instead of repeating them across modules.
- **Packaging parity:** Any new top-level Python module imported by `app.py` or `core.py` must be installed in `packaging/build-deb.sh`.

## Vocabulary & Testing
- **Domain language:** Use the exact terms in `GLOSSARY.md` (`Page URL`, `Primary video`, `Format`, `Audio-only format`, `Engine`, `Fallback scan`).
- **Public-seam tests:** Test Core behavior through `core.analyse` and `core.download` against local HTTP fixtures in `test_fixtures.py`, not against private helpers.
- **Pure-move splits:** When splitting a file for the 5,000-token cap, keep the split in its own pure-move commit separate from feature changes.
