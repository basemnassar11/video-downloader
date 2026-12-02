# Map: Video Downloader (Ubuntu desktop app)

Label: wayfinder:map

## Destination

A spec at `.scratch/video-downloader/spec.md` plus `ready-for-agent` implementation tickets, enough for an agent to build the app (GTK4 + libadwaita, yt-dlp + ffmpeg, installable as a .deb / one-command script) without further decisions.

## Notes

- Domain: Python 3 desktop app on Ubuntu 26.04 (Python 3.14, GTK 4.22, libadwaita 1.9 present; yt-dlp + ffmpeg available).
- Grilling tickets: call the Skill tool for "grilling" and "domain-modeling". Research tickets: "research". Use GLOSSARY.md vocabulary.
- Standing preferences: ponytail mode, smallest thing that works; planning only, no implementation inside this map.
- Charting decisions (from the charting session, 2026-12-02):
  - GUI: GTK4 + libadwaita (already on system; PyQt6 rejected).
  - Engine: private, app-updatable yt-dlp copy (apt one goes stale); *how* is ticket 01.
  - Primary video: yt-dlp result first, then a Fallback scan with a simple heuristic; no headless browser.
  - Single video only (playlist URL → one entry).
  - Login/protected content: clear error only in v1.
  - Install: .deb built with dpkg-deb + one-line install script.
  - One download at a time, cancellable.

## Decisions so far

<!-- one line per resolved ticket: [title](issues/NN-slug.md): gist -->

## Not yet specified

- Cookies-from-browser for login-only content (yt-dlp supports it; revisit once the error taxonomy settles).
- Settings persistence: remembered save folder, filename template, overwrite behaviour on existing file.
- Testing strategy: which parts get automated checks (format mapping, fallback scan, error mapping) vs manual GUI checks.
- Desktop integration details: icon, .desktop entry, app id, clipboard URL auto-paste.
- How the spec gets sliced into implementation tickets (falls out once architecture and UI are decided).

## Out of scope

- Headless-browser page rendering for video detection.
- Playlist / multi-video downloads.
- Download queue / concurrent downloads.
- Flatpak / Snap packaging.
- DRM-protected content (error only, never circumvented).
