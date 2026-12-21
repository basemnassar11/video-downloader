# 04: M4A for Local conversion

**What to build:** The "Convert to" group's M4A row works. A Local conversion to M4A copies the sound unchanged when the source audio is already AAC, which is fast and lossless. Any other sound is encoded as AAC at 192 kbit/s. The finished file is "name.m4a" in the Save folder, or "name (2).m4a" when that name is taken, including when converting an `.m4a` that sits in the Save folder itself. The Downloads row reads "Audio · M4A (converted)". MP3 stays the pre-selected choice and isn't remembered. README gets its Local conversion bullet.

Spec: `.scratch/audio-only-local-conversion/spec.md` (Local conversion; user stories 25, 43, 46, 47).

**Blocked by:** 03 (Convert a file to MP3, end to end)

**Status:** ready-for-agent

- [ ] The M4A row on the convert page is sensitive; MP3 stays selected by default
- [ ] M4A from an AAC source is a stream copy, and from a non-AAC source (e.g. MP3) is AAC at 192k; the offline test checks the output codec and that both finish
- [ ] Converting an `.m4a` that is in the Save folder gives "name (2).m4a" and leaves the source untouched
- [ ] The row reads "Audio · M4A (converted)"
- [ ] The convert GUI smoke also converts to M4A; the full GUI smoke passes before commit
- [ ] README: one bullet under Use for Local conversion
- [ ] No `VERSION` bump (that's ticket 05)
