I just open-sourced Video Downloader, a small GNOME app for Linux.

Paste a page link and it saves that page's main video. Not the ads, not the thumbnails, just the video the page is about. Or paste a site's link, press "Surprise me", and it offers you a random video of ten minutes or more from that site.

The more interesting part for me is how it was built. I made it with Claude Code, and I treated the agent like a teammate, not a code generator:

• Every feature began as a markdown issue and spec in the repo (21 of them)
• Decisions that would surprise a future reader became ADRs
• One glossary, so "Primary video" or "Save folder" means the same thing in the code, the UI and the specs
• A GUI smoke test drives every screen of the real window and saves a screenshot of each state
• A pre-commit hook caps file size, so no file grows too big for an agent to read in one go

That's 100+ commits up to v1.11.0, each change versioned and released as a .deb.

All of that process is public in the repo, next to the code. The heavy lifting is done by yt-dlp, which deserves all the credit for extraction.

MIT licensed. Install the .deb from Releases, or read how it was built:
https://github.com/basemnassar11/video-downloader

#opensource #linux #gnome
