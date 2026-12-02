# Spec: Clipboard watch

Status: ready-for-agent
Blocked by: `.scratch/parallel-downloads` (settings toggles in the header menu; analysed videos are queued)

## Problem Statement

To download a video the user copies its link in the browser, switches to the app, clicks the URL field, pastes and presses Analyse. Most of those steps add nothing: the user has already shown which video they want by copying its link.

## Solution

When the optional **Clipboard watch** setting is on, the app checks the clipboard each time its window gains focus. If the clipboard holds a new http(s) link, a dismissable **Clipboard prompt** ("Analyse this video?" with the link shown) appears at the top of the paste screen. One click fills in the URL and starts analysis. Nothing is fetched until the user accepts.

Platform limit: on Wayland, which this desktop uses, an app can only read the clipboard while it has focus. The prompt therefore appears when the user returns to the app, not while they are still in the browser.

## User Stories

1. As a user, I want to turn Clipboard watch on or off from the header menu, so that I control whether the app looks at my clipboard.
2. As a user, I want Clipboard watch off by default, so that the app never reads my clipboard unless I opt in.
3. As a user, I want the setting remembered between launches, alongside the Save folder, so that I set it once.
4. As a user with Clipboard watch on, I want a prompt when I return to the app after copying a link, so that I don't have to paste it.
5. As a user, I want the prompt to show the link, so that I can check it's the one I meant.
6. As a user, I want an "Analyse" button on the prompt that fills in the URL and starts analysis, so that one click does it.
7. As a user, I want to dismiss the prompt with a close button, so that it doesn't get in my way.
8. As a user, I want a link I dismissed never to prompt again this session, so that I'm not nagged.
9. As a user, I want a link I already analysed never to prompt again this session.
10. As a user, I want the link already in the clipboard when I turn the setting on to count as seen, so that turning it on doesn't prompt about something I copied earlier.
11. As a user, I want only http(s) links to prompt, so that copied text, passwords or file paths are ignored.
12. As a user, I want the app not to fetch or analyse a copied link until I press Analyse, so that copying a link never sends it anywhere by itself.
13. As a user, I want the clipboard contents never stored on disk, so that what I copy stays private.
14. As a user, I want the prompt shown only on the paste screen, so that it never interrupts me while I'm picking a Format or while analysis runs.
15. As a user who copies a link while on another screen, I want the prompt to appear once I'm back on the paste screen, if the link is still new.
16. As a user, I want a newer copied link to replace an older pending prompt, so that the prompt always shows my latest copy.
17. As a user, I want accepting the prompt to replace whatever was in the URL field, so that the copied link is what gets analysed.
18. As a user, I want turning Clipboard watch off to hide any prompt at once.
19. As a user, I want the app to work normally if the clipboard is empty, holds an image or can't be read, with no error shown.
20. As a keyboard user, I want the prompt's buttons reachable with Tab and announced by screen readers, so that it is accessible.

## Implementation Decisions

- **Glossary:** use Clipboard watch, Clipboard prompt and Page URL as defined in the glossary.
- **Trigger:** the window's active-state change, not polling. When the window becomes active and Clipboard watch is on, the clipboard's text is read asynchronously with GTK's own clipboard API. No new dependency, no background reader and no `wl-paste`.
- **Which text prompts:** after trimming, the text is a single http(s) URL with a host. That is the same check Core already applies to a Page URL, so it reuses Core's URL check rather than a new one.
- **"Seen" links:** an in-memory set per window. It holds links that were prompted, dismissed or analysed, plus the clipboard contents at the moment the setting was turned on. It is never written to disk.
- **UI:** an `Adw.Banner` on the paste screen with the link as its title and an "Analyse" button. Dismissing it marks the link seen. It is revealed only while the paste screen is visible.
- **Settings:** a `clipboard_watch` boolean key in the same settings file and group as the Save folder and `parallel_downloads`, default false, exposed as a checkable "Watch clipboard" item in the header menu. Errors are swallowed in the same way.
- **Accepting** sets the URL field and runs the existing Analyse action. From there everything is unchanged (details page, Download into the Download queue).
- **Versioning:** bump VERSION to 1.3.0 and tag `v1.3.0`.

## Testing Decisions

- **A good test** checks only what the user sees: whether the banner is revealed and what the URL field contains, never the seen-set.
- **GUI seam (the existing smoke script):** with Clipboard watch on, put an http link on the display clipboard and trigger the window's active-state change. Then check that:
  1. the banner is revealed and shows the link;
  2. dismissing it and triggering focus again does not reveal it;
  3. a new link reveals it again, and "Analyse" fills the field and reaches the analysing or details page;
  4. plain text does not reveal it;
  5. with the setting off, nothing is revealed.
- **No new unit test:** the only logic beyond GTK wiring is the URL check, which Core's tests already cover.
- **Manual checklist:** on Wayland, copy a link in a browser, switch to the app, and check the prompt appears. Switch away and back and check it does not appear again.

## Out of Scope

- Noticing copies while the app is unfocused or closed, including through desktop notifications, a tray icon or a background service.
- Analysing a link before the user accepts in order to decide whether it "has a video".
- Watching the primary (middle-click) selection.
- Queuing a download automatically without the details page.

## Further Notes

- Decisions come from the grilling session of 2026-12-03 (Q7, Q8, Q11, Q19).
- If a future desktop offers a background clipboard portal, the focus trigger is the one place to change.
