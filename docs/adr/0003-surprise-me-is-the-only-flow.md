# Surprise me is the only flow

Superseded in part by 0005: Find video is back beside Surprise me. Clipboard watch and Browser sign-in stay removed.

The paste screen offers a link field and Surprise me (the suggested button); Enter runs it. A Surprise pick is still shown on the details page with Download and Skip, and nothing is downloaded automatically. Direct analysis of a pasted Page URL (Find video), Clipboard watch and Browser sign-in are removed, because they were all ways around Surprise me. A Surprise pick is always at least 10 minutes long: a Candidate page whose Primary video is shorter, or whose length is unknown, is passed over and uses up one of the tries.

## Considered Options

- **Keep Find video beside Surprise me**: leaves two competing main actions, and the user only wants to be surprised.
- **Offer short picks too**: the user never wants clips.
- **Count an unknown length as long enough**: could offer a short clip. Unknown counts as too short, so on sites where only the Fallback scan finds videos Surprise me will mostly end in "couldn't find". Since 1.6.9 the length is probed with `ffprobe`, so this only happens when the probe fails.

## Consequences

- Supersedes ADR 0002 (browser cookies on explicit request): Browser sign-in has no direct analysis to retry, so the app never reads browser cookies. Core's sign-in code and the `python3-secretstorage` dependency go with it (a later ticket of the same spec).
- Clipboard watch and its setting key are gone; an old `clipboard_watch` value in the settings file is ignored.
- `login_required` stays as an error category, because a Candidate page can still raise it inside the search, where it is swallowed.
- ADR 0001 (headless Chromium render) stands.
