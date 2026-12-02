#!/bin/sh
# One-command install: ./install.sh   (uninstall: sudo apt remove video-downloader)
set -eu
cd "$(dirname "$0")"
rm -rf dist && sh packaging/build-deb.sh
sudo apt-get install -y ./dist/video-downloader_*_all.deb
