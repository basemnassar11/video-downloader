# Spec: Surprise me as the only flow, 10-minute picks, 720p default, title filenames

Status: done
Version: 1.6.0 (tag `v1.6.0`)

## Problem Statement

The app has several ways in: paste a link and Find video, press Enter, accept the Clipboard prompt, retry with a Browser sign-in, or Surprise me. The user only wants one: paste a Page URL and be offered a random video from that site. Three things get in the way today:

- Surprise me happily offers short clips, which the user never wants.
- The details page pre-selects the best Format, which is often a huge 1080p/4K file when 720p is what the user picks every time.
- The saved file is often named "videoplayback.mp4" or after a bare stream file name, because the Engine names it from the media URL rather than from the title the app shows. This mostly affects videos found by the Fallback scan.

## Solution

- **One flow.** The paste screen has a link field and one suggested button, **Surprise me**. Enter runs it too. Find video, Clipboard watch and Browser sign-in are gone. A Surprise pick is still shown on the details page with Download and Skip, and the app never downloads on its own.
- **10 minutes or longer.** A Surprise pick is always at least 10 minutes long. A Candidate page whose Primary video is shorter, or whose length is unknown, is passed over: it uses up one of the tries and the search moves to the next random Candidate page. When nothing qualifies, the user sees the "couldn't find" or "no more videos" error, now worded with "of 10 minutes or more".
- **720p default.** The Format list pre-selects the 720p row. If there is none, it picks the closest height below 720; if nothing is below, the lowest height. The user can still pick any row by hand.
- **Named after the title.** The saved file takes the title shown on the details page, including the page title the Fallback scan found, cleaned so the name is valid.

## User Stories

1. As a user, I want the paste screen to show only a link field and a Surprise me button, so that there is one obvious thing to do.
2. As a user, I want Enter in the link field to run Surprise me, so that I can paste and press Enter.
3. As a user, I want Surprise me to be the highlighted (suggested) button, so that the screen's main action is clear.
4. As a user, I want no Find video button, so that I am never shown a video I didn't ask to be surprised with.
5. As a user, I want no Clipboard prompt offering to analyse a copied link, so that the app never shortcuts around Surprise me.
6. As a user, I want no Clipboard watch option in the menu, so that the menu shows no setting for a removed feature.
7. As a user, I want the app to ignore an old Clipboard watch setting in my settings file, so that upgrading doesn't break or prompt anything.
8. As a user, I want no "Try with <browser> sign-in" offer, since there is no direct analysis for it to retry.
9. As a user, I want a Surprise pick to be at least 10 minutes long, so that I am only offered full-length videos.
10. As a user, I want a video whose length the app can't tell to be passed over, so that I am never offered something that might be a short clip.
11. As a user, I want a too-short candidate to count as one of the tries, so that the search still ends in reasonable time.
12. As a user, I want "Checking video N of 5…" to keep counting through passed-over candidates, so that the progress stays honest.
13. As a user, I want a clear "Couldn't find a video of 10 minutes or more on this site after 5 tries." error when no candidate qualifies, so that I know why nothing was offered.
14. As a user, I want that error to suggest "Try again, or paste a different page.", so that it never tells me to do something the app no longer supports.
15. As a user, I want Skip to say "No more videos of 10 minutes or more to try on this page." when the Candidate pages run out, so that I know to paste another page.
16. As a user, I want Skip never to re-offer a candidate that was passed over for length, so that I don't waste tries on it again.
17. As a user, I want Retry on a Surprise error to search again, so that one bad run isn't the end.
18. As a user, I want Cancel and Escape to stop a search as before, so that a slow site never traps me.
19. As a user, I want the 720p Format pre-selected, so that I can press Download without picking every time.
20. As a user, I want the closest height below 720 pre-selected when there is no 720p (e.g. 480p from 1080/480/360), so that I get the nearest smaller download.
21. As a user, I want the lowest height pre-selected when every row is above 720p (e.g. 1080p from 1440/1080), so that I still get the smallest video.
22. As a user, I want Audio and mp3/m4a rows never to be the default, so that I always get a video unless I choose otherwise.
23. As a user, I want the first row to stay selected when no row has a known height, so that there is always a selection.
24. As a user, I want the same default rule when I turn on Show all formats, so that toggling it doesn't jump to a surprising row.
25. As a user, I want to be able to pick any other Format by hand, so that the default never limits me.
26. As a user, I want the saved file named after the title shown on the details page, so that I can find it in my Save folder.
27. As a user, I want a video found by the Fallback scan to be saved under the page's title, not "videoplayback", so that its name means something.
28. As a user, I want a "/" in the title to become "-" (e.g. "AC/DC Live" → "AC-DC Live.mp4"), so that the file is saved instead of failing or landing in a subfolder.
29. As a user, I want a title starting with dots not to produce a hidden file, so that the download is visible in my file manager.
30. As a user, I want a "%" in the title kept literally, so that "100% Live" stays "100% Live".
31. As a user, I want a very long title trimmed without breaking a character, so that the save never fails on a name-length limit.
32. As a user, I want the Engine's own name used when the title is empty or is just a link, so that I never get a file named after a URL.
33. As a user, I want a second download of the same video saved as "Title (2).ext", so that nothing is overwritten.
34. As a user, I want a Format whose container was worked out by the app to keep that extension, so that the file opens in the right player.
35. As a user, I want audio conversions (mp3/m4a) and merged pairs to use the title name too, so that every download is named the same way.

