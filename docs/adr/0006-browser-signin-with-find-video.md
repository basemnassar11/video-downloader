# Reopen Browser sign-in alongside Find video

ADR 0005 brought **Find video** back beside **Surprise me** while leaving **Browser sign-in** removed. Because **Find video** surfaces sign-in and bot-check failures directly to the user—both during analysis and on failed **Queued download** rows—users hit dead ends with no way to offer their own browser's session for that single **Primary video**. This ADR reopens **Browser sign-in** as designed in ADR 0002 while keeping **Clipboard watch** removed.

## Considered Options

- **Keep Browser sign-in removed (ADR 0005)**: leaves legitimate sign-in walls and YouTube bot checks unrecoverable even when the user is already signed in in their browser.
- **Offer Browser sign-in as a persistent setting**: would read browser cookies automatically for every **Page URL**, including anonymous and **Surprise me** requests.

## Consequences

- Explicit **Browser sign-in** is offered only after a `login_required` error on the error page or a failed **Queued download** row, and only once per **Primary video**.
- Browser cookies (`--cookies-from-browser`) cover only that one **Primary video**'s analysis, **Queued download**, and `Retry`. They are never saved, never passed to the **Fallback scan**, and never used by **Surprise me**.
- Browser-read failures (`browser_signin_failed`) are only classified when a browser was requested.
- The `.deb` package depends on `python3-secretstorage` so Chrome and Chromium keyring-encrypted cookies can be decrypted.
- **Clipboard watch** stays removed.
