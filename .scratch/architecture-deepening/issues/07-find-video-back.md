# 07: Find video is back beside Surprise me

**What to build:** The paste screen once again has a Find video button. It analyses the pasted Page URL directly and shows its Primary video on the details page with its Formats, as it did up to 1.5.3. Find video is the suggested (highlighted) button and Enter runs it. Surprise me stays next to it, unchanged. The 10-minute minimum applies only to Surprise picks: Find video offers whatever Primary video the page holds. On the details page, Skip shows only for a Surprise pick. Clipboard watch and Browser sign-in stay removed. Version 1.6.7. Prior art: the Find video code removed in commit `0d1be51` (`git show 0d1be51`). Reuse it, adapted to the code as it now stands after tickets 01–06.

**Blocked by:** 06

**Status:** ready-for-agent

- [ ] The paste screen shows Find video (suggested) and Surprise me. Enter runs Find video.
- [ ] Find video runs the analysis of a Page URL on the pasted link. It has the cancel token and stale-result protection, and Retry repeats the same Find video.
- [ ] A malformed link gives the `invalid_url` error again. The URL check inside analysis, deleted in ticket 02, is restored.
- [ ] When the Engine fails and the Fallback scan finds no video, the user sees the Engine's own error (for example "sign in required") rather than "no video". The error re-ranking deleted in ticket 02 is restored, along with its test.
- [ ] The details page shows Skip only after a Surprise pick, not after Find video.
- [ ] An Update engine started from a Find video error reruns that Find video, the same as the Surprise rerun from ticket 03.
- [ ] `docs/adr/0005-find-video-beside-surprise-me.md` supersedes ADR 0003's removal of Find video. Clipboard watch and Browser sign-in stay removed, and ADR 0003 gets a "Superseded in part by 0005" line.
- [ ] Restore GLOSSARY, PRODUCT.md, DESIGN.md and README text for Find video where 1.6.0 removed it.
- [ ] The GUI smoke check drives Find video again: its details page, its error page and the Update engine rerun. Look at the PNGs.
- [ ] VERSION 1.6.7 and tag `v1.6.7`. Every staged file stays under the 5,000-token cap.
