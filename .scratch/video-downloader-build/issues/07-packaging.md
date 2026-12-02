# 07: .deb package and one-command install

Spec: [Video Downloader spec](../../video-downloader/spec.md)

**What to build:** A build script in the repo produces a .deb with `dpkg-deb`. Depends: python3, python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1, ffmpeg. The package installs the app code in a private lib directory, a launcher on PATH, a .desktop entry and an icon, so the app appears in the applications menu. The Engine is not shipped in the package; it is fetched on first run. A one-command install script builds the .deb and installs it with apt, which pulls in its dependencies. Uninstalling removes everything from system directories.

**Blocked by:** 02

**Status:** done

**Decision note:** Map decision ticket "Packaging layout and install script" may refine paths and names.

- [x] `dpkg-deb --info` and `--contents` show the expected Depends and files
- [x] In a clean Ubuntu 26.04 container, the install script installs the package and the launcher starts the app (or at least imports cleanly when headless)
- [x] The app shows up in the applications menu with its icon
- [x] `apt remove` leaves no files in system directories
