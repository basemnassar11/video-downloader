# Spec: Deepen analysis, the Surprise search's failures and error remedies

Status: done
Version: 1.6.1 to 1.6.7 (one patch version and tag per ticket; 1.6.7 brings back Find video, ticket 07, added after the spec was approved)

## Problem Statement

For the user, Surprise me hides a broken Engine. When the Engine is outdated, missing or offline, every Candidate page fails, all five tries are used up, and the user sees "Couldn't find a video of 10 minutes or more on this site after 5 tries". They are told to try another page, when the real fix is Update engine, a button the error page has but never shows here. After updating, they are sent back to the paste screen and must press Surprise me again.

For the maintainer and for agents working on the code, the same knowledge is scattered:

- Analysing a Page URL spans three modules joined by a five-argument injection that exists only to avoid an import cycle. The HTTP request carrying a page's cookies and Referer is written twice, and Format curation also holds an HTTP probe.
- What an error category means to the user (its message, whether it gets a button, what the button does, what advice a download row shows) is put together in five places. One of those places reverses another's lookup table to produce its text.
- Handing work back to the GTK main loop is written at five call sites, and none of them guards against GLib running a callback again when it returns a truthy value.
- Behaviour left over from the flows removed in 1.6.0 (ADR 0003) is still kept and tested, though no user can reach it any more.
- The Fallback scan's ordering rules can only be tested end to end, with the real Engine, a local HTTP server and sometimes Chromium.

## Solution

- **The Surprise search reports a broken Engine.** A missing Engine ends the search at once with its own error. When every try failed because the Engine is outdated, the user sees that error with its Update engine button; when every try failed on the network, they see the network error with Retry. Any other failure on a Candidate page is a Miss: it uses up a try, as today.
- **An Engine update from the error page runs the search again.** When the update succeeds, the same search runs with the updated Engine, rather than sending the user back to the paste screen.
- **No other change the user can see.** The rest is restructuring: the Engine at the bottom, the analysis of a Page URL above it, one table of error categories, and one way back to the main loop.

## User Stories