## Implementation Decisions

- **Surprise-only UI.**
  - The paste screen keeps the link entry, Surprise me (now `suggested-action`) and the recent Downloads list.
  - The entry's activate signal runs Surprise me.
  - The window's direct `analyse`/`signin` methods and the Find video button are removed. `got_video` stays as the details-page renderer for Surprise picks, and Skip is always shown on the details page.
- **Clipboard watch removed.** Remove the module, its menu action, its setting key (ignored if still in an old settings file), its top bar and its smoke checks.
- **Browser sign-in removed.**
  - Remove the signin action, Core's browser detection and browser-name table, the `browser_signin_failed` category and its pattern, the `browser` parameter of analysis, the request context's browser field, the sign-in offline tests, and the `python3-secretstorage` package dependency.
  - `login_required` stays as a category, because a candidate can still raise it inside the search, where it is swallowed.
- **Duration filter.**
  - Core gains `SURPRISE_MIN_DURATION = 600`, next to `SURPRISE_ATTEMPTS`.
  - The Searcher's constructor gains `min_duration`, defaulting to the Core constant.
  - In `next_pick`, an analysed candidate whose duration is `None` or below `min_duration` is treated like a failed candidate: the try is used up and the loop continues.
  - The existing `no_surprise`/`no_more_candidates` endings are unchanged in logic: `first` decides which one fires when candidates run out, and `no_surprise` fires when the budget is spent. `cancelled` still propagates.
  - `SURPRISE_ATTEMPTS` stays 5.
- **Messages.**
  - `no_surprise`: "Couldn't find a video of 10 minutes or more on this site after {SURPRISE_ATTEMPTS} tries." / "Try again, or paste a different page."
  - `no_more_candidates`: "No more videos of 10 minutes or more to try on this page." / "Paste a different page."
- **Default Format.**
  - A new pure function in the Format curation module takes a list of Formats and returns the one to pre-select.
  - It considers only rows that have video and a known height: 720 if present, otherwise the largest height below 720, otherwise the smallest height. If no row qualifies, it returns the first row, or `None` for an empty list.
  - The window's format list marks that row active and sets it as the choice, for both the curated and all-formats lists.
- **Output name.**
  - `download()` builds the Engine output template from `video.title`:
    - `/` → `-`
    - NUL removed
    - surrounding whitespace stripped, then leading dots and whitespace together until none is left (`". . x"` → `x`)
    - trimmed to 150 UTF-8 bytes without splitting a character, then trailing whitespace stripped
    - `%` escaped as `%%`, because the output name is an Engine template
  - If the cleaned title is empty, or the trimmed title starts with `http://` or `https://`, the stem falls back to the Engine's `%(title)s`.
  - The extension part is unchanged: `.%(ext)s` normally, `.{container}` for a normalized single-file Format.
  - "Title (N).ext" collision handling in the claim step is unchanged.
