# Video Downloader

A GNOME app for Linux: paste a web page link and save the page's main video, without opening a terminal. Built with GTK4/libadwaita on top of [yt-dlp](https://github.com/yt-dlp/yt-dlp) and [ffmpeg](https://ffmpeg.org/).

![The paste screen: a link field, Find video and Surprise me](docs/screenshot.png)

## Install

Download the latest `.deb` from [Releases](https://github.com/basemnassar11/video-downloader/releases/latest), then:

```sh
sudo apt install ./video-downloader_*_all.deb
```

It pulls in `python3-gi`, GTK 4, libadwaita 1 and `ffmpeg`. On first run the app downloads its own copy of yt-dlp (the Engine) into `~/.local/share/video-downloader/`; **Update engine** in the menu updates it. Uninstall with `sudo apt remove video-downloader`.

## Use

- **Find video**: paste a Page URL and press Find video (or Enter). The app finds the page's Primary video (the one the page is about, never ads or unrelated clips), lists its Formats (including audio-only), and saves your pick to the Save folder.
- **Surprise me**: paste a site's link instead and get a random Surprise pick: a video of ten minutes or more from that site, to download or skip. If none turns up, it says why each try missed.
- **Audio only**: a switch on the details page that lists only Audio-only formats, with MP3 pre-selected. The app remembers it, and it is greyed out for a video with no sound.
- **Convert a file…**: on the paste screen, pick a video or audio file on this computer and save its sound as MP3 or M4A in the Save folder. The original is never changed, and an AAC sound goes into M4A unchanged.
- Downloads go into a Download queue; you can cancel or retry each one, and let up to three run at once.
- When yt-dlp can't extract a video, a Fallback scan looks through the page's embedded players and, if Chrome, Chromium or Brave is installed, its rendered page.

## Responsible use

Download only videos you have the right to save, and follow each site's terms and copyright. The app never reads your browser's cookies or sign-ins.

## Run from source

- **Run:** `python3 app.py` (needs `python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 ffmpeg`).
- **Build and install the .deb:** `./install.sh`. Only build it: `sh packaging/build-deb.sh` → `dist/`.
- **Tests:** `python3 -m unittest` (offline; needs `yt-dlp` and `ffmpeg` on PATH). GUI check: `python3 tools/gui_smoke.py <png-dir>` (needs a display).

## How it's built

Built with [Claude Code](https://claude.com/claude-code), working from local markdown issues and specs in [`.scratch/`](.scratch/), decisions recorded as ADRs in [`docs/adr/`](docs/adr/), one vocabulary in [`GLOSSARY.md`](GLOSSARY.md), and the agent's working rules in [`AGENTS.md`](AGENTS.md).

## Credits

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense) does the extraction and downloading; [ffmpeg](https://ffmpeg.org/) merges and converts streams.
- The agent skills in `.agents/skills/` (linked into `.claude/skills/`) are vendored from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT) and [pbakaus/impeccable](https://github.com/pbakaus/impeccable) (Apache-2.0), and keep their own licenses.

## License

[MIT](LICENSE)
