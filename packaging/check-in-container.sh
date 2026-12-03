#!/bin/sh
# Install the .deb in a clean Ubuntu 26.04 container, check the files and the app import, then remove it
# and check nothing is left. Run after any change to packaging/ or install.sh. Needs docker and network.
# The steps themselves are in container-steps.sh.
set -eu
cd "$(dirname "$0")/.."
# The check is about installing, not releasing: it builds without git, so it runs before the
# v<VERSION> tag exists and from a worktree (whose .git points outside the mount).
docker run --rm -v "$PWD:/src:ro" -e VDL_UNTAGGED=1 ubuntu:26.04 sh /src/packaging/container-steps.sh
