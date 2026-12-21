# Read browser cookies only on explicit per-video request

Status: Superseded by 0003; reopened alongside Find video by [ADR 0006](0006-browser-signin-with-find-video.md).

The app reads the user's browser cookies (the Engine's `--cookies-from-browser`) only when the user presses the Browser sign-in button on a sign-in error. The cookies cover that one Primary video's analysis, its Queued download and that download's Retry. They are never saved, never passed to the Fallback scan, and never read by Surprise me or Clipboard watch. This narrows the earlier rule that the app never imports browser cookies (`.scratch/opaque-video-fallback/spec.md`). That rule still holds for every automatic path: a sign-in wall was a dead end, and the user, not the app, decides when their browser's sign-in is used.

## Considered Options

- **Never read browser cookies**: kept sign-in videos and YouTube's bot check unreachable.
- **An always-on setting**: reads cookies for every Page URL, including pages that don't need them, against Product principle 3.

## Consequences

- The browser is `VDL_BROWSER`, else the desktop's default browser. When the Engine doesn't support that browser, the button is hidden.
- Chromium-family browsers on Linux encrypt cookies with a key held in the GNOME keyring. The Engine needs the `secretstorage` Python module to fetch that key, and it is missing on the target machine: Chrome gave 1206 of 2345 cookies undecryptable (2026-12-03). Firefox cookies are unencrypted and read fully. The .deb therefore depends on `python3-secretstorage`.