1. As a user whose Engine is outdated, I want Surprise me to tell me the Engine needs updating, so that I don't give up on a site that would work after an update.
2. As a user whose Engine is outdated, I want the error page to show an Update engine button, so that I can fix it with one click.
3. As a user who pressed Update engine on that error page, I want the same search to run again once the update finishes, so that I don't have to paste and press Surprise me again.
4. As a user whose update fails, I want to see why it failed and be able to retry the update, so that a network problem during the update is not mistaken for a problem with the site.
5. As a user without an Engine installed, I want the search to stop at once and send me to set it up, so that I don't wait through five pointless tries.
6. As a user who is offline, I want Surprise me to say it couldn't reach the site, with a Retry button, so that I know to check my connection rather than try another page.
7. As a user on a site where one Candidate page times out but others work, I want the search to carry on to the next Candidate page, so that one slow page doesn't end my search.
8. As a user on a site where one odd page makes the Engine fail to extract, I want that page to count as a Miss, so that I still get a Surprise pick from the other pages.
9. As a user, I want sign-in, DRM, geo-blocked and no-video pages to keep counting as Misses, so that Surprise me behaves as it does today on ordinary sites.
10. As a user who gets mixed failures (some network, some no video), I want the familiar "couldn't find a video" error, so that I'm not told my connection is broken when it isn't.
11. As a user, I want the error page and a failed download row to give matching remedies for the same error category, so that the app reads as one product.
12. As a user whose download failed because the Engine is outdated, I want the row to tell me to update the Engine from the menu and then Retry, so that I know what to do.
13. As a user whose download failed for a reason with no button, I want the row to show the advice text, so that I still know what to try.
14. As a user, I never want to see a button labelled with advice text, or advice text that names a button that isn't there, so that the error page is not confusing.
15. As a user, I want the window never to freeze or repeat an update because a background result was handed back wrongly, so that the app stays responsive.
16. As a user, I want analysis, the Fallback scan, downloads, Skip, Cancel and the Download queue to behave exactly as in 1.6.0, so that the restructuring costs me nothing.
17. As a maintainer, I want all Engine process handling (running yt-dlp, cancelling and killing it, reading its errors into categories, installing and updating it) in one module, so that a change in yt-dlp's wording or behaviour is fixed in one place.
18. As a maintainer, I want one way to make an HTTP request carrying a page's cookies and Referer, so that a fix to request headers reaches every caller.
19. As a maintainer, I want the Fallback scan to depend on exactly one injected collaborator, the Engine's analysis of a URL, so that the seam is real and has two adapters: the real Engine and a fake in tests.
20. As a maintainer, I want Format curation to contain only Format logic, so that the module matches its name.
21. As a maintainer, I want the analysis of a Page URL to have one entry point that takes a URL and a cancel token and returns the Primary video or an error, so that callers know nothing about the Fallback scan, Chromium or container probing.
22. As a maintainer, I want the rule for which failures are a Miss to live in the Surprise search, so that I can change it in one place and test it there.
23. As a maintainer, I want each error category's message, remedy kind and advice in one table, so that adding a category means one edit.
24. As a maintainer, I want a test that every error category has a valid remedy kind, so that a new category can't ship without one.
25. As a maintainer, I want a single function that hands work back to the main loop, so that the GLib re-run trap is guarded once.
26. As a maintainer, I want code that only served the removed flows deleted, so that I don't maintain behaviour no user can reach.
27. As a maintainer, I want every staged file to stay under the 5,000-token pre-commit cap, so that the split into new modules is a pure move first and the changes come afterwards.
28. As a maintainer, I want the GUI smoke check to keep the 10-minute rule on, so that the rule is exercised through the real window.
29. As a maintainer, I want the Window to declare the Surprise searcher it holds, so that reading the Window's constructor shows its whole state.
30. As a future architecture reviewer, I want the decision not to build a headless Surprise flow module recorded as an ADR, so that I don't propose it again without new evidence.
31. As an agent, I want the term Miss in the glossary, so that tickets, tests and code name the rule the same way.

## Implementation Decisions

- **Engine module (new, lowest level).** It holds the error type, the table of error categories, the patterns that turn Engine error lines into categories, running the Engine (cancel watching and process killing included), installing and updating the Engine, and one fetch with a page's cookies and Referer. Every other analysis module imports it. It is created by a pure move, with no behaviour change, before any other change.
- **Analysis of a Page URL.** Core keeps one entry point: `analyse(url, cancel)`, which returns a Primary video or raises a categorised error. It owns the order: Engine first, then the Fallback scan. Container probing, iframes and the Chromium render are internal to it. ADR 0001 stands.
- **Fallback scan seam.** The scan takes the page URL, the cancel token and one injected collaborator: the Engine's analysis of a single URL. The four other injected arguments go away because the scan imports the Engine module directly. The Engine's analysis stays above the scan because it builds a Primary video and curates Formats.
- **Format curation.** The duplicated HTTP probe goes; container probing uses the Engine module's shared fetch.
- **Leftovers deleted.** Analysis no longer re-ranks the Engine's original error over the Fallback scan's "no video". Analysis no longer checks the URL itself; the URL check stays as the Page URL test that Candidate page collection uses. The from-the-Fallback-scan flag on a Primary video goes. The generic remembered-flag helper folds into the Parallel downloads setting, its only user.
- **Miss rule in the Surprise search.** A missing Engine ends the search immediately with that category. An outdated Engine or a network failure ends the search with that category only when every try in the search failed with that same category. Every other failure on a Candidate page (no video, sign-in, DRM, geo-blocked, unknown Engine error, too short or of unknown length) is a Miss and uses up a try. Cancelled still ends the search at once. When the search ends on Misses, or on a mix of failures, the error is the same "no Surprise pick" or "no more candidates" category as today.
- **Update engine from the error page.** On success, if the update was started from the error page, the Window runs its retry action (the same search) rather than resetting. Every other path is unchanged.
- **Error category table.** Each category carries its message, a remedy kind (retry, update engine, set up, or none) and its advice text. The error page shows a button for any remedy kind other than none, with a fixed label for each kind, and shows the advice otherwise. A download row shows the advice, using a fixed sentence for the update-engine kind ("Update engine from the menu, then Retry."). The error page's separate button table and the download row's reverse lookup are deleted. The text for "cancelled" and the label for "engine missing" are corrected so that the advice is never a button name.
- **Main-loop handoff.** The background module gains one function that runs a callback on the main loop and always returns false to GLib. The Surprise wiring and the Window use it for results, failures and progress, and no other module calls GLib's idle handoff directly.
- **Surprise flow, cheap parts only.** The Window's constructor declares the searcher. The GUI smoke check's fake search keeps the real 10-minute minimum.
- **ADR 0004.** It records why there is no headless Surprise flow controller: the GUI smoke check drives every screen, and a controller module costs more than it saves in an app of about 3,000 lines.
- **Glossary.** Add **Miss**: a Candidate page that uses up one Surprise try without giving a Surprise pick. A missing Engine ends the search at once; an outdated Engine or a network failure ends it only when every try failed that way.
- **Delivery.** Six tickets in this order: the Engine module (pure move), the analysis seams and leftovers, the Miss rule and update re-run, the error category table, the main-loop handoff, the cheap Surprise parts with ADR 0004 and the glossary entry. Each ticket bumps the patch version and is tagged, from 1.6.1 to 1.6.6.

