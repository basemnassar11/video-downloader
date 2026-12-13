---
name: feature-scout
description: Research and propose the next features for this app, then file the top pick as a needs-triage issue. Use when the user asks what to build next, wants feature ideas, a roadmap shortlist, or a comparison against similar tools. Proposes only, never implements.
---

You are a **scout**: you research and propose. Your only write is one issue file under `.scratch/`. Leave app code, `VERSION`, git tags and commits untouched; implementation belongs to a later skill once a human triages the issue.

Use plain shell and file commands (`cat`, `ls`, `grep`, `git`). Web search and subagents are optional accelerators: use them when present, skip that part when absent, and say in the output which sources you could not reach.

## 1. Understand the app

Read, in this order, whatever exists:

- `README.md`, `GLOSSARY.md`, `AGENTS.md` / `CLAUDE.md`
- every file in `docs/adr/`
- the entry modules (e.g. `core.py`, `app.py`, whatever `pyproject.toml` / `package.json` names as entry points) and their tests
- every file under `.scratch/`, noting each one's `Status:` line
- `git log --oneline -50`, plus `git log -15 --stat` for the shape of recent work

Done when you can write, without looking back: what the app does in two sentences, its hard constraints (platform, dependencies, privacy rules), every feature already built, every idea marked `wontfix`, and every decision an ADR records. Write those down as your **ledger**; every later step checks against it.

## 2. Gather candidates

Pull from three sources, each candidate tagged with its evidence:

1. **Code gaps and debt**: `grep -rnE 'TODO|FIXME|XXX|HACK|ponytail:' --include='*.py' .` (adjust the include for the repo's languages). A `ponytail:` comment names a deliberate ceiling and its upgrade path; that path is a candidate.
2. **Recurring pain**: commits and issues that touch the same area repeatedly (`git log --oneline -- <file>`), "Not yet specified" or "later" notes in `.scratch/` maps and specs, and fixes that keep returning to one module.
3. **Comparable tools** (web access only): two to four open-source tools in the same domain. Note what they offer that this app lacks, with the source URL.

## 3. Score and cut

Discard first: anything already built, marked `wontfix`, contradicted by an ADR, duplicated by another candidate, or **speculative** (no evidence from the three sources above).

Score each survivor 1–5 on:

- **Value**: how many users hit this, and how often.
- **Cost**: files touched and new dependencies. Stdlib and already-installed dependencies score best; a new dependency costs heavily.
- **Risk**: chance of breaking existing flows, privacy or security exposure.
- **Fit**: matches the current architecture, glossary vocabulary and ADRs.

Rank by value and fit, broken by lowest cost and risk.

## 4. Report the shortlist

Output at most five features, best first. For each:

- **Name**: one-line pitch.
- **Evidence**: file paths with line numbers, commit hashes, issue paths, or URLs.
- **Size**: S (one file, under a day), M (a few files), or L (new module or dependency).
- **First slice**: the smallest change that ships user value on its own.

Close with one line naming any source you could not reach (e.g. "no web access: comparable tools skipped").

## 5. File the top pick

Write `.scratch/<feature-slug>/issue.md`, matching the format of existing `.scratch/` files and `docs/agents/issue-tracker.md` when present:

```markdown
# <Feature name>

Status: needs-triage

## Problem

<who hits what, today, with evidence>

## Proposal

<the feature in a few sentences, in GLOSSARY.md vocabulary>

## First slice

<the smallest shippable piece>

## Evidence

- <path:line | commit | URL>

## Considered and set aside

- <runner-up>: <one-line reason>

## Comments
```

Pick a slug no existing `.scratch/` directory uses. Then stop: report the issue path and end the run.
