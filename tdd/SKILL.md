---
name: tdd
description: Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests.
---

# Test-Driven Development

TDD is the red → green loop. This skill is the reference that makes that loop produce tests worth keeping: what a good test is, where tests go, the anti-patterns, and the rules of the loop. Every section applies on every cycle: consult them before and during the loop, not after.

When exploring the codebase, read `GLOSSARY.md` (if it exists) so test names and interface vocabulary match the project's domain language, and respect ADRs in the area you're touching.

## What a good test is

Tests verify behavior through public interfaces, not implementation details. Code can change entirely; tests shouldn't. A good test reads like a specification: "user can checkout with valid cart" tells you exactly what capability exists, and it survives refactors because it doesn't care about internal structure.

See [tests.md](tests.md) for examples and [mocking.md](mocking.md) for mocking guidelines.

## Seams: where tests go

A **seam** is the public boundary you test at: the interface where you observe behavior without reaching inside. Tests live at seams, never against internals.

**Test only at pre-agreed seams.** Before writing any test, write down the seams under test and confirm them with the user; under `/ship`, the spec and the ticket are that agreement — the seam is already decided, never renegotiated or lowered. No test is written at an unconfirmed seam. You can't test everything, so agreeing the seams up front is how testing effort lands on the critical paths and complex logic instead of every edge case.

**Pick the highest seam.** The lower the seam, the less of the chain each assertion covers — a unit test on a data mapper proves the SQL condition but says nothing about whether the field survives a VO conversion, the controller wiring, or serialization. Any of those upper layers can drop the behavior while every lower-layer test stays green. Default to the seam where the user's data crosses the boundary:

- **The boundary seam**: where the user's data crosses into the code — for an HTTP service, the HTTP seam (an in-process integration test asserting the response body); for a CLI, argv → stdout/exit code; for a library, the public API. Default for any change that adds or alters observable behavior at that boundary — not an optional upgrade.
- **Unit seam** only for self-contained logic (algorithms, parsers, pure utilities) — logic the boundary does not reach through. A layer inside the boundary (service, handler, repository) is not self-contained: tests there never substitute for the boundary seam.

"No test infrastructure" is not a reason to go lower. When the framework ships test scaffolding (base test classes, test configuration), standing up the first high-seam test is part of the change; later changes extend it.

"No test infrastructure" is not a license to fake a seam either. For a frontend ticket with no component-test framework, "render the page and eyeball it" (with screenshots) is not a seam — it is a manual visual check, and it belongs to `/accept`'s smoke-level screenshot pass, not to this ticket's red → green loop. Do not screenshot during development to fill the gap. Record the ticket honestly: "no automated test seam; logic correctness reviewed statically by code-review only, not runtime-verified." Code-review is static review, not verification — it catches some logic errors but not all (especially timing/race conditions); never let "code-review passed" read as "logic verified."

Ask: "What's the public interface, and which seams should we test?" Give each proposed seam a one-line note on what it catches and what it misses.

When the shape of that interface is itself in question (how deep the module is, where the seam belongs, what the interface should expose), call the Skill tool with "codebase-design" for the vocabulary. It is the shared source of the module, interface, depth, seam, adapter, leverage and locality terms, and it is a reference to consult, not a session to run.

## Anti-patterns

- **Implementation-coupled**: mocks internal collaborators, tests private methods, or verifies through a side channel (querying the database instead of using the interface). The tell: the test breaks when you refactor but behavior hasn't changed.
- **Tautological**: the assertion recomputes the expected value the way the code does (`expect(add(a, b)).toBe(a + b)`, a snapshot derived by hand the same way, a constant asserted equal to itself), so it passes by construction and can never disagree with the code. Expected values must come from an independent source of truth: a known-good literal, a worked example, the spec.
- **Horizontal slicing**: writing all tests first, then all implementation. Bulk tests verify _imagined_ behavior: you test the _shape_ of things rather than user-facing behavior, the tests go insensitive to real changes, and you commit to test structure before understanding the implementation. Work in **vertical slices** instead: one test → one implementation → repeat, each test a **tracer bullet** that responds to what the last cycle taught you.

## Rules of the loop

- **Red before green.** Write the failing test first, then only enough code to pass it. Don't anticipate future tests or add speculative features.
- **One slice at a time.** One seam, one test, one minimal implementation per cycle.
- **Refactoring is not part of the loop.** It belongs to a review pass — your own read of the diff, or `/code-review` when you choose to call it — not the red → green implementation cycle.
