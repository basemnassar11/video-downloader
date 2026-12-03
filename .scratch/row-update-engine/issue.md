# Update engine from a failed download's row

Status: ready-for-agent

## Problem

When a Queued download fails with `engine_outdated` or `engine_error`, its row tells the user to take a detour: "Update engine from the menu, then Retry." (`engine.py:57`). A row has no Update engine button (`downloads_page.py:33-38` builds only Cancel, Retry, Open and Show in folder), so the user opens the menu, waits for the update toast, comes back to the Downloads page and presses Retry on each failed row. The error page already offers the remedy as a button (`pages.py:115-125`), and an update started there reruns the search (`app.py:377-393`). The row is the one failure surface that doesn't, against Product principle 4 ("Failures explain themselves and offer the next step").

`engine_error` is the catch-all category for Engine failures, so this is not rare. The failures that strike mid-download are exactly the ones Retry now continues from their partial files (`resume-failed-download`, v1.7.1), so a one-click update-and-retry finishes them quickly.

## Proposal

A failed Queued download whose error's remedy is `update_engine` shows an Update engine button beside Retry. Pressing it runs the existing Update engine; when the update succeeds, that Queued download is retried, continuing from where it stopped. If the update fails, a toast says so, the window stays on the Downloads page, and the row stays failed with both buttons. The row shows the error table's own advice. Nothing runs without the user pressing the button (principle 3).

## First slice

The whole feature: one `small_button` in `DownloadRow`, visible when `status == "failed"` and `self.item.error.remedy == "update_engine"`, that calls `win.update_engine` with a callback retrying the row on success; `row_text` drops its special case, so a row shows the error table's own advice ("Update the engine, then try again."). GUI smoke: a failed row with `engine_outdated` shows the button, and pressing it with a fake update leaves the row Waiting. Version 1.10.0, tag `v1.10.0`.

## Evidence

- `engine.py:55-57`: `row_text` swaps the advice for "Update engine from the menu, then Retry." because a row has no button
- `engine.py:24-45`: `engine_outdated` and the catch-all `engine_error` both carry the `update_engine` remedy
- `downloads_page.py:33-38, 77-81`: row buttons; Retry is the only one shown on failure
- `pages.py:115-125`: the error page turns the same remedy into a button
- `app.py:377-401`: `update_engine` and its error-page rerun, the flow to reuse
- `1405359`, `46c5dbb`: Update engine's rerun logic has needed fixes before; keep the row's retry out of `self.rerun`
- `PRODUCT.md`, Product principle 4

## Considered and set aside

- Surprise me re-offers videos already downloaded this session: each press builds a new `Searcher` with every Candidate page untried (`surprise.py:18`, `discovery.py:79`). Real, size S, but no report of a repeat yet. Runner-up.
- Fewer Misses from date archives and search pages (`discovery.py:46`): already filed as `.scratch/fewer-surprise-misses/` (needs-info).
- Real ad filter list (`fallback.py:15`) and keeping a lone trailer (`fallback.py:20`): their ponytail triggers haven't fired.
- Structured Engine error matching (`engine.py:62`): no reported misclassification.
- Subtitles: `wontfix` (`.scratch/subtitles/issue.md`).

## Comments

### Grilling decisions (2026-12-03)

1. **Which row:** only the row whose Update engine was pressed is retried. Other failed rows keep their own Update engine and Retry.
2. **Failed update:** a toast with the error's message only; the window stays on the Downloads page and the row stays failed with both buttons.
3. **Already up to date:** the row is still retried.
4. **While any Engine update runs:** every row's Update engine button is turned off, as `engine_busy` does for the menu and the error page; Retry stays pressable.
5. **Row changed meanwhile:** after the update, the row is retried only if it is still failed and still listed (not retried by hand, not removed by Clear finished).
6. **Row text:** `row_text` loses its special case; rows show the error table's own advice.
7. **Records:** no glossary term, no ADR (easy to reverse). Version 1.10.0, tag `v1.10.0`.

Spec: [spec.md](spec.md).
