#!/bin/sh
# Install the .deb in a clean Ubuntu 26.04 container, check the files and the app import, then remove it
# and check nothing is left. Run after any change to packaging/ or install.sh. Needs docker and network.
# The steps themselves are in container-steps.sh.
set -eu
cd "$(dirname "$0")/.."
docker run --rm -v "$PWD:/src:ro" ubuntu:26.04 sh /src/packaging/container-steps.sh
