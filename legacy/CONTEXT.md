# reorg — context index

Project: distil a repo into the smallest "what, not how" spec, build clean-room
versions from that spec alone, then compare their architecture with the original
to find baggage and defects. The first target is the agent-knowledge service
described in `spec.md` (original: mcm-engine).

| File | What it is | Safe for a clean-room builder? |
| --- | --- | --- |
| `spec.md` | The behavioral spec (4.3 KB) used for the first clean-room plan | Yes |
| `plan.md` | Implementation plan derived from `spec.md` alone, before any knowledge of the original was consulted | Yes |
| `comparison.md` | Comparison method, candidate defects, notes about the original | **No** — contains knowledge of the original |

## Rules

- A clean-room builder session gets **only** `spec.md` (optionally `plan.md`).
  Run it in a fresh Claude Code session with memory off and no access to the
  original repo or to `comparison.md`. Otherwise the experiment is contaminated.
- Build 2–3 independent clean-room versions so differences can be attributed:
  builds agree and the original differs → likely defect or baggage; builds
  disagree → the spec is ambiguous there.
- The comparing session reads all three files.
