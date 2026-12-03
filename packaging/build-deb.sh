#!/bin/sh
# Builds dist/video-downloader_<version>_all.deb from the repo.
set -eu
umask 022
cd "$(dirname "$0")/.."
VERSION=$(python3 -c 'import core; print(core.VERSION)')
if ! git rev-parse --verify "v$VERSION^{commit}" >/dev/null 2>&1; then
  echo "build-deb: missing git tag v$VERSION (run: git tag v$VERSION)" >&2
  exit 1
fi
ID=io.github.videodownloader.VideoDownloader
ROOT=$(mktemp -d)
chmod 755 "$ROOT"
trap 'rm -rf "$ROOT"' EXIT

install -Dm644 core.py "$ROOT/usr/lib/video-downloader/core.py"
install -Dm644 formats.py "$ROOT/usr/lib/video-downloader/formats.py"
install -Dm644 fallback.py "$ROOT/usr/lib/video-downloader/fallback.py"
install -Dm644 pages.py "$ROOT/usr/lib/video-downloader/pages.py"
install -Dm644 download_queue.py "$ROOT/usr/lib/video-downloader/download_queue.py"
install -Dm644 background.py "$ROOT/usr/lib/video-downloader/background.py"
install -Dm644 discovery.py "$ROOT/usr/lib/video-downloader/discovery.py"
install -Dm644 surprise.py "$ROOT/usr/lib/video-downloader/surprise.py"
install -Dm644 clipwatch.py "$ROOT/usr/lib/video-downloader/clipwatch.py"
install -Dm644 downloads_page.py "$ROOT/usr/lib/video-downloader/downloads_page.py"
install -Dm644 app.py "$ROOT/usr/lib/video-downloader/app.py"
python3 -I -c "import sys; sys.path.insert(0, '$ROOT/usr/lib/video-downloader'); import core"
install -Dm644 "packaging/$ID.desktop" "$ROOT/usr/share/applications/$ID.desktop"
install -Dm644 "packaging/$ID.svg" "$ROOT/usr/share/icons/hicolor/scalable/apps/$ID.svg"
mkdir -p "$ROOT/usr/bin" "$ROOT/DEBIAN"
printf '#!/bin/sh\nexec python3 /usr/lib/video-downloader/app.py "$@"\n' > "$ROOT/usr/bin/video-downloader"
chmod 755 "$ROOT/usr/bin/video-downloader"
cat > "$ROOT/DEBIAN/control" <<CONTROL
Package: video-downloader
Version: $VERSION
Architecture: all
Maintainer: Video Downloader <noreply@localhost>
Depends: python3, python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1, ffmpeg
Section: video
Priority: optional
Description: Download the main video from a web page
 Paste a page link, pick a format and save the video. Uses a private,
 self-updating copy of yt-dlp (fetched on first run) and ffmpeg.
CONTROL

mkdir -p dist
dpkg-deb --root-owner-group --build "$ROOT" "dist/video-downloader_${VERSION}_all.deb"
