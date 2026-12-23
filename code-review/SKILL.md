---
name: code-review
description: "Review the changes since a fixed point (commit, branch, tag, or merge-base) along two axes: Standards (does the code follow this repo's documented coding standards?) and Spec (does the code match what the originating issue/spec asked for?). Runs both axes in one reviewer sub-agent and reports them side by side, unmerged and unranked. Use when the user wants to review a branch, a PR, work-in-progress changes, or asks to \"review since X\"."
---

Two-axis review of the diff between `HEAD` and a fixed point the user supplies:

- **Standards**: does the code conform to this repo's documented coding standards?
- **Spec**: does the code faithfully implement the originating issue / spec?

The two axes are **one review, two halves of the report**. They run in a **single reviewer sub-agent**, one context, one pass over the diff — not two. Separating the contexts doubles the cold start and buys nothing: the only reason two contexts would differ is two different diffs, and both axes read the same one. What must stay separate is the *reporting*: `## Standards` and `## Spec` are never merged or reranked, because one axis must not mask the other.

The issue tracker should have been provided to you. If not, tell the user to run `/setup-matt-pocock-skills`.

## Process

### 1. Pin the fixed point

Whatever the user said is the fixed point (a commit SHA, branch name, tag, `main`, `HEAD~5`, etc.). If they didn't specify one, ask for it.

Capture the diff **as a file**: `git diff <fixed-point>...HEAD` (three-dot, so the comparison is against the merge-base) written to `.scratch/review/<slug>-diff-<tip>.patch` (or `/tmp` when there is no `.scratch`), plus the commit list `git log <fixed-point>..HEAD --oneline`. The reviewer has **no shell** — hand it the file path, not the command.

Before going further, confirm the fixed point resolves (`git rev-parse <fixed-point>`) and the diff is non-empty. A bad ref or empty diff should fail here, not inside the reviewer sub-agent.

### 2. Identify the spec source

Look for the originating spec, in this order:

1. Issue references in the commit messages (`#123`, `Closes #45`, GitLab `!67`, etc.), fetched via the workflow in the tracker doc.
2. A path the user passed as an argument.
3. A spec file under `docs/`, `specs/`, or `.scratch/` matching the branch name or feature.
4. If nothing is found, ask the user where the spec is. If they say there isn't one, the **Spec** sub-agent will skip and report "no spec available".

### 3. Identify the standards sources

Search the repo for every file that documents how code should be written. When `CODING_STANDARDS.md` or `CONTRIBUTING.md` exists, it must be on the list.

On top of whatever the repo documents, the Standards axis always carries the **smell baseline** below: a fixed set of Fowler code smells (_Refactoring_, ch.3) that applies even when a repo documents nothing. Two rules bind it:

- **The repo overrides.** A documented repo standard always wins; where it endorses something the baseline would flag, suppress the smell.
- **Always a judgement call.** Each smell is a labelled heuristic ("possible Feature Envy"), never a hard violation. Like any standard here, skip anything tooling already enforces.
- **Test files are exempt.** Unit tests, stub tests, and evidence scripts deliver their value when their assertions are right and they run green — never report naming/abstraction/duplication smells or any beautification findings on them; report a test file only when an assertion is wrong or the test itself is broken.

Each smell reads *what it is* → *how to fix*; match it against the diff:

- **Mysterious Name**: a function, variable, or type whose name doesn't reveal what it does or holds. → rename it; if no honest name comes, the design's murky.
- **Duplicated Code**: the same logic shape appears in more than one hunk or file in the change. → extract the shared shape, call it from both.
- **Feature Envy**: a method that reaches into another object's data more than its own. → move the method onto the data it envies.
- **Data Clumps**: the same few fields or params keep travelling together (a type wanting to be born). → bundle them into one type, pass that.
- **Primitive Obsession**: a primitive or string standing in for a domain concept that deserves its own type. → give the concept its own small type.
- **Repeated Switches**: the same `switch`/`if`-cascade on the same type recurs across the change. → replace with polymorphism, or one map both sites share.
- **Shotgun Surgery**: one logical change forces scattered edits across many files in the diff. → gather what changes together into one module.
- **Divergent Change**: one file or module is edited for several unrelated reasons. → split so each module changes for one reason.
- **Speculative Generality**: abstraction, parameters, or hooks added for needs the spec doesn't have. → delete it; inline back until a real need shows.
- **Message Chains**: long `a.b().c().d()` navigation the caller shouldn't depend on. → hide the walk behind one method on the first object.
- **Middle Man**: a class or function that mostly just delegates onward. → cut it, call the real target direct.
- **Refused Bequest**: a subclass or implementer that ignores or overrides most of what it inherits. → drop the inheritance, use composition.

