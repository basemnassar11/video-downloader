# 01: Show all formats keeps the curated Formats

**What to build:** Turning on Show all formats lists the curated Formats first in their current order (paired video+audio rows, best Audio-only Format, MP3/M4A Audio-only conversion Formats), followed by every raw Engine Format whose `Format.id` is not already represented among the curated rows, in the raw list's existing order. Curated rows are never filtered or deduplicated, even though the MP3/M4A conversion rows share the source audio Format's id; raw video-only streams of paired heights stay visible, and raw rows already represented by a curated id do not duplicate. The pre-selected Format always comes from the curated list by the usual rule (720p, else nearest below, else lowest), so separate-stream pages keep the paired video+audio row selected instead of a silent video-only stream; only when the curated list is empty does the default fall back to the expanded list, and when both are empty Download stays disabled. Turning the switch off restores the curated list, and each toggle resets the selection to the default as before. A new `smoke_formats` GUI smoke flow replaces the existing bare Show all toggle, is wired into the GUI smoke runner and runs with `--only formats`. Core is unchanged. Spec: `.scratch/show-all-formats/spec.md`.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Show all formats on keeps every curated Format including the MP3 and M4A Audio-only conversion rows, then adds raw Engine Formats whose id is not already in the curated list, in their existing order
- [x] Curated rows are never filtered or deduplicated; raw video-only streams of paired heights stay visible; raw rows already represented by a curated id do not duplicate
- [x] With Show all formats on, the pre-selected Format comes from the curated list (720p, else nearest below, else lowest) and is the paired video+audio row on separate-stream pages, never a silent video-only stream
- [x] With curated Formats empty and raw Formats present, Show all formats lists them and enables Download with a default selected; with both empty, Download stays disabled
- [x] Turning Show all formats off restores the curated list; each toggle resets the selection to the default as before
- [x] Selecting a kept MP3/M4A conversion row or a raw extra row with Show all formats on makes it the chosen Format, so kept rows are not display-only
- [x] New `smoke_formats` GUI smoke flow replaces the existing bare Show all toggle, is wired into the GUI smoke runner and runs with `--only formats`; it checks the multi-resolution DASH fixture with Show all on and off, kept conversion rows, raw extra rows, the paired 720p default and selecting an MP3 conversion row; the existing empty-curated hardening case still passes
- [x] Core is unchanged: `PrimaryVideo.all_formats` stays the raw Engine Formats; no new glossary term, ADR, dependency, settings key or UI copy change
- [x] Offline test suite passes; full GUI smoke check passes before commit
- [x] `VERSION` bumped to 1.11.1, tagged `v1.11.1`
