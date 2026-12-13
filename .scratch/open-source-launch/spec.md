# Spec: Open-source the app and announce it on LinkedIn

Status: ready-for-agent

## Problem Statement

Video Downloader is a finished, released GNOME app (v1.11.0, a `.deb` on GitHub Releases), but nobody else can see or use it. The GitHub repo is private and has no license, so even if it were opened, nobody would be allowed to reuse it. The README assumes you already cloned the repo. It does not say how a stranger installs the app, what it builds on, or how to use it responsibly. `PRODUCT.md` still says the only user is the developer. The repo also carries two copies of the same 41 vendored agent skills, which would confuse a newcomer. The developer wants to publish the project and announce it on LinkedIn, but has no post written.

## Solution

Prepare the repo for strangers in one commit: add an MIT license, rewrite the README for someone who has never seen the project, update who `PRODUCT.md` says the product is for, and set the repo topics. Show the developer the diff. Only after the developer explicitly says "go" does the repo become public. Separately, write a LinkedIn post (English, first person, 150–250 words) for the developer to paste and publish under their own name. It opens with what the app does (paste a Page URL, get its Primary video) and then tells how it was built with Claude Code.

## User Stories

1. As a Linux/GNOME user who found the repo, I want to see a screenshot at the top of the README, so that I know what the app looks like before installing it.
2. As a Linux/GNOME user, I want one-line install instructions that use the `.deb` from the Releases page, so that I can install without cloning or building.
3. As a Linux/GNOME user, I want the `apt install` command and its dependencies spelled out, so that the install does not fail on a missing package.
4. As a Linux/GNOME user, I want to know the app downloads its own copy of the Engine on first run, so that I'm not surprised by a network download.
5. As a Linux/GNOME user, I want a short description of Find video and Surprise me, so that I know the two ways to use the app.
6. As a user, I want a responsible-use note saying I must follow each site's terms and copyright, so that I know what I'm responsible for.
7. As a privacy-conscious user, I want the README to say the app never reads my browser cookies, so that I can trust the app with my browser profile.
8. As a developer browsing GitHub, I want a LICENSE file, so that I know I may reuse, fork and modify the code.
9. As a developer, I want the README to name the license, so that I can see it without opening another file.
10. As a developer, I want credits to yt-dlp and ffmpeg, so that I know which upstream projects the app depends on.
11. As a developer reading the vendored agent skills, I want the README to say they keep their own licenses (MIT for mattpocock/skills, Apache-2.0 for pbakaus/impeccable), so that I don't assume the app's license covers them.
12. As a developer, I want only one copy of the vendored skills, so that I'm not confused by two identical folders.
13. As a developer curious how the app was built, I want the `.scratch/` issues and specs, the ADRs, the glossary and AGENTS.md to stay public, so that I can follow the agent-driven process from issue to release.
14. As a developer, I want the full git history kept, so that I can see how the app grew commit by commit and version by version.
15. As a developer who wants to contribute, I want the README to keep the run-from-repo, build-the-.deb and run-the-tests instructions, so that I can work on the code.
16. As someone searching GitHub, I want the repo to carry the topics gnome, gtk4, libadwaita, yt-dlp, linux and python, so that I can find it.
17. As the developer, I want `PRODUCT.md` to describe the real audience (Linux/GNOME users who want a video saved without a terminal), so that future design decisions aim at them.
18. As the developer, I want to review the full diff before anything becomes public, so that nothing I don't want published leaks out.
19. As the developer, I want the visibility change to happen only on my explicit "go", so that an irreversible step is never taken for me.
20. As the developer, I want no version bump or release for this work, so that the version history stays tied to app changes.
21. As the developer, I want a ready-to-paste LinkedIn post, so that I can announce the project without writing it from scratch.
22. As a LinkedIn reader, I want the post's opening line to say what the app does, so that I know at a glance whether it's for me.
23. As a LinkedIn reader interested in AI-assisted development, I want the post to explain how the app was built with Claude Code (issues, ADRs, a glossary, GUI smoke tests, 100+ commits up to v1.11.0), so that I learn something I can reuse.
24. As a LinkedIn reader, I want the post to credit yt-dlp, so that the upstream work gets recognised.
25. As a LinkedIn reader, I want a link to the repo and a screenshot in the post, so that I can try the app straight away.
26. As the developer, I want the post to end with #opensource #linux #gnome, so that it reaches the right audience without hashtag spam.

