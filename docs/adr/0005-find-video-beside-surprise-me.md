# Find video beside Surprise me

> **Superseded in part by [ADR 0006](0006-browser-signin-with-find-video.md):** Browser sign-in is reopened alongside Find video; Clipboard watch stays removed.

The paste screen offers two buttons: Find video (the suggested one, and what Enter runs) and Surprise me. Find video analyses the pasted Page URL itself and offers its Primary video whatever its length, as up to 1.5.3. The 10-minute minimum of ADR 0003 applies only to Surprise picks, and Skip shows only on a Surprise pick. This supersedes ADR 0003's removal of Find video; Clipboard watch and Browser sign-in stay removed. The user still needs to fetch a known video page directly, and Surprise me cannot do that.

## Considered Options

- **Keep Surprise me as the only way in (ADR 0003)**: a pasted link to one video could never be downloaded unless the video happened to be 10 minutes or more and reachable as a Candidate page.
- **Let Surprise me fall back to the pasted page**: mixes two rules (random pick of 10 minutes or more, and "this exact page") behind one button.

## Consequences

- Analysis of a Page URL checks the link again (`invalid_url`), and re-ranks the Engine's own error (for example "sign in required") over the Fallback scan's "no video", as before 1.6.2.
- Retry on a Find video error repeats Find video, and an Update engine started from that error reruns it, as with Surprise me.
- `login_required` is shown to the user again from Find video, not only swallowed inside a search.
