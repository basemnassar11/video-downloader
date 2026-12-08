# Fewer Misses from search and date-archive Candidate pages

Status: needs-info

## Problem

Some links count as Candidate pages without being video pages, so each one uses up a Surprise try as a Miss. `discovery.py:46` notes that date archives (`/2024/...`) pass the numeric-id rule. The ticket 08 diagnosis found only about 24 of site-c's 64 Candidate pages were real videos; the rest were `/video/<search words>` search pages (`.scratch/architecture-deepening/issues/08-probe-unknown-duration.md:8`).

## Proposal

Not yet specified. The `ponytail:` upgrade path ("rank video-word links first") would not help on site-c: its search pages carry the video word themselves, so they would rank above its real numeric-id videos. Filtering them needs per-site rules, which `.scratch/surprise-pick/spec.md` rules out.

## Needed before triage

A real Surprise search that ends in "Couldn't find" or runs out of tries on a site since 1.6.9 (duration probe), with the site and the Candidate pages it tried.

## Evidence

- `discovery.py:46`: the ponytail ceiling
- `.scratch/architecture-deepening/issues/08-probe-unknown-duration.md:8`: about 24 of 64 real videos on site-c

## Comments

### Grilling decisions (2026-12-03)

Deferred until a Surprise search fails in real use.

### Unblocked (2026-12-08, 1.11.0)

The failed-search error page now lists the site and the Candidate pages a Surprise search tried, with a short reason for each (`.scratch/surprise-miss-report/spec.md`). What this issue needs is now a screenshot of that list from a real search that ends in "Couldn't find", rather than guesswork: the reasons separate "no video" search and archive pages from real videos that were too short.