### 4. Spawn one read-only reviewer

Spawn **one** sub-agent (`subagent_type: reviewer`, in the background). If the runtime reports `Task agent reviewer is not available` (or an equivalent missing-agent error), fall back to `subagent_type: general-purpose` with a strict read-only instruction in the prompt: only Read, Grep, Glob; no shell commands; no file writes or edits. Do not stop the run on the missing-agent error — retry once with the fallback. Only if the fallback itself fails is this a blocking seam mismatch. It reads the diff file once and answers both axes — one context, one pass, not two. Separating the contexts doubles the cold start and buys nothing: the only reason two contexts would differ is two different diffs, and both axes read the same one.

`reviewer` has **no shell** (`tools: Read, Grep, Glob`). A reviewer that can run commands builds the project, writes throwaway probe programs, clones previous trees and reads SDK headers — measured at 16 and 27 minutes of wall clock for under a second of actual command execution, with every finding already formed in the first two minutes. Anything only a running system can settle is acceptance's job. The fallback's prompt instruction exists to preserve this no-shell property on runtimes that lack a dedicated read-only agent type.

Its prompt should include:

- **The diff file path** (written in step 1) and the commit list.
- The list of standards-source files you found in step 3, **plus the smell baseline from step 3** pasted in full (the sub-agent has no other access to it).
- The path or fetched contents of the spec.
- The brief:

  > Answer both axes in one pass, then write the report with the two headings below, in this order, unmerged and unranked — never reorder one axis's findings against the other's.
  >
  > Read the diff file first. Then read only the files it touches, plus the code they directly call or are called by. Do not survey the wider repository, and do not re-read a file you already read. Stop when a new file stops changing your findings, then write.
  >
  > **`## Standards`** — per file/hunk where relevant: (a) every place the diff violates a documented standard, citing the standard (file + the rule); (b) any baseline smell you spot: name it and quote the hunk. Distinguish hard violations from judgement calls: documented-standard breaches can be hard, but baseline smells are always judgement calls, and a documented repo standard overrides the baseline. Skip anything tooling enforces. Test files are exempt — flag one only when an assertion is wrong or the test itself is broken.
  >
  > **`## Spec`** — (a) requirements the spec asked for that are missing or partial; (b) behaviour in the diff that wasn't asked for (scope creep) — including machinery packed inside a required feature beyond the degree its spec decision specifies; each finding quotes the machinery's recorded why (what it guards, why this degree) where one exists, so the scope-creep call comes decision-ready: the finding stands either way, and adopting the machinery into the spec is the user's call; (c) requirements that look implemented but where the implementation looks wrong. Quote the spec line for each finding.
  >
  > Mark each finding **hard** (breaks behaviour, or breaks a documented rule) or **judgement call**. Anything you could only settle by running something, mark `unverified — needs real-environment check` rather than guessing.
  >
  > Under 400 words per axis.

If the spec is missing, tell the sub-agent to skip the Spec axis and say no spec was available; note it in the final report.

### 5. Aggregate

Present the sub-agent's two sections as they stand, under `## Standards` and `## Spec`. Do **not** merge or rerank findings, because the two axes are deliberately separate (see _Why two axes_).

End with a one-line summary: total findings per axis, and the worst issue _within each axis_ (if any). Don't pick a single winner across axes: that's the reranking the separation exists to prevent.

## Why two axes

A change can pass one axis and fail the other:

- Code that follows every standard but implements the wrong thing → **Standards pass, Spec fail.**
- Code that does exactly what the issue asked but breaks the project's conventions → **Spec pass, Standards fail.**

Reporting them separately stops one axis from masking the other.
