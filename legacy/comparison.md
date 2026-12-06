# Comparison method — original vs clean-room builds

> **Not for clean-room builders.** This file contains knowledge of the original
> (mcm-engine). Giving it to a builder session contaminates the experiment.

## Goal
Projects accumulate baggage: bugs, invalid assumptions, old choices partially
reverted. Distil the original to functionality (`spec.md`), build clean-room
versions from that alone, then diff the architectures to find defects.

## Build setup
- 2–3 independent clean-room builds, each in a fresh Claude Code session with
  memory off and no access to the original repo or this file.
- Each build gets `spec.md` only. (`plan.md` is one clean-room build's plan;
  give it to at most one builder, or the builds stop being independent.)

## Reading differences
| Clean-room builds | Original | Meaning |
| --- | --- | --- |
| Agree | Differs | Strong signal of defect or baggage in the original |
| Disagree | — | Spec is ambiguous here, not necessarily the original |
| Agree | Agrees | Probably sound |

## Three levels of comparison
1. **Behavior.** Run one black-box test suite against the original and every
   build. A test the original fails is a bug or drifted requirement.
   Operation names differ per build, so either write a thin adapter per build
   or add a canonical operation list (names + inputs, ~300 bytes) to the spec.
2. **Structure.** For each capability, count modules, flags and config keys in
   each version. Five pieces in the original vs one in a rebuild marks
   partially reverted choices.
3. **Invariant enforcement.** List what the rebuild enforces structurally
   (e.g. provenance from the auth token, so self-endorsement can't happen) and
   check whether the original enforces it by convention, config, or caller
   discipline instead. Those are the fragile spots.

## Candidate defects to check in the original
Questions, not findings:
- Does search quality depend on the storage backend? (Original moved search
  from SQLite FTS5 to Postgres in Nov 2026; the clean-room plan picked FTS5.)
- Are blocking rules evaluated by code that is tested on its own? (History: a
  dict comprehension silently dropped `mandatory_stop_blocking`, leaving all
  nudges advisory.) Add a test that loads every configured deny rule and
  asserts it actually blocks.
- Are retrieval counts fully separate from correctness evidence?
- Is a creator's own success report prevented from counting as proof?

## Spec leakage
The spec is distilled from the original, so its framing can leak into every
rebuild as a requirement. A lesson turned requirement is fine ("explicit safety
denials remain effective"). Framings may not be: the four knowledge kinds,
"handoff" as a concept. Do one pass over `spec.md` asking, per line: is this
what users need, or how the original happens to be built?

## Spec compression notes
- Current winning spec method is ~6 KB.
- "Observable capabilities" and "Behavioral checks" overlap; merging into one
  list of testable invariants might reach ~4 KB. Risk: capability prose carries
  intent that fills gaps.
- Ablation: give a fresh instance only the behavioral checks and measure what
  survives.
- "Freedom and uncertainty" compresses to one sentence.
