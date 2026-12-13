# 01: Ready the repo for strangers

Spec: [spec.md](../spec.md)

**What to build:** A stranger who opens the repo sees what the app looks like, how to install it from Releases, how to use Find video and Surprise me, how to use it responsibly, and under what license, all in one local commit that the developer reviews before anything is published.

**Blocked by:** None (can start immediately)

**Status:** done

- [ ] An MIT LICENSE (2026, the developer) is at the repo root
- [ ] The duplicate `.agents` skills copy is no longer tracked; the `.claude` skills and the skills lock file stay
- [ ] A screenshot of the paste screen (Find video beside Surprise me), from a fresh `tools/gui_smoke.py` run, is committed under `docs/`
- [ ] The README is rewritten in this order: pitch, screenshot, Install (Releases `.deb` + `apt install` + dependencies), Use, Responsible use (site terms and copyright; the app never reads browser cookies, per ADR 0003), Run from source / Build / Tests, How it's built, Credits (yt-dlp, ffmpeg, vendored skills with their MIT/Apache-2.0 licenses), License
- [ ] The README uses glossary terms (Page URL, Primary video, Format, Engine, Save folder, Surprise pick), and every relative link and image in it resolves to a tracked file
- [ ] The Users section of `PRODUCT.md` says Linux/GNOME users who want a video saved without a terminal; the rest is unchanged
- [ ] No change to app code, `VERSION`, tags or releases
- [ ] `python3 -m unittest` passes and the pre-commit hook accepts the commit
- [ ] The commit is on `main`, not pushed, and its diff is shown to the developer
