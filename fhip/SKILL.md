---
name: fhip
description: "Universal-stack mode of /ship: the same post-clarification build (spec, tickets, build, review, verify, deliver), with every stack fact supplied by the project profile (docs/agents/acceptance.md) instead of baked-in assumptions. Ignition of the post-clarification build — invoke only on the user's explicit request; never on your own initiative."
argument-hint: "Nothing — fhip the current conversation"
---

# Fhip

Run `/ship` exactly as written, with three substitutions:

1. **Namespace**: `fhip` / `fhip/` / `../.fhip-worktrees/` wherever ship says `ship` / `ship/` / `../.ship-worktrees/`.
2. **Preflight, one addition**: `docs/agents/acceptance.md` missing or missing key facts → call the Skill tool with `survey`; it writes the profile and narrates — no interruption.
3. **Acceptance**: ship's **Accept** step delegates `verify` (`/Users/lok/.agents/skills/verify/SKILL.md`) instead of `accept` — seam-by-seam against the profile's registrations rather than accept's HTTP-replay-plus-style-pass. Call the Skill tool for `verify` directly in this session; it is a skill, not a subagent — do not spawn an acceptor-type subagent. The run-it-only-when-reachable judgment is unchanged.