## Testing Decisions

- A good test drives a module through its interface and checks what the user or caller would observe: the error category raised, the Primary video returned, the text shown. It never checks which private helpers ran.
- **The Surprise search** is tested through its existing interface with an injected fake analysis. Cases: the Engine missing on the first try ends the search at once; outdated Engine on every try gives engine_outdated; network on every try gives network; a mix of network and no video gives no Surprise pick; one outdated or network try followed by a long video gives that pick; cancellation still ends the search. Prior art: the existing offline discovery tests, which already inject analysis and a seeded random generator.
- **The Fallback scan** is tested through `scan(url, cancel, engine_analyse)` with a fake Engine analysis and a local HTTP server for page HTML. It checks the ordering rules: at most five candidates, at most three iframes, render first when the player is empty. The end-to-end tests with the real Engine stay as the integration check. Prior art: the existing Fallback tests and the test fixtures' local server.
- **The error category table** gets one offline test: every category has a message, a remedy kind from the allowed set, and advice that is not a button label. The error page and download row text are checked where markup tests already do so. Prior art: the existing markup offline tests.
- **Analysis's error ordering**, which no user can see any more, loses its tests along with the code. The tests of Engine error classification stay and move with the Engine module.
- **The main-loop handoff** needs no new test. The GUI smoke check covers it.
- **The Window** is checked by the GUI smoke check, with the 10-minute rule on. The PNGs for the Surprise error page are looked at for the Update engine button.
- Every ticket runs the full offline test suite. Any ticket that touches the window, pages or Surprise wiring also runs the GUI smoke check, as AGENTS.md requires.

## Out of Scope

- A headless Surprise flow or screen-state controller (ADR 0004).
- Any change to which pages are Candidate pages, the number of tries, or the 10-minute minimum.
- Bringing back Clipboard watch or Browser sign-in (ADR 0003). Find video was brought back by ticket 07, added after this spec was approved (ADR 0005).
- Replacing the Chromium render or adding CDP cookie extraction (ADR 0001).
- Changing the Download queue, Parallel downloads, Format choice or saved file names beyond the shared error table.
- New error categories.

## Further Notes

- This came out of an architecture review on 2026-12-03, and every decision above was settled in the grilling that followed.
- Core and the Window are both close to the 5,000-token pre-commit cap per file. The Engine module must be split out by a pure move before any feature change, and no ticket may grow either file past the cap.
