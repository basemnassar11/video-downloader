# 02: Go public

Spec: [spec.md](../spec.md)

**What to build:** Anyone on the internet can find, read, clone and install the app: the repo is public, tagged with topics, shows its MIT license, and its v1.11.0 `.deb` downloads without signing in.

**Blocked by:** 01 (Ready the repo for strangers)

**Status:** ready-for-agent

- [ ] The developer has said "go" in the conversation after seeing ticket 01's diff; do nothing below without it
- [ ] Ticket 01's commit is pushed to `main`
- [ ] The topics gnome, gtk4, libadwaita, yt-dlp, linux and python are on the repo; its name and description are unchanged
- [ ] `gh repo view --json visibility` reports PUBLIC
- [ ] `gh repo view --json licenseInfo` reports MIT
- [ ] The README's screenshot renders on GitHub
- [ ] The v1.11.0 release `.deb` downloads anonymously (no auth)
