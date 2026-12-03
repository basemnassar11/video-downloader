# No headless Surprise flow controller

The Surprise flow (`surprise.py`: search, Skip, Retry, Update engine and back to the paste screen) stays in the window code and is checked by the GUI smoke check, which drives every screen of the real window. A headless controller module, with its own state machine and fakes for the Window, is not added. The cheap parts are done instead: the Window's constructor declares the Searcher it holds, and the smoke check's fake search keeps the real 10-minute minimum, with fake videos long enough to pass it. Revisit this if the Surprise flow gains states the smoke check cannot reach.

## Considered Options

- **A headless Surprise flow controller**: a module that holds the flow's states and is tested without GTK. In an app of about 3,000 lines it adds a seam and a fake Window to keep in step with the real one, and the smoke check already covers the same states end to end.
- **Leave the smoke check as it was**: its fake search set the minimum duration to 0, so the 10-minute rule of ADR 0003 was never exercised by the window checks.

## Consequences

- Flow bugs are caught by `tools/gui_smoke.py` (needs a display, about 2 minutes), not by the offline suite. Searcher and Miss rules stay testable offline through `discovery.Searcher`.
- `win.searcher` is always defined, `None` until a search finds a pick.
- The GUI smoke check's Surprise runs obey the real minimum duration.
