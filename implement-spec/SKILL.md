---
name: implement-spec
description: "Implement the result of /to-spec and /to-tickets in code. Mid-chain step of the /ship workflow — invoke only within that chain or on explicit user request; never on your own initiative."
---

You have been provided a spec. This spec should have tickets associated with it, describing how to implement the spec.

The issue tracker should have been provided to you. If not, tell the user to run `/setup-matt-pocock-skills`.

The goal is the entire spec implemented on a single **integration branch**, with every ticket resolved the way the issue tracker closes work.

The tickets are not a list of steps. They are a **task graph** with blocking relationships between them. This means there is always a **frontier** of tickets which are ready to be grabbed.

Communication to and from subagents should be sparse. Communicate primarily through **context pointers**: to the spec, tickets, research notes, and previous commits. Don't duplicate information already available via pointers.

Each ticket runs in one of two venues, chosen by the user after ticketing (default: this session):

- **local** — an implementer subagent in this session;
- **external** — an agent in another session, started by the user copying the ticket's prompt.

Both venues get the same **prompt file** and write the same **report**. The prompt is the delegation contract; the report is the completion signal. External work is never merged by its agent and never trusted as evidence: this session merges and verifies.

**Implementer subagents** should be run in the background where possible for maximum concurrency.

## Steps

1. Read the spec and tickets to understand the task graph. If a venue plan was given (by `/ship` after ticketing), use it; otherwise every ticket is `local`.

2. (optional) Use an **exploration subagent** to conduct any exploration required by the tickets - relevant codebase files or external documentation. Ensure the exploration subagent can save files - it should save its markdown notes in a directory outside the repo, accessible by all future subagents. This lets **implementer subagents** focus on implementation rather than exploration.

3. Create the integration branch. When invoked inside a ship worktree — the usual case under `/ship` — the worktree's own branch (e.g. `ship/<slug>`) already **is** the integration branch: use it, don't create another. If the issue tracker closes work through PRs, or the user asks for one, open a draft PR after the first merge in step 7 (a branch with no commits ahead of main can't open one), marked as closing the spec and tickets.

4. Create each ticket's worktree and branch when the ticket is dispatched (step 6), from the current integration tip: `../.ship-worktrees/<ship-slug>/<repo>-t<n>`, branch `ship/<ship-slug>-t<n>`. Prompt files may name the path up front; the worktree exists only at dispatch. The run owns these paths; clean them up in the last step.

5. Write one prompt file per ticket under `.scratch/<feature-slug>/prompts/<NN>-<slug>.md`, all of them up front, using the template below and the venue plan. Copy the `When done:` paragraph from the template verbatim into every prompt; never rewrite it or add a merge instruction. All `.scratch` paths in a prompt (spec, ticket, report) are absolute paths under the ship worktree's `.scratch/<feature-slug>/`; the ticket worktree holds only code. A prompt may be written for a blocked ticket, but it is not handed out until the frontier reaches it.

6. Dispatch the frontier. For each ready ticket, create its worktree and branch first (step 4), then:
   - **local**: spawn an implementer subagent (`subagent_type: implementer`) in the background with the prompt file's contents. It works in the ticket worktree, drives `/tdd` (deciding anything the ticket doesn't ask for by analysis rather than reflex — proportionate machinery carries a one-line why in its report; if the Skill call fails, have it Read `/Users/lok/.agents/skills/tdd/SKILL.md` and follow it), commits on the ticket branch, and writes its report. It does not merge.
   - **external**: print the prompt file in the session for the user to copy; spawn nothing. Start one background shell watcher over `.scratch/<feature-slug>/reports/` that exits when a new expected report appears and contains `STATUS:` — zero model tokens while it waits — with a 30–60 minute timeout that reports "not done" rather than waiting forever.

   Set the prompt's `status` to `handed-off` when the ticket is dispatched or the prompt is printed.

7. On completion — the subagent's notification (local) or the watcher's report (external) — read the report, merge the ticket branch into the integration branch with a **merger subagent** (mechanical conflicts it resolves; semantic or schema conflicts stop the run), verify the ticket's acceptance criteria in this session (HTTP replay / screenshot through the same seams `/accept` uses; a report is a clue, not evidence), close the ticket, and unlock the frontier. Update the prompt's `status` to `done` or `failed`.

8. An external-venue ticket that reports `FAILED`/`BLOCKED` or fails verification stops the whole run: report the failure and its report path; do not retry. Local tickets keep `/ship`'s failure budget.

9. If the frontier changed, dispatch the newly ready tickets (back to step 6).

10. Once all tickets are complete, call the Skill tool with `code-review` on the integration branch. Fix all issues raised by the code review in a single **implementer subagent**.

11. If a draft PR exists, mark it ready for review. Otherwise, resolve each ticket the way the issue tracker closes work, and report the integration branch.

12. Clean up all ticket worktrees.

## Resuming

A run can resume in a new session. Read `.scratch/<feature-slug>/prompts/` and `.scratch/<feature-slug>/reports/`: `status: done` has been verified and closed; `status: handed-off` with a report is ready to collect (merge, verify, close); `status: handed-off` without a report is still in flight — wait for it or report it as not done; `status: ready` on the frontier is ready to dispatch or hand out. Continue from these artifacts; there is no other state file.

## Prompt file

<template>

---
ticket: <NN>
venue: local | external
status: ready
branch: ship/<ship-slug>-t<NN>
worktree: <absolute path>
blocked_by: [<NN>, ...]
---

You are implementing ticket <NN> (<title>) of the spec at <absolute spec path>.

Make code changes only in <absolute worktree path>, on branch <branch>; you may read and write the named spec, ticket, and report files outside it. The branch is already created from the integration branch <integration branch>; do not create, switch, or rebase branches.

Read:
- the spec: <absolute spec path>
- your ticket: <absolute ticket path>
- the TDD workflow: /Users/lok/.agents/skills/tdd/SKILL.md (read and follow it; if the Skill tool is unavailable, follow the file directly)

Implement the ticket. Do not read or implement other tickets. Do not touch files outside this ticket's scope.

Before starting, confirm every blocked_by ticket is already merged into <integration branch>; if not, stop and report BLOCKED.

When done: commit on <branch>. Do not merge in either direction, do not push. As your last action, write <absolute reports path> even on failure:
STATUS: DONE | BLOCKED | FAILED
## Commits
## What changed
## Tests (command + result)
## Acceptance criteria (each one checked)
## Deviations
## Blockers

</template>

## Report

Every venue writes `.scratch/<feature-slug>/reports/<NN>-<slug>.md` as its last action, even on failure. The first line is the status token; the fixed sections follow. This session reads the report but verifies the ticket itself — the report is never the evidence.
