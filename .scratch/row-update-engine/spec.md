# Spec: Update engine from a failed download's row

Status: ready-for-agent
Issue: [Update engine from a failed download's row](issue.md)

## Problem Statement

When a Queued download fails because the Engine couldn't read the site or failed outright, its row on the Downloads page says "Update engine from the menu, then Retry." The user has to open the menu, start Update engine, wait for its toast, come back to the row and press Retry. Everywhere else in the app a failure offers its next step as a button. On the error page, Update engine is one press and reruns what failed. The row is the one place where it isn't.

## Solution

A failed Queued download whose failure calls for a newer Engine shows an Update engine button beside Retry. Pressing it runs the same Update engine as the menu. When the update finishes, that Queued download is retried and continues from where it stopped. If the update fails, a toast says why and the user stays on the Downloads page, with the row still failed and both buttons still there. The row's text is the error's own advice, as on the error page.

## User Stories

1. As a user whose download failed because the Engine is out of date, I want an Update engine button on that download's row, so that I can fix it where I see the failure.
2. As a user whose download failed with an Engine error, I want the same Update engine button, so that the catch-all Engine failure also offers its next step.
3. As a user, I want the row's Update engine to update and then retry that download in one press, so that I don't have to come back and press Retry.
4. As a user, I want the retried download to continue from where it stopped, so that the update doesn't cost me what was already downloaded.
5. As a user, I want the row's Update engine to behave like the menu's (its "Updating engine…" and "Engine is up to date" toasts), so that updating works the same everywhere.
6. As a user with several failed downloads, I want only the row I pressed to be retried, so that nothing restarts without my say.
7. As a user with several failed downloads, I want the other rows to keep their own Update engine and Retry, so that I can retry each one when I choose.
8. As a user whose Engine is already the newest, I want the download retried anyway, so that pressing the button always gives the download another try.
9. As a user whose update fails (for example, no network), I want a toast saying why, so that I know the download wasn't retried.
10. As a user whose update fails, I want to stay on the Downloads page, so that I'm not pulled onto the error page.
11. As a user whose update fails, I want the row to stay failed with both buttons, so that I can try again later.
12. As a user, I want every row's Update engine to be turned off while any Engine update runs, so that I can't start a second update on top of the first.
13. As a user, I want Retry to stay pressable while an update runs, so that I can retry without waiting if I choose.
14. As a user who presses Retry on that row while its update runs, I want the download not to be retried a second time when the update ends, so that it never runs twice.
15. As a user who clears the row with Clear finished while its update runs, I want nothing to happen to it when the update ends, so that a cleared download stays gone.
16. As a user whose download failed for another reason (no network, no space, sign-in), I want no Update engine button on its row, so that the button only appears when it can help.
17. As a user, I want the row's text to give the same advice as the error page ("Update the engine, then try again."), so that one failure reads the same everywhere.
18. As a user looking elsewhere, I want the failure notification to carry the same advice as the row, so that the two never disagree.
19. As a user on the error page when a row's update finishes, I want my error page left alone, so that an update I started from a row doesn't rerun my last search.
20. As a user who prefers the keyboard or a screen reader, I want the button to name the download it updates for, as Retry and Cancel do, so that I know which row it belongs to.
21. As a user, I want the button to appear only on a failed row, never on a waiting, running, finished or cancelled one, so that rows stay uncluttered.

## Implementation Decisions

- **Error table (Engine module):** a row's text drops its special case for the `update_engine` remedy and uses the category's own advice, like the error page. The error table itself is unchanged: `engine_outdated` and `engine_error` keep the `update_engine` remedy.
- **Download row (Downloads page module):** a new Update engine button beside Retry. It is visible only when the row's Queued download has failed and its error's remedy is `update_engine`. Its accessible label names the video, like the row's other buttons. The window's busy state for Engine updates turns it off and on for every row, the same way it does for the menu item and the error page's button.
- **Window:** Update engine gains a way to be started for one row. On success ("updated" or "already up to date"), that row is retried through its existing Retry path, but only if its Queued download is still failed and the row is still in the Downloads list. On failure, the window shows the error's message as a toast and stays where it is; the row is untouched. An update started from a row never sets or uses the error page's rerun, so the error page's behaviour is unchanged.
- **No change to Core, the Download queue or the partial-files rule:** the retry is the existing Retry, which continues from the partial files.
- **No glossary term, no ADR:** "Update engine" is an existing action, and the change is easy to reverse.
- **Versioning:** minor bump to 1.10.0, with tag `v1.10.0`.

## Testing Decisions

- **What makes a good test:** it drives the real window or calls the public error type, and checks what the user sees (buttons, row text, toasts, whether the row goes to Waiting). It never checks private state such as callbacks or flags.
- **Offline, error table:** the existing error-table test changes its expectation, so that a failed download's row text for `engine_outdated` is the table's own advice. Prior art: the error-table offline test's row-text cases.
- **GUI smoke check:** a new flow beside the Download queue smoke flows, with `core.update_engine` faked so no run touches GitHub. It checks that:
  - a row that failed with `engine_outdated` shows Update engine; a row that failed with `network` does not;
  - pressing it with a successful fake update leaves that row Waiting and other failed rows failed;
  - a failing fake update shows a toast, keeps the Downloads page visible and leaves the row failed with both buttons;
  - while the fake update is held, the row's Update engine is insensitive and Retry is not;
  - a row retried by hand, or removed by Clear finished, during the update is not retried again when it ends.

  Prior art: the queue smoke flows and the Engine check smoke flow, which fake Core functions and capture toasts.
- Per `AGENTS.md`, run the GUI smoke check before committing.

## Out of Scope

- Retrying every failed row after one update.
- Update engine on the details page or anywhere else that doesn't have it now.
- Changing what the menu's Update engine or the error page's Update engine do.
- Any new error category, or changing which categories carry the `update_engine` remedy.
- Updating the Engine while downloads are running, beyond what the menu already does.

## Further Notes

- Decisions come from the grilling session recorded in the issue's Comments (2026-12-03).
- The Engine update's rerun logic has needed fixes before (`1405359`, `46c5dbb`). Keep the row's retry apart from the error page's rerun.
- The Downloads page, window and smoke modules are near the staged-file cap. If one gets close, move code out in a pure-move commit first.
