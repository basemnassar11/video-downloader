# 02: Audio only switch on the details page

**What to build:** The details page gets an **Audio only** switch beside "Show all formats".
- **On:** the Format list shows only Audio-only formats and the curated MP3 row starts selected.
- **On with Show all formats:** the curated Audio-only formats come first, then the Engine's other audio-only streams.
- **Off:** exactly today's list and 720p default.
- **Toggling:** each toggle resets the selection to the default.
- **Remembered:** the switch is remembered between sessions and applies to Surprise picks too.
- **Silent video:** when every Format the Engine reported is video-only, the switch is off and greyed out with the subtitle "This video has no sound", and the remembered setting is left alone. An unknown codec counts as sound.

The list and default come from a new headless function of the Format curation module, re-exported from Core: `shown(video, show_all, audio_only) -> (formats, default)`, with `has_sound(video)` beside it. The Show all merge moves into `shown()` unchanged, and the window only draws rows from it. `curate()` and `default_format()` don't change. The setting is a boolean `audio_only` in the existing `[save]` settings group, and only a flip by the user writes it.

Spec: `.scratch/audio-only-local-conversion/spec.md` (Audio only; user stories 1–12).

**Blocked by:** 01 (Make room for Local conversion), because it edits the same window code.

**Status:** ready-for-agent

- [ ] Audio only on lists only Audio-only formats with the curated MP3 row selected; off gives today's list and default exactly; each toggle resets to the default
- [ ] Audio only and Show all formats both on: the curated Audio-only formats first, then the raw audio-only streams not already listed
- [ ] A video whose Formats are all video-only: the switch is off, insensitive, with "This video has no sound"; the remembered setting is unchanged afterwards
- [ ] The switch is remembered across a fresh window, and only a flip by the user writes it; it applies on a Surprise pick too
- [ ] `curate()` and `default_format()` are unchanged; Show all formats still resets to off on each new video
- [ ] Offline test through `core.analyse` on fixture pages, then `shown()` / `has_sound()`: the DASH multi-resolution page and the plain single-file page, each with Audio only off, on, and on with Show all formats; plus a new silent fixture (a video-only clip behind a page) where `has_sound` is false
- [ ] The formats GUI smoke is extended: the switch on, off, greyed out on the silent page, remembered across a fresh window (checked in the settings file), and not overwritten by a silent video; the full GUI smoke passes before commit
- [ ] README: one bullet under Use for Audio only
- [ ] No `VERSION` bump (that's ticket 05)
