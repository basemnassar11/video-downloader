# 03: Offer Browser sign-in directly on failed Download queue rows (and bump to 1.13.0)

**What to build:** Let a user whose **Queued download** failed with `login_required` (after **Find video** already succeeded, including video and **Audio-only format** downloads) retry that same row in place using **Browser sign-in** without starting over from the paste screen, then finish with full GUI smoke verification and the `1.13.0` version bump.

**Blocked by:** 02: Restore Browser sign-in detection, Engine/Core propagation, and error-page action.

**Status:** done

- [ ] Each **Queued download** row has a `"Try with <Browser> sign-in"` action (with an accessible label naming the download) that is shown only when the row is `failed`, its error category is `login_required`, a supported browser is detected, and **Browser sign-in** has not already been tried for that **Primary video** (including when **Find video** already used **Browser sign-in**).
- [ ] Pressing `"Try with <Browser> sign-in"` attaches the detected browser only to that row's **Primary video** request context (affecting no other download or future **Page URL**), keeps any existing partial download folder, and retries the same row in place (status immediately moves to waiting).
- [ ] After one **Browser sign-in** attempt on that **Primary video**, `"Try with <Browser> sign-in"` stays hidden on the row whether it fails again with `login_required` or fails with `browser_signin_failed`.
- [ ] `Retry` remains visible on all failed **Queued download** rows (including after `browser_signin_failed` or a second `login_required`) and continues carrying the row's `browser`.
- [ ] The behaviour works identically across all **Formats** (video, paired video+audio, raw audio, and converted MP3/M4A **Audio-only formats**).
- [ ] A GUI smoke flow verifies: `forbidden` row shows `Update engine` + `Retry` and entry-page summary shows `<message> — <detail>`; `login_required` row shows `"Try with Chrome sign-in"` when Chrome is detected, retries in place keeping partial files and carrying `browser`, hides the button after one try, keeps `Retry` carrying `browser` on `browser_signin_failed` and repeated `login_required`, and hides the button when no browser is detected or when **Find video** already used **Browser sign-in**.
- [ ] The full GUI smoke suite runs and passes before committing, keeping all staged files under the 5,000-token pre-commit cap.
- [ ] App `VERSION` is bumped from `1.12.0` to `1.13.0` with a matching `v1.13.0` git tag.
