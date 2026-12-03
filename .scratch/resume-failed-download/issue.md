# Retry a failed download from where it stopped

Status: ready-for-agent

## Problem

When a Queued download fails partway (a network drop, a full disk, the Engine erroring mid-stream), everything already downloaded is thrown away. `core.download` writes into a hidden temporary folder inside the Save folder (`tempfile.mkdtemp(prefix=".vdl-", dir=folder)`, `core.py:150`) and deletes it in a `finally` whatever the outcome (`shutil.rmtree(tmp, ignore_errors=True)`, `core.py:191`). Retry on the failed row then starts a brand-new download from zero (`downloads_page.py:33`, which calls `win.enqueue(video, fmt, folder)` again).

This costs the most on exactly the videos the app is built around: every Surprise pick is at least ten minutes long (ADR 0003, `SURPRISE_MIN_DURATION`), and the sites probed in ticket 08 serve 30–55 minute videos (`.scratch/architecture-deepening/issues/08-probe-unknown-duration.md:5`). A failure at 90% of a large file means downloading all of it again. A `network` failure (`engine.py:70`) is the case where trying again usually works.

The Engine already resumes: yt-dlp continues a `.part` file in the same output folder by default (`--continue`). The app just deletes the `.part` before Retry can use it.

## Proposal

When a Queued download fails, keep its temporary folder and its partial files. Retry on that row reuses the same folder, so the Engine continues from the bytes it already has instead of starting over. A cancelled download, a finished one, and a failed one the user clears with Clear finished all remove their temporary folder as today, and so does quitting the app. Nothing new on screen: Retry just finishes sooner. Product principle 4 (failures offer the next step) gets a Retry that is worth pressing.

## First slice

Core: `download` takes an optional temporary folder to reuse and leaves it in place when it raises anything other than `cancelled`. The caller holds the folder on the Queued download, passes it again on Retry, and removes it on Clear finished, Cancel and window close. Offline test: a fake Engine run that fails once leaves the `.part` in place, and a second run with the same folder sees it. Patch bump and tag, per `AGENTS.md`.

## Evidence

- `core.py:150`: per-download temporary folder inside the Save folder
- `core.py:191`: `shutil.rmtree(tmp, ignore_errors=True)` in `finally`, on success and on failure alike
- `downloads_page.py:33`: Retry enqueues a fresh download of the same video, Format and Save folder
- `engine.py:62-73`: `network` and `save_failed` categories, both of which can strike mid-download
- `docs/adr/0003-surprise-me-is-the-only-flow.md`: Surprise picks are always 10 minutes or more
- `.scratch/architecture-deepening/issues/08-probe-unknown-duration.md:5`: real Surprise picks run 30–55 minutes
- yt-dlp `--continue` (default on): resumes partially downloaded files

## Considered and set aside

- Notify when a Queued download finishes while the window is unfocused (`Gio.Notification`; Parabolic has GNOME completion notifications): good fit and size S, but a convenience rather than lost work. Runner-up.
- Fewer Misses from search and date-archive Candidate pages (`discovery.py:46` ponytail, ticket 08 diagnosis: about 40 of 64 site-c candidates are search pages): its own ponytail trigger ("if those wasted tries start to matter") hasn't been reported yet since 1.6.9's duration probe.
- Check for a newer Engine at launch and offer Update engine: avoids `engine_outdated` before it happens, but adds a network call on every launch; the error page's Update engine already covers it.
- Subtitles (Parabolic, Unrud): comparable-tool evidence only, set aside twice before; new Format/UI surface.
- Download speed limit (Parabolic): no evidence of need in this repo.

## Comments

### Grilling decisions (2026-12-03)

1. **Which failures:** every failure except a cancel keeps the partial files (network, save_failed, engine_error, any other).
2. **Cancel:** removes them, as today. Cancel never becomes Pause (pause/resume stays out of scope, `.scratch/parallel-downloads/spec.md`).
3. **Lifetime:** this session only. Clear finished and quitting remove a failed download's temporary folder. No sweep of leftover `.vdl-*` folders at launch.
4. **Retry:** runs the same Queued download again in its own row, continuing where it stopped; no second row, so Retry can't run twice on the same partial files. `GLOSSARY.md` (Queued download) updated.
5. **Queue order:** the retried download joins the back of the queue; its row stays where it is and shows "Waiting" until it runs.
6. **No ADR:** easy to reverse. Version 1.7.0, tag `v1.7.0`.

Spec: [spec.md](spec.md).

