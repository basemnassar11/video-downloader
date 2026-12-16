# Spec: Show all formats keeps the curated Formats

Status: ready-for-agent
Issue: [Show all formats keeps the curated Formats](issue.md)

## Problem Statement

Turning on "Show all formats" on the details page replaces the curated Format list with the Engine's raw Formats. The curated list is what pairs separate video and audio streams into one Format, offers the best Audio-only Format, and adds the MP3 and M4A Audio-only conversion Formats. With the switch on, those MP3 and M4A rows disappear, video-only streams appear unpaired, and the pre-selected Format can become a silent 720p video-only stream on sites that deliver video and audio separately. A user who turns on the switch to inspect or choose a Format can therefore download a video with no sound without noticing.

The existing GUI smoke toggles the switch without checking the rows, and the hardening smoke only checks that an empty curated list can fall back to the raw list. The defect was found in code review and noted as the runner-up behind the Miss report.

## Solution

"Show all formats" shows the curated Formats first, in their current order, followed by the raw Engine Formats that are not already represented in the curated list. The curated list keeps its paired video+audio rows, its best Audio-only Format and its MP3/M4A Audio-only conversion Formats. Raw video-only and audio-only streams behind a paired row stay available as extra rows, so the switch still shows every Format.

The pre-selected Format always comes from the curated list by the usual rule (720p, else the nearest height below, else the lowest), so turning the switch on never pre-selects a silent video-only stream. Only when the curated list is empty does the default fall back to the expanded list, keeping Download enabled when raw Formats exist. The default list, the ten-minute Surprise pick rule and the rest of the details page are unchanged.

## User Stories

1. As a user, I want Show all formats to keep every Format from the normal list, so that turning it on never takes choices away.
2. As a user who wants only sound, I want the MP3 and M4A Audio-only conversion Formats to stay listed when Show all formats is on, so that I can still pick one.
3. As a user on a site that delivers video and audio separately, I want the paired video+audio Format to stay pre-selected when Show all formats is on, so that I do not accidentally download a silent video.
4. As a user, I want the curated Formats listed first in their current order, so that the familiar choices stay where they were.
5. As a user, I want the raw Engine Formats that are not already represented to appear after the curated ones, so that "Show all formats" really shows all the Formats.
6. As a user who wants a specific raw stream, I want the raw video-only and audio-only streams behind a paired row to stay selectable, so that I can choose one when I need it.
7. As a user, I want no duplicate row for a raw Format already represented by a curated row, so that the list is not cluttered with the same choice twice.
8. As a user, I want the MP3 and M4A conversion rows to remain distinct even though they share the source audio Format's id, so that both conversions stay available.
9. As a user, I want turning Show all formats off to restore exactly the normal curated list, so that normal use is unchanged.
10. As a user, I want the 720p-or-nearest rule to pick the pre-selected Format with Show all formats on, so that the default quality stays predictable.
11. As a user whose video has curated Formats, I want Show all formats never to pre-select a video-only Format when a paired Format is available at that height, so that Download has sound by default.
12. As a user whose video has no curated Formats but has raw Engine Formats, I want Show all formats to list the raw Formats and enable Download, so that I can still save the video.
13. As a user whose video has neither curated nor raw Formats, I want Download to stay disabled, so that I cannot start an empty download.
14. As a user, I want toggling Show all formats to reset the selection to the default like it does today, so that each view starts from the same predictable choice.
15. As a user, I want the Format titles and subtitles in Show all formats to show the real container, resolution, codecs, bitrate and size as before, so that I can compare rows.
16. As a user, I want every Show all formats row to remain a radio choice in the same Format group, so that only one Format is selected at a time.
17. As a keyboard user, I want the Show all formats rows to remain reachable and labelled as they are now, so that the expanded list works without a mouse.
18. As a screen-reader user, I want each row to expose the same plain Format title and subtitle as the curated list, so that the extra rows are understandable.
19. As a user, I want the switch, the Format group and the rest of the details page to look and behave unchanged, so that this fix has no visual surprises.
20. As a user, I want the longer expanded list to stay in the same scrollable details page, so that navigating it needs no new steps.
21. As a user, I want the Download button to use the selected Format from the expanded list exactly as it does from the curated list, so that choosing a raw extra still downloads what I chose.
22. As a user, I want selecting an MP3 or M4A conversion row with Show all formats on to still download that conversion, so that the kept rows are not display-only.
23. As a maintainer, I want Core's list of raw Engine Formats to keep its current meaning, so that other callers and tests are unaffected.
24. As a maintainer, I want the fix only in the window's Format-list building, so that there is no new seam or data model.
25. As a user, I want no new dependency, network call, permission or settings entry, so that the app stays lightweight and private.
26. As a user, I want the default Format list and the ten-minute Surprise pick rules untouched, so that this change cannot affect Surprise me.
27. As a user, I want a check that opens the multi-resolution DASH fixture and exercises Show all formats, so that the missing conversions and silent default cannot return.

