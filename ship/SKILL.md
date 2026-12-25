---
name: ship
description: "Run everything after requirements clarification, autonomously: write the spec, slice it into tickets when the work warrants it, build them in this session one at a time, review once, accept the real environment, and land it. Decides every confirmation those steps would normally ask. Stops only at the listed interruptions. Ignition of the post-clarification build — invoke only on the user's explicit request; never on your own initiative."
argument-hint: "Nothing — ship the current conversation"
---

# Ship

The clarification is over: the user has confirmed a shared understanding in this conversation (typically via `/grill-with-docs`). Ship runs **everything downstream** — spec, tickets, implementation, review, acceptance, delivery — and stops only at the listed interruptions. The user expects to walk away now, apart from the one acceptance handoff in Stopping.

## Prime directive

Every confirmation these steps would normally ask for is **yours to decide**: the seams, the slicing, the counts — and anything the clarification never touched is decided by analysis, not reflex: judge what degree of handling this context makes proportionate, and record the why where the user will review it (spec decisions, ticket notes, final report), so the after-the-fact review finds every default carrying a why it can follow. The artifacts still get published, so the user reviews **after the fact** — not at a gate. Only the interruptions in **Stopping** ever summon the user.

## Isolation: one worktree per run

Ship runs happen in parallel — several `/ship` on the same repo at once, plus the user's own uncommitted work sitting in the main checkout. A git working tree can only sit on one branch, so any branch switch in the shared checkout drags every other run's files with it. Therefore:

