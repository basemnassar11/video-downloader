# 06: Declared searcher, real 10-minute rule in the smoke check, ADR 0004, Miss

**What to build:** The Window's constructor declares the Surprise searcher it holds. The GUI smoke check's fake search keeps the real 10-minute minimum, and its fake videos are long enough to pass it. Add ADR 0004, "No headless Surprise flow controller": the GUI smoke check drives every screen, a controller module costs more than it saves in an app of about 3,000 lines, and the cheap parts are done instead. Revisit it if the Surprise flow gains states the smoke check can't reach. Add **Miss** to the glossary. Set the spec's Status to done. Spec: `.scratch/architecture-deepening/spec.md`.

**Blocked by:** 05

**Status:** ready-for-agent

- [ ] The Window's constructor sets the searcher to None
- [ ] The GUI smoke check no longer sets the minimum duration to 0, and it passes
- [ ] `docs/adr/0004-no-headless-surprise-flow-controller.md` in the format of the existing ADRs (title, decision, Considered Options, Consequences)
- [ ] GLOSSARY **Miss**: "A Candidate page that uses up one Surprise try without giving a Surprise pick. A missing Engine ends the search at once; an outdated Engine or a network failure ends it only when every try failed that way."
- [ ] All offline tests pass; every staged file is under the cap
- [ ] `VERSION = "1.6.6"`, tagged `v1.6.6`; the spec's Status is done
