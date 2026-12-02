# How to ship and self-update a private yt-dlp

Type: research
Status: open
Blocked by: none
Map: [Video Downloader](../map.md)

## Question

How should a .deb ship a private yt-dlp copy that the app can update without root? Compare: the official zipapp/standalone binary in ~/.local/share/<app>, a pip venv, and pip --target. Cover: where it lives, how the app updates it (yt-dlp -U vs pip), whether the app then drives it as a subprocess or imports it, signature/integrity of updates, and what to do on first run before the engine exists. Recommend one.