## Implementation Decisions

- **License**: MIT, copyright the developer, year 2026. The app's dependencies do not constrain this: yt-dlp is Unlicense, PyGObject is LGPL, and ffmpeg runs as a separate program.
- **History**: published unchanged. No squash, no author rewrite.
- **Vendored skills**: stay as they are. The real files live under the `.agents` skills folder and the `.claude` skills entries are symlinks to them, so neither folder is a duplicate (an earlier draft deleted `.agents`, which left every skill as a dangling link). Each vendored skill keeps its own upstream license, and the README says so.
- **README** is restructured for strangers, in this order: one-line pitch, screenshot, Install (Releases `.deb` + `apt install` line + dependencies), Use (Find video, Surprise me, Save folder, Download queue), Responsible use (site terms and copyright; the app never reads browser cookies, per ADR 0003), Run from source / Build / Tests (the existing content), How it's built (short pointer to `AGENTS.md`, `GLOSSARY.md`, `docs/adr/` and `.scratch/`), Credits (yt-dlp, ffmpeg, vendored skills and their licenses), License (MIT). Use the glossary terms throughout (Page URL, Primary video, Format, Engine, Save folder, Surprise pick).
- **Screenshot**: the paste screen with Find video beside Surprise me, taken from a fresh `tools/gui_smoke.py` run and committed under `docs/`. The same image goes in the post.
- **PRODUCT.md**: the Users section changes to Linux/GNOME users who want a video saved without a terminal. The rest of the file is unchanged.
- **Repo metadata**: keep the name and description; add the six topics with `gh repo edit --add-topic`.
- **Versioning**: no bump to `VERSION`, no tag, no release. None of this changes the app, and v1.11.0 stays the latest release.
- **Ordering**: (1) commit the prep work on `main`, (2) show the developer the diff, (3) push, add the topics and switch visibility to public only after the developer's explicit "go". Making the repo public cannot really be undone, because forks and caches survive.
- **The pre-commit token cap** applies: if the README rewrite pushes a staged file near 5,000 tokens, keep it shorter rather than splitting it.
- **LinkedIn post**: delivered as text in the reply plus the screenshot path. The agent never posts it. It names Claude Code and credits yt-dlp.

## Testing Decisions

- There is no app behaviour change, so no new automated test. The seam is the existing suite: `python3 -m unittest` must pass unchanged, and the pre-commit hook must accept the commit.
- `tools/gui_smoke.py` is run only to produce the screenshot. Its existing flows serve as prior art; it needs no new smoke flow.
- Manual checks before asking for "go": the README renders on GitHub's preview (relative image path resolves), every link in the README points to a file that exists in the repo, `LICENSE` is detected by `gh repo view --json licenseInfo` after push, and every `.claude` skills symlink resolves.
- After "go": `gh repo view --json visibility` reports PUBLIC, and the v1.11.0 release `.deb` downloads anonymously.

## Out of Scope

- Flathub packaging, CONTRIBUTING.md, issue/PR templates, CI.
- Renaming the repo or the package.
- Rewriting git history or the author email.
- Any change to app code, `VERSION`, tags or releases.
- Posting to LinkedIn on the developer's behalf.

## Further Notes

- Decisions came from a grilling session on 2026-12-13; every recommendation was accepted.
- ADR 0003 (which superseded ADR 0002 and removed Browser sign-in) is the source for the cookie wording: the app never reads browser cookies.
- No new glossary terms and no ADR. Choosing MIT is easy to change later and not surprising.