- **Every run works in its own worktree, on its own branch**: `git worktree add ../.ship-worktrees/<slug>/<repo> -b ship/<slug> <base-branch>`, then `cd` into it — commits, dev servers, acceptance all happen there. `.scratch/` is the exception: it stays in the main checkout root for every run (see the project's `AGENTS.md` / `CLAUDE.md`). The base branch is only ever touched by the final merge in Deliver.
- The slug comes from the feature slug. Everything lives under one wrapper directory `../.ship-worktrees/`, grouped one directory per ship (`<slug>/`), one worktree per repo inside (`<repo>/`) — `git worktree add` creates the intermediate directories itself. If the worktree path or the branch already exists (leftover of an earlier attempt at this same feature), remove them first (`git worktree remove --force` + `git branch -D ship/<slug>`): this namespace belongs to this run.
- A worktree inherits nothing gitignored: copy `.env`-style local files into it, then install dependencies per the repo convention.

## Process

### 1. Preflight

- Open questions still hanging (a design question needing a prototype, an unmade decision) → **refuse**: clarification isn't done. List what's missing and hand back.
- Key assumptions behind the clarified requirement (external channels, undocumented data/behaviour, third-party integrations) → **scout before building**: verify each empirically (minutes-level probes) and hold the results for the spec's `关键假设与实测` section (step 3); take any failed assumption back to the user to adjust the requirement before proceeding. Scouting happens here — never mid-implementation.
  - **Load-bearing assumptions are a hard gate.** A load-bearing assumption is a fact that, if false, voids the whole design (e.g. "this API exposes field X", "the target runtime is version Y"). Its empirical verification must come from the **target runtime**, never the agent's own sandbox. When the sandbox cannot obtain it, either have the user run one minimal command and report the real output, or stop — do not carry an unverified load-bearing assumption into the spec or implementation. An untested "it should work" is not evidence; tolerance tricks (lenient parsing, fallback self-checks) do not satisfy this gate. Record the outcome as 实测 / 用户代跑实测 / 未实证（阻断）in the spec.
- All checks pass → one narration line: potential issues found while scouting assumptions, plus worktree path + branch.

### 2. Route

Analyze the clarified requirement against the codebase and announce the route in one line — verdict, path, reason — then **proceed without waiting**:

- **Trivial path** — the clarified change is content-only: data, template JSON, docs, config values — no production code, no schema, no cross-layer concepts, and the result is verifiable by direct observation. No spec file beyond a short confirmation, no tickets, no `/implement`, no `/tdd`. The verification is the thing itself — render or run what changed and look at it before reporting. Commit in the repo's convention and report in a few lines. If code changes start appearing or the scope surprises, stop and escalate to the standard path.
- **Wayfinder scale**: requirements are clear, but the way to build them isn't (greenfield, a huge feature, several architectural directions still foggy). Refuse: recommend `/wayfinder`; when its map clears, it collapses into a spec, then `/ship` again.
- **Standard path** — any production-code change. The ship branch is the integration branch; everything below happens on it.

### 3. Spec

Write `.scratch/<feature-slug>/spec.md` in the main checkout root. Do not interview the user; synthesize what the conversation settled. If `.scratch/<slug>/clarify.md` exists, read it for two things only: take the settled decisions, and use it as a checklist at the end for omissions and for decisions a later round overrode. It is not a source of prose: user stories, concrete rendering, and motivation must come from the user's own words in the conversation, never retold from the ledger. Self-check before publishing: every user story traces to a line the user actually said or a confirmed 👀; one that doesn't is marked as your inference with a one-line why. With no conversation context left, derive user stories from the ledger, mark each as inference, and say so in Further Notes.

Contents: **Problem Statement** / **Solution** / **User Stories** (long, numbered, `<actor> / <feature> / <benefit>`) / **Implementation Decisions** (a decision the clarification never settled states its why: what it guards, what failure it prevents, why this degree is proportionate) / **Testing Decisions** (the seams, the modules, prior art; a good test tests external behavior only, not implementation details) / **Out of Scope** (each exclusion with a one-line why) / **关键假设与实测** (whatever Preflight scouted) / **Further Notes**. Use the project's domain glossary vocabulary and respect ADRs in the area. No specific file paths or code snippets — they go stale; the exception is a prototype snippet that encodes a decision more precisely than prose (state machine, reducer, schema, type shape), trimmed to the decision-rich parts.

**Seams**: the highest seam, and the fewest. The default is the boundary where the user's data crosses into the code — for an HTTP service the HTTP seam (integration test asserting the response body), for a CLI argv → stdout/exit code, for a library the public API. The unit seam is for self-contained logic only. "No test infrastructure" is not a reason to go lower. Ideal number: one.

### 4. Tickets

Break the work into **tracer bullets**: each slice cuts a narrow but COMPLETE path through every layer, is demoable on its own, and fits a single fresh context window. Prefactoring goes first ("make the change easy, then make the easy change"), each one a judged call whose why travels in the ticket.

**Wide refactors are the exception to vertical slicing** — one mechanical change whose blast radius fans across the codebase, so no vertical slice lands green. Sequence it expand → migrate batches sized by blast radius → contract, and let batches share the integration branch with a final integrate-and-verify ticket when they can't stay green alone.

**Ticket count sets the machinery.** Count before writing:

- **≤ 3 tickets** — no ticket table, no separate files. The spec carries the work; do it in order, one commit per logical unit, and say in the report that the count put it below the ticket threshold.
- **≥ 4 tickets** — add a **ticket table** to `spec.md`: `NN | 标题 | 交付什么 | blocked_by | 怎么算对`. Blocking edges are the tickets that genuinely gate each one; a ticket with no blockers can start immediately. Announce the dependency skeleton in one line: `01 -> 02,03,04 -> 05,06 -> 07`, adding an exception note when a ticket has upstreams from different layers (`注: 06 同时等 03、04`).

Every ticket, either way, carries **「怎么算对」** written while the context is fresh: a backend ticket states the behavior assertion and names the seam as the boundary interface (HTTP, never dropping to the service layer) — that clause is the source of its seam test; a frontend ticket states the visual acceptance criterion — against the prototype when one exists, else an explicit style-breakage criterion — for accept's style pass to judge by.

The table is written straight into `spec.md`; there is no separate gate after it — the user reviews after the fact.

### 5. Build

Work the tickets in this session, in dependency order, one at a time — straight from the spec when the count stayed under the threshold. **No per-ticket subagent** — the context continuity across tickets is the point; a fresh subagent per ticket re-reads the repo N times and is the single largest cost of this workflow.

For each ticket:

1. Drive the `implement` kernel (`/Users/lok/.agents/skills/implement/SKILL.md` — call the Skill tool, or Read it if the call fails): machinery by analysis not reflex, `/tdd` at the ticket's pre-agreed seam, typecheck as you go, tests at the end, commit on the ship branch. Its closing `/code-review` is **not** run per ticket — this run reviews once, over the whole branch, in step 6.
2. **Checkpoint**: one commit per ticket is the rollback unit. If the session nears the smart zone, `/compact` **at a ticket boundary**, never mid-ticket. A run that goes off the rails rewinds to the previous ticket's commit.

**Seam discipline**: test at the boundary seam the spec chose. Tests inside the boundary — service, handler, repository layers — never satisfy a ticket. If the boundary seam cannot be stood up, stop and report rather than lowering it. No test infrastructure is not a license to fake a seam: "render it and eyeball it" belongs to accept's style pass, not to a ticket's red-green loop.

**External hand-off is manual**, not a chain state: if the user says a ticket should run outside this session, write its prompt to `.scratch/<feature-slug>/prompts/<NN>-<slug>.md` (ticket, spec path, worktree, branch, blocked_by, and the report contract below), print it, and move on to the next ticket. No watcher, no venue decision, no status machine — when the user says the work is back, merge it and continue.

**Report on failure only**: a ticket that ends FAILED or BLOCKED writes `.scratch/<feature-slug>/reports/<NN>-<slug>.md` with `STATUS:`, `## What changed`, `## Tests`, `## Deviations`, `## Blockers`. A ticket that lands writes nothing — its commit is its record.

### 6. Review

When every ticket is merged onto the ship branch, call the Skill tool with `code-review`, handing it the base branch as the fixed point and the spec path as the spec source. It writes the diff to a file and delegates to **one read-only reviewer** — no shell, so it reads rather than builds and probes; anything only a running system can settle comes back marked `unverified` for accept to cover.

Fix the findings, then verify the fix round **without spawning a reviewer**: `code-review`'s step 6 writes the finding → fix → evidence table and reads only `git diff <previous-review-tip>..HEAD`. Record the review tip each round. Spawn a fresh reviewer only when the fix touched a new file, a changed public interface, or the build/test harness. Review passes when every finding is fixed or explicitly declined, and the fix-round diff raises nothing new.

### 7. Accept

**Run accept only when the spec carries a reachable real-environment assertion.** A backend behaviour clause, a CLI assertion, a page style criterion — those are reachable. A change with nothing a real environment can drive (pure copy, docs, config values, or clauses the seams cannot reach) → record 「无可自动化验收项」 in the spec, skip the subagent and the environment entirely, and say so in the report. The judgment is the spec's content, not the change's size.

When it runs, delegate `accept` to an acceptor subagent (`subagent_type: acceptor`, background), passing the spec path (`.scratch/<feature-slug>/spec.md`). If the runtime reports `Task agent acceptor is not available` (or an equivalent missing-agent error), fall back to `subagent_type: general-purpose` with the accept brief and the same spec path — do not stop the run on the missing-agent error; only if the fallback itself fails is this a blocking seam mismatch. If the Skill call is unavailable inside the subagent, have it Read `/Users/lok/.agents/skills/accept/SKILL.md` and follow it; the session takes its verdict. **This run's brief overrides accept's cleanup and handoff defaults**: keep the ship-started dev server running (the main acceptance backend is never shut down, as accept already requires) and record its PID internally; derive **one** most specific acceptance landing spot from the spec's acceptance clauses and「怎么算对」— inject login state, prepare the data/state, jump to the exact route/state — and keep that result page for the user with `finish({ keep: [结果页] })` instead of `finish({ keep: [] })`. For a backend/CLI-only change with no page, put the already-run real request + response + side-effect accounting (or command + output) directly in the conversation instead of opening a page. Return PID, port, URL, space and page label to the session **internally** for cleanup and resumption; never report them to the user as a handoff. Run it **inside the ship worktree**: build and start the dev server / acceptance backend from the worktree's code on a port no other live ship occupies, recording the port in the evidence; the acceptance database may be shared with parallel ships — its read-mostly replay and credential-row red lines already account for that. Parallel ships accept at the same time: on top of the worktree/port isolation, browser isolation follows accept's page-ownership convention — each run only touches its own pages and TaskSpaces (named `accept-<slug>`), never the user's tabs or another run's. An acceptance failure is a real finding: record the evidence honestly, route it back through the fix budget, then stop at the human-acceptance handoff below if still failing. Items neither seam can reach (hardware/device behaviour) are recorded as「无可自动化验收项」, never force-fitted.

**Human-acceptance handoff (planned pause).** Do not enter Deliver when accept returns. Stop at the staged spot with one narration line naming what is on screen (or which request/output was placed) and why that spot was chosen from the spec, then wait for the user's reply: 「通过 / 继续 / OK」→ kill the ship-started services (step 8) and Deliver; anything else → treat it as an acceptance finding, **not** counted against the 2-round fix budget: fix, re-verify, re-stage the same spot, and pause again until the user passes it. Only a fix that cannot proceed or a scope surprise stops under Stopping. If automated acceptance exhausts its 2-round fix budget, keep the runtime and staged page alive, mark the report「失败卡点」, and wait for the user to decide whether to fix further or abandon.

### 8. Deliver

Land the run: merge the ship branch into the base branch in the **main checkout** — **nothing is ever pushed**:

- **Kill the kept runtime first**: after the user's manual-acceptance pass (or on abandonment/failure), kill every service this run started for acceptance — before killing, verify the process name (`ps -p <pid> -o command=`) and confirm the port is released — then merge and remove the worktree. Never leave a dev server running under a worktree being removed.
- **Merge in the main checkout, never in the worktree**: `git -C <main-checkout> merge ship/<slug>` (the path recorded in Preflight). When the user returns, the base branch already contains the work.
- **The merge must never cost the user their uncommitted changes.** If the merge is blocked by files that were already uncommitted on the base branch before this run, `git stash push` them (message noting these are the user's changes) → complete the merge → `git stash pop` immediately. Never clear the way with discard operations (`reset --hard`, `checkout --`, `clean`), and never leave the user's changes sitting in the stash.
- **Parallel delivery**: another ship may be merging at the same moment — on `index.lock` contention, wait briefly and retry. If the merge itself conflicts (two ships touched the same files): `git merge --abort` (then `git stash pop` if you stashed), stop and report — cross-ship conflict resolution is the user's call, outside the fix budgets.
- **Cleanup**: delete the ship branch locally (`git branch -d`, which refuses if anything is unmerged) and remove the worktree (`git worktree remove`, with `--force` if it refuses over gitignored build artifacts). Never delete branches or worktrees you did not create in this run.
- **Abandoning a failed run** = remove the worktree and delete the ship branch (`git branch -D` — it was never merged, that's the point). The main checkout was never touched by this run, so there is nothing to reset and the user's pre-existing uncommitted changes are never in danger.
- **Zero push, all run**: push no branch, push no merged base branch, open no PR. If a remote (GitHub/GitLab) exists, leave it untouched; pushing or opening a PR is the user's call afterwards.
- Close the tickets per the local convention — for the ≤3-ticket path, where no ticket files exist, there is nothing to close.

End with a report in the user's language: spec path, the ticket count and the machinery the threshold chose, how the work landed (which ship branch merged into which base branch; worktree and branch cleaned up), review status (findings raised vs fixed, rounds), the acceptance verdict or「无可自动化验收项」, any tickets handed off externally, budgets consumed, one-line outcome — and a note that nothing was pushed, whether new code was deployed (and how the user can verify it).

## Failure budgets

Self-heal point-to-point; never re-run a whole phase to fix one item. Over budget, stop:

- **Environment failure** (server won't start, database unreachable, port taken, browser tool broken) is **not a budget item**: fix the environment and continue. Re-running the work because the machine was sick is the most expensive way to fail.
- **A ticket whose implementation fails**: retry **once in the same session**, telling the model what failed and what it already tried. A second failure stops the run — a fresh cold context would walk into the same wall with none of the knowledge.
- **Review findings**: fix, then verify the fix round by reading the incremental diff and filling the finding → fix → evidence table — up to **2** rounds. No reviewer is spawned for a fix round unless the fix touched a new file, a changed public interface, or the build/test harness.
- **Acceptance failure**: fix and re-verify the **failing cases only**, not the whole ledger — up to **2** rounds. Feedback from the human-acceptance handoff in step 7 does **not** consume this budget (see step 7).
- **Model seam mismatch**: only after both the dedicated agent type and its general-purpose fallback fail — a refusal, not a budget item — see step 6.
- Over budget anywhere → stop and report: where it's stuck, what was tried, the single decision the user needs to make.

## Stopping

Only these things summon the user mid-run:

1. **Budget exhausted** (above).
2. **Scope surprise**: a discovery that changes what "done" means — the "small change" hides a cross-module refactor. Show what has already landed, lay out the options, ask.
3. **Preflight refusal** (missing tracker, unfinished clarification, wayfinder scale).
4. **Model seam mismatch** (step 6) — neither the dedicated reviewer/acceptor agent type nor its general-purpose fallback can be delegated.
5. **Human-acceptance handoff** (step 7) — accept has staged the concrete spot and waits for the user to look and reply, including the「失败卡点」case.

Never stop for: seam choices, ticket granularity, review findings within budget, retries within budget, external hand-offs, and the merge itself (Deliver is not a question). There is no venue decision and no gate between ticketing and building — the human-acceptance handoff in step 7 is the one planned pause in an otherwise autonomous run.

## Narration

One line per phase boundary, in the user's language, never a question: worktree created (path + branch); route verdict; spec written; ticket count and the machinery it chose; ticket committed (i/N); a retry when one happens; review passed; acceptance verdict (通过 / 失败 / 卡点 / 无可自动化验收项); human-acceptance pause (what is staged and why, from the spec); landed (ship-started services killed → ship branch merged → base branch in the main checkout, worktree removed); delivered. The user should be able to ignore every line of this and read only the final report.