## Implementation Decisions

- **Presentation-only fix.** The window's Format-list builder (`Window.fill_formats`) builds the expanded list and chooses the default. Core is unchanged: `PrimaryVideo.all_formats` stays the raw Engine Formats and `PrimaryVideo.formats` stays the curated list.
- **Expanded list shape.** With Show all formats on, the shown list is the curated Formats unchanged in their existing order, followed by every raw Format from `PrimaryVideo.all_formats` whose `Format.id` is not present among the curated rows, in the raw list's existing order.
- **Dedupe only raw extras.** Curated rows are never filtered or deduplicated. The MP3 and M4A conversion rows share the source audio Format's id, so filtering is applied only when deciding whether a raw extra is already represented by some curated row.
- **Raw paired streams stay visible.** A raw video-only stream of a height that is paired in the curated list has its own id (the paired row's id is combined), so it remains as an extra row under Show all formats. Raw audio-only streams already represented by the curated best Audio-only row are not duplicated.
- **Default selection.** When the curated list is non-empty, the pre-selected Format is always `formats.default_format(video.formats)` (720p, else nearest below, else lowest), whether Show all formats is on or off. When the curated list is empty and the expanded list is non-empty, the default comes from `default_format` over the expanded list. When both are empty, no Format is selected and Download stays disabled.
- **Toggle behaviour unchanged.** Every toggle rebuilds the rows and resets the selection to the default, as it does today.
- **No Format curation change.** Pairing, best Audio-only selection, conversion codecs (MP3/M4A only) and the default height policy are untouched.
- **No UI copy or design change.** The switch, row widget, radio grouping, titles, subtitles and details-page layout stay as they are.
- **No new glossary term and no ADR.** "Format" and "Audio-only format" already cover the vocabulary; the change is easy to reverse.
- **Versioning.** Patch bump of `VERSION` from 1.11.0 to 1.11.1 with matching tag `v1.11.1` at implementation, per `AGENTS.md`.
- **Regression check location.** A new `smoke_formats` smoke-flow module wired into the existing GUI smoke runner replaces the existing unasserted Show all toggle and is runnable with `--only formats`.

## Testing Decisions

- **What makes a good test:** it drives the real window and checks what the user sees and what Download would queue — the visible rows, their order/titles and the selected Format — not private flags or internal helpers.
- **One seam:** the existing GUI smoke runner, with a new `smoke_formats` flow wired into the full run and available through `--only formats`. No new offline seam and no Core test changes are needed because Core is unchanged.
- **Scenarios in the smoke flow:**
  1. Open the multi-resolution DASH fixture with Find video and check the curated 720p paired Format is pre-selected and the curated rows include the MP3 and M4A Audio-only conversion rows.
  2. Turn Show all formats on and check the MP3 and M4A conversion rows are still listed, the raw extra rows appear after the curated ones (more rows than the curated list, including raw streams not in it), no raw row duplicates a curated `id`, and the selected Format is still the curated 720p paired row with audio rather than a raw video-only stream.
  3. Select an MP3 conversion row with Show all formats on and check it becomes the chosen Format, so the kept conversion rows are selectable.
  4. Turn Show all formats off and check the curated list returns with the curated 720p paired default selected again.
  5. Keep the existing hardening check that a video with an empty curated list but raw Formats present enables Download when Show all formats is turned on, with a default selected from the expanded list.
- **Prior art:** the existing Find video smoke flow, the hardening smoke's Show all sensitivity check and the multi-resolution DASH fixture.
- **Validation:** the offline suite must pass unchanged; run the full GUI smoke check before committing, per `AGENTS.md`.

## Out of Scope

- Preserving the user's chosen Format across a Show all formats toggle; the current reset-to-default behaviour stays.
- Changing Format curation, pairing rules, the best Audio-only selection, the 720p default rule or the MP3/M4A conversion codecs.
- Adding OPUS, FLAC or WAV conversion Formats.
- Changing the meaning or contents of `PrimaryVideo.all_formats` in Core.
- Sorting the raw extras by anything other than their existing Engine order.
- UI copy, layout, styling or widget changes.
- Any change to Surprise me, the Surprise pick minimum, the Download queue or the Save folder.
- The other runner-up features from the scout shortlist (thumbnail request context, Surprise repeat avoidance, notification Open, metadata embedding).
- A new dependency, settings key, network call or permission.

## Further Notes

- Decisions come from the grilling session of 2026-12-16, recorded in the issue's Comments; all recommendations were accepted.
- The defect was found in code review and recorded as the runner-up in `.scratch/surprise-miss-report/issue.md`.
- The window module is the closest file to the staged-file token cap (~4,100 tokens). Keep the change within existing headroom, or make room with a pure-move commit first if it approaches the cap.
- No new glossary term and no ADR: the change is easy to reverse and uses existing vocabulary.
