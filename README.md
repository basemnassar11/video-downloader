# Video Downloader

Paste a web page link, press Find video (or Enter), pick a Format, download the page's Primary video. Or press Surprise me to be offered a random video of 10 minutes or more from the site. GTK4/libadwaita over yt-dlp + ffmpeg.

- **Install:** `./install.sh` (builds the .deb and installs it with apt). Uninstall: `sudo apt remove video-downloader`.
- **Run from the repo:** `python3 app.py` (needs `python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 ffmpeg`).
- **Build the .deb only:** `sh packaging/build-deb.sh` → `dist/`.
- **Tests:** `python3 -m unittest` (offline; needs `yt-dlp` and `ffmpeg` on PATH).

On first run the app downloads its own copy of yt-dlp into `~/.local/share/video-downloader/`; "Update engine" in the menu updates it.
