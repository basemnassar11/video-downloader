# 05: Release 1.12.0

**What to build:** Audio only and Local conversion ship together as 1.12.0: one version bump and one tag for the whole feature, so the user-facing change has one version. No GitHub release or `.deb` unless asked (see AGENTS.md, Releases).

Spec: `.scratch/audio-only-local-conversion/spec.md` (Version and docs).

**Blocked by:** 02 (Audio only switch on the details page), 04 (M4A for Local conversion)

**Status:** ready-for-agent

- [ ] `VERSION` in Core is 1.12.0, and the commit is tagged `v1.12.0`
- [ ] The offline suite passes, and the full GUI smoke passes, with its PNGs reviewed for the Audio only switch, the convert page and a conversion row
- [ ] The spec and these tickets are marked done
