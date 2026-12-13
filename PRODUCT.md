# Product

<!-- impeccable:product-schema 1 -->

## Platform

desktop: native GNOME (GTK4 + libadwaita), Linux. Not one of Impeccable's built-in values (web/ios/android/adaptive); follow the GNOME Human Interface Guidelines and libadwaita patterns, not web or mobile conventions.

## Users

Linux/GNOME users who want a video saved without a terminal. They paste a link to a page that has a video on it and want that video saved, without opening a terminal or picking through yt-dlp output. The app is open source; the developer is still its main daily user.

## Product Purpose

Paste a Page URL, pick a Format, download the page's Primary video; or paste a site and press Surprise me to be offered a random Surprise pick (a video of ten minutes or more) to download or skip. Success: the right video lands in the Save folder in the chosen Format with no detours.

## Positioning

It finds the one Primary video a page is about, never ads, thumbnails or unrelated embeds. When the Engine (yt-dlp) cannot extract it, the Fallback scan looks through the page's embedded player iframes and, if needed, its rendered DOM via an installed Chromium browser (see `docs/adr/0001-headless-chromium-fallback-render.md`).

## Operating Context

- A small window (640×640 default) on a GNOME desktop, used alongside a browser: copy a link, switch to the app, paste, press Enter.
- Downloads run in a Download queue; Parallel downloads lets up to three run at once.
- Find video analyses the pasted Page URL and offers its Primary video; Enter in the link field runs it.
- Surprise me finds a Surprise pick from random Candidate pages on the same site, offered to download or skip, never downloaded automatically.
- Installed as a .deb (`./install.sh`); the app keeps its own copy of yt-dlp in `~/.local/share/video-downloader/`, updated from "Update engine" in the menu.

## Capabilities and Constraints

- Terminology is fixed by `GLOSSARY.md`; UI copy uses its words.
- `app.py` is presentation only; Core (`core.py` and friends) stays stdlib-only with no GTK dependency.
- Runtime needs: the `Depends:` line in `packaging/build-deb.sh`; a Chromium-family browser is optional.

## Brand Commitments

- Name: Video Downloader. App ID `io.github.videodownloader.VideoDownloader`, icon at `packaging/io.github.videodownloader.VideoDownloader.svg`.
- Voice: short, plain, imperative ("Paste a page link", "Find video", "Surprise me", "Looking for a video…", "Added to downloads").

## Evidence on Hand

None beyond the app itself. No users, testimonials or metrics; do not invent them.

## Product Principles

1. The Primary video, not every video: accuracy of what gets found beats breadth of options.
2. Native first: stock libadwaita widgets and GNOME HIG behaviour over custom chrome.
3. Nothing happens without the user's say: no automatic downloads, prompts are dismissable.
4. Failures explain themselves and offer the next step (Retry, the error's own action).
