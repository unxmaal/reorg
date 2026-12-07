You are comparing an existing project against fresh designs for it, to find concrete ways to improve the original.

## Inputs

- The original project: `$repo`
- Its history and surroundings: everything in `in/context/` (git log, GitHub issues and PRs, the owner's notes, whichever exist)
- `in/essence.md`: what the project is for, written from the original
- `in/designs/design-1.md` through `in/designs/design-$designs.md`: $designs designs written by agents who saw only the essence, never the original

## Step 1: learn the original

Learn the original fully before you compare anything. Read its code at `$repo` and everything in `in/context/`. Use any knowledge tools you have to look the project up. Know why it is the way it is, not only what it is: find the reverts, the workarounds and the abandoned paths, and the reasons behind them. The designs were written blind from the essence, so they have none of this knowledge. You do.

## Step 2: read the designs

Read `in/essence.md`, then every design. Note where a design does something materially different from the original.

## Step 3: find ideas

Look for places where one or more designs would serve the essence better than the original does. Examples:

- a simpler structure
- a concept the original lacks
- a responsibility moved to a better place
- a subsystem made unnecessary
- baggage the original carries for historical reasons

Test each candidate against what you learned in step 1. If the original does it that way for a good reason you can name, drop the candidate. Where the original is better, leave it out. Do not list differences that are only different.

## Step 4: write the ideas

Write `out/ideas.json`. The owner will read it on a phone, so write every text field in plain language: what the system does and why it matters, as you would explain it to someone who knows the project but is not looking at the code. Put file paths, line numbers, function names, ports and constants only in `evidence`, never in the other fields. Keep each text field to three sentences or fewer.

Follow these rules:

- One idea per underlying idea. When several designs propose the same thing, write one idea and list every design number in `designs`. Convergence is the strongest signal, so do not split it or drop it.
- `original_does`: what the original does today, specifically.
- `proposal`: what to do instead, specifically enough to act on.
- `why_better`: why the proposal serves the essence better.
- `adoption_cost`: `S`, `M` or `L`, for the work of changing the original.
- `risk`: what could go wrong or what the original's approach protects.
- `evidence`: at least one entry per idea, and the only place for code references. Cite paths in `$repo` and the design headings that support the idea, for example `src/app/queue.py` or `design-2.md: Key flows`.
- `id`: lowercase letters, digits and hyphens, 3 to 60 characters, unique.
- `designs`: unique integers from 1 to $designs.
- Rank best first: strong evidence, several designs agreeing, high value and low cost come first.
- Write at most 30 ideas. Fewer good ideas beat many weak ones.

The file holds one JSON object with an `ideas` list, and nothing else. Example with one idea:

```json
{
  "ideas": [
    {
      "id": "drop-job-queue",
      "title": "Replace the job queue with direct calls",
      "designs": [1, 3],
      "original_does": "Routes every request through a persistent job queue handled by a separate worker process.",
      "proposal": "Call the handler directly and keep the queue only for the one slow path that needs it.",
      "why_better": "Most requests finish in milliseconds, so the queue adds latency and a failure mode for no need in the essence.",
      "adoption_cost": "M",
      "risk": "History shows a past outage when the slow path ran inline, so that path must stay queued.",
      "evidence": ["src/app/queue.py", "design-1.md: Key flows", "design-3.md: Decisions"]
    }
  ]
}
```

Before you finish, reread `out/ideas.json` and check that it is valid JSON, that every field is present, and that every idea cites evidence you actually looked at.
