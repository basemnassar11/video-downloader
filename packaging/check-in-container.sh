#!/bin/sh
# Install the .deb in a clean Ubuntu 26.04 container, check the files and the app import, then remove it
# and check nothing is left. Run after any change to packaging/ or install.sh. Needs docker and network.
set -eu
cd "$(dirname "$0")/.."
docker run --rm -v "$PWD:/src:ro" ubuntu:26.04 sh -c '
set -eu
cp -r /src /tmp/repo && cd /tmp/repo && rm -rf dist
apt-get update -qq >/dev/null && apt-get install -y -qq sudo git >/dev/null 2>&1
./install.sh >/tmp/install.log 2>&1 || { tail -20 /tmp/install.log; exit 1; }
command -v video-downloader
python3 -c "import sys; sys.path.insert(0, \"/usr/lib/video-downloader\"); import app"
python3 -c "import secretstorage"  # the Engine needs it to read the Chrome cookie key from the keyring
dpkg -L video-downloader | grep -E "\.(py|desktop|svg)$|/usr/bin/video-downloader$" > /tmp/files
cat /tmp/files
apt-get remove -y -qq video-downloader >/dev/null 2>&1
left=$(while read -r f; do [ ! -e "$f" ] || echo "$f"; done < /tmp/files)
[ -z "$left" ] || { echo "left after remove: $left"; exit 1; }
echo "PASS: installs, imports, removes cleanly"
'