- **Docs.**
  - GLOSSARY.md: the Surprise pick definition becomes "A Primary video at least ten minutes long, found by checking random Candidate pages, offered to the user to download or skip. It is never downloaded automatically." Remove the Clipboard watch, Clipboard prompt and Browser sign-in entries.
  - PRODUCT.md: purpose and operating context describe the Surprise-only flow; drop Clipboard watch; change the voice example "Find video" to "Surprise me".
  - DESIGN.md: Surprise me is the screen's suggested-action, Enter runs Surprise me, and there is no Clipboard banner.
  - README: update any mentions.
- **ADRs.** Add ADR 0003 "Surprise me is the only flow". It records the decision, the 10-minute minimum with unknown counted as too short, and the removal of direct analysis, Clipboard watch and Browser sign-in that follows from it. Set ADR 0002's status to "Superseded by 0003". ADR 0001 stands.
- **Versioning.** `VERSION = "1.6.0"`, one feature commit, tag `v1.6.0`. Every staged file must stay under the 5,000-token pre-commit cap. The window and Core modules both shrink, so no pure-move split is expected; if one gets close anyway, split it in a pure-move commit first.

## Testing Decisions

- Tests check external behaviour only: what the Searcher returns or raises, which Format is the default, and the name of the file that lands in the Save folder. They don't check helper internals or regexes.
- **Duration filter**, through the Searcher with an injected fake `analyse` returning Primary videos of chosen durations (prior art: the existing discovery offline tests). Cases:
  - a short candidate followed by a long one returns the long one
  - an unknown duration is passed over
  - all short within the budget → `no_surprise`
  - all short and candidates run out on the first search → `no_surprise`
  - candidates run out on Skip → `no_more_candidates`
  - passed-over candidates count toward the "N of attempts" callback and are not re-drawn
- **Default Format**, through the new pure function, with Formats built as the curation tests build them (prior art: the curated-list tests in the Core tests). Cases:
  - 720 present (also among 1080/480)
  - no 720 → closest below
  - all above → lowest
  - Audio/mp3/m4a rows never chosen
  - no heights → first row
  - empty list → `None`
- **Output name**, through `download()` against the local fixture server (prior art: the Download tests in the Core tests, which analyse a fixture page and download). Set `video.title` and assert the saved basename. Cases:
  - normal title
  - title with "/"
  - empty title → Engine's name
  - title that is a URL → Engine's name
  - title with leading dots and "%"
  - title with whitespace between leading dots, and one whose 150-byte trim ends on a space
  - a long multibyte title stays ≤150 bytes and is valid UTF-8
  - downloading twice gives "Title (2).ext"
  - a normalized Format keeps its container extension
- **Removed features:** delete the sign-in offline tests and any Core tests of browser detection; delete the clipboard checks from the GUI smoke test.
- **GUI smoke** (needs a display, about 2 minutes): every state that was reached by direct analysis is reached through Surprise me on fixture pages that link to the test videos, with the Searcher's `min_duration` set to 0 because the fixture videos are short or have no duration. Run it and look at the PNGs before committing.
- Run all offline tests before committing.

## Out of Scope

- Raising or tuning `SURPRISE_ATTEMPTS`.
- Checking duration before a full analysis (e.g. from listing-page markup).
- A user setting for the minimum duration or the default quality.
- Remembering the user's last-picked quality.
- Bringing back direct analysis behind a hidden option.
- Changing the Fallback scan to find durations.

## Further Notes

- On sites where only the Fallback scan finds the video, durations are usually unknown, so Surprise me will mostly end in `no_surprise` there. This is accepted.
- An earlier spec, `.scratch/browser-cookies-retry`, is superseded by this one, and so is `.scratch/clipboard-watch`.
