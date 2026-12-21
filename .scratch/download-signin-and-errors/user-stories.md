# User Stories: Browser sign-in and clearer download errors

## User Stories

1. As a user whose download fails with `HTTP Error 403`, I want to be told the site blocked the download instead of being told a public video is private, so that I understand what went wrong.
2. As a user whose download fails with `HTTP Error 403`, I want the `Update engine` action offered beside `Retry`, so that I can fix a stale Engine or blocked client in one click.
3. As a user whose **Find video** call hits `HTTP Error 403`, I want the **Fallback scan** to still run before failing, so that pages readable directly are still found.
4. As a user whose **Find video** call hits `HTTP Error 403` and the **Fallback scan** finds nothing, I want the `forbidden` error shown instead of a misleading `"no video"` error, so that I see the real cause.
5. As a user whose **Surprise me** try hits `HTTP Error 403`, I want the Miss report to label it accurately rather than calling it `"sign-in needed"`, so that the report stays truthful.
6. As a user whose download hits a YouTube bot check, I want the detail line to explain that YouTube asked to confirm I'm not a bot, so that I know the video isn't necessarily private.
7. As a user whose download hits a genuinely private or members-only video, I want the detail line to say so in plain words, so that I can stop retrying futilely.
8. As a user reading an error message, I want URLs, credentials, cookies, and raw CLI flags (such as `--cookies-from-browser`) stripped from the detail text, so that I never see messy or sensitive Engine output.
9. As a user looking at the entry page's recent **Downloads** list, I want each failed summary row to show `<message> — <detail>` when a plain detail exists, so that I can tell the real failure without opening the full **Downloads** page.
10. As a user looking at the entry page's recent **Downloads** list, I want failed rows with no detail to still show just the message line, so that there is no trailing dash or blank space.
11. As a user looking at the full **Downloads** page, I want a failed row to show the message, the plain detail line (when present), and the advice, so that I have the full explanation and next step.
12. As a user who hits a `login_required` error on the error page, I want a button labelled `"Try with <Browser> sign-in"` naming my browser, so that I know whose session is about to be used.
13. As a user who presses `"Try with <Browser> sign-in"` on the error page, I want the same **Page URL** analysed again immediately without pasting it again, so that it takes one click.
14. As a user whose **Browser sign-in** analysis succeeds, I want to land on the usual details page with **Formats** and have the resulting **Queued download** carry that same **Browser sign-in**, so that the download doesn't hit the sign-in wall again.
15. As a user whose download fails with `login_required` after **Find video** already succeeded (including **Audio-only format** downloads), I want `"Try with <Browser> sign-in"` directly on that failed **Queued download** row, so that I don't have to start over from the paste screen.
16. As a user who presses `"Try with <Browser> sign-in"` on a failed **Queued download** row, I want that same row retried in place using my browser's sign-in and keeping any partial files it already wrote, so that the queue stays tidy and progress isn't thrown away.
17. As a user whose download fails with `login_required` on a **Queued download** row where the **Browser sign-in** button was already tried once for that **Primary video**, I want the **Browser sign-in** button hidden, so that I'm not stuck clicking a button that already failed.
18. As a user whose download fails with `login_required` after a **Browser sign-in** attempt, I want `Retry` to remain available on the **Queued download** row and keep carrying that **Browser sign-in**, so that I can retry once the issue is resolved on my side.
19. As a user whose **Browser sign-in** attempt fails because reading my browser itself failed (missing profile, locked keyring, unreadable cookies), I want a clear `browser_signin_failed` error saying `"Couldn't use <Browser>'s sign-in."` and `"Open <Browser>, sign in to the site, then try again."`, so that I know the problem is on my machine rather than the site.
20. As a user whose analysis hits `browser_signin_failed` on the error page, I want only the advice and `Back` with no **Browser sign-in** button, so that I'm guided to fix my browser first.
21. As a user whose **Queued download** hits `browser_signin_failed` on the **Downloads** page, I want `Retry` kept on the row carrying that **Browser sign-in** while `"Try with <Browser> sign-in"` is hidden, so that after I open or unlock my browser I can click `Retry` right on that row.
22. As a user whose anonymous Engine call happens to emit words mentioning cookies, I want it never to be misclassified as `browser_signin_failed`, so that I'm only told my browser couldn't be read when I actually asked for **Browser sign-in**.
23. As a user whose **Browser sign-in** attempt succeeds on one **Primary video**, I want the next **Page URL** I paste to start completely without browser cookies, so that my session is never reused silently.
24. As a user, I want **Browser sign-in** never written to the settings file or remembered between launches, so that nothing from my browser lingers in the app.
25. As a user, I want the **Fallback scan** never to receive my browser's sign-in, so that only the Engine sees it.
26. As a user of **Surprise me**, I want **Surprise picks** and candidate checks never to use my browser's sign-in, so that my browser is never read automatically.
27. As a user with `VDL_BROWSER` set, I want that browser used instead of my desktop default, so that I can pick which supported browser's sign-in to try.
28. As a user whose desktop default browser is Firefox, Chrome, Chromium, or Brave, I want that browser detected automatically via `xdg-settings`, so that no configuration is needed.
29. As a user with no supported browser detected, I want no **Browser sign-in** button offered on either the error page or **Queued download** rows, so that I'm never offered an action that can't work.
30. As a user whose default browser is Chrome installed from the `.deb` package, I want `python3-secretstorage` installed as a package dependency, so that Chrome's keyring-encrypted cookies can be decrypted out of the box.
31. As a user waiting for a **Browser sign-in** analysis, I want `Cancel` and `Escape` to work as they do for any analysis, so that I can back out at any time.
32. As a user who starts an **Update engine** from a `forbidden` **Queued download** row, I want that row retried automatically when the update succeeds (matching existing Engine-error row updates), so that I don't have to click twice.
33. As a user downloading video, paired video+audio, raw audio, or converted MP3/M4A **Audio-only formats**, I want the error handling and **Browser sign-in** behaviour to work identically across all **Formats**, so that there are no surprising format-specific dead ends.

