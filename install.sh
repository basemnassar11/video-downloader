#!/bin/sh
# One-command install: ./install.sh   (uninstall: sudo apt remove video-downloader)
set -eu
cd "$(dirname "$0")"
sh packaging/build-deb.sh
sudo apt-get install -y "./dist/video-downloader_1.0.0_all.deb"
