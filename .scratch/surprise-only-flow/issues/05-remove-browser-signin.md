# 05: Remove Browser sign-in from Core and packaging

**What to build:** Browser sign-in has no way in after 04, so Core and the package stop carrying it. Spec: `.scratch/surprise-only-flow/spec.md`. Commit without a VERSION bump.

**Blocked by:** 04

**Status:** ready-for-agent

- [ ] Core has no browser detection, no browser-name table, no `browser_signin_failed` category or pattern, and analysis has no `browser` parameter; the request context has no browser field
- [ ] `login_required` remains (a candidate can still raise it inside the search)
- [ ] The sign-in offline tests and any Core tests of browser detection are deleted; the remaining offline tests pass
- [ ] The `python3-secretstorage` package dependency is removed
- [ ] ADR 0002's status is "Superseded by 0003"
- [ ] GLOSSARY: Browser sign-in removed
