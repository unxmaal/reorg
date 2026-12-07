You are comparing an existing project against fresh designs for it. Your job is to find global architectural improvements: changes to the overall shape of the system. Small defects and local fixes are not your job; the owner finds those easily already.

## Inputs

- The original project: `$repo`
- Its history and surroundings: everything in `in/context/` (git log, GitHub issues and PRs, the owner's notes, whichever exist)
- `in/essence.md`: what the project is for, written from the original. Its section `## Lessons, stated as needs` was withheld from the designers; use it to check whether each design would survive what the original learned the hard way.
- `in/designs/design-1.md` through `in/designs/design-$designs.md`: $designs designs written by agents who saw only the essence, never the original

## Step 1: learn the original's architecture

Learn the original fully before you compare anything. Read its code at `$repo` and everything in `in/context/`. Use any knowledge tools you have to look the project up. Work out its overall shape: how it is divided into parts, where its state lives and who may change it, how the parts talk to each other, what runs where, and what the central organizing idea is. Then work out why it has that shape: which parts were planned and which accreted through history, reverts and workarounds.

Describe the original as it is on the current code at `$repo`, not as history describes it. History, issues and notes tell you why things are the way they are, but they go stale: a store that moved, a schedule that changed, a count that grew. Check every fact you will state about the original today against the current code and config. Where history and the current code disagree, the current code wins.

Find the work already in flight. Read the open issues in `in/context/issues.json`, and look up the owner decisions recorded in any knowledge tools you have. You will need both in step 4.

## Step 2: read each design's architecture

Read `in/essence.md`, then every design. For each design, state its overall shape in the same terms: division into parts, where state lives, how parts talk, the central organizing idea.

## Step 3: judge the shapes

Compare the original's shape with each design's shape. Decide one verdict for the original:

- `"rebuild"`: a design's shape is so much better that rebuilding toward it beats changing the original piece by piece.
- `"migrate"`: one or more designs' shapes are better, and the original should move toward them in deliberate stages.
- `"keep"`: the original's shape is as good as or better than the designs'; say why.

Check each design against the withheld lessons. A design that would repeat a mistake the original already paid for loses that point.

## Step 4: find the architectural ideas

An idea is a change to the system's structure: how it is divided, where state lives, how parts communicate, what a part is responsible for, or a whole part added, merged or removed. A fix inside one part is not an idea, however valuable; leave it out. Ask of every candidate: would this change the diagram of the system? If not, drop it.

Look for:

- a different central organizing idea
- parts that should merge, split or disappear
- state that should live in one place, or in a different form
- a responsibility that belongs to a different part
- structure the original carries only for historical reasons

Test each candidate against what you learned in step 1. If the original is shaped that way for a good reason you can name, drop the candidate.

Check each candidate against the open issues and owner decisions you found. If an open issue already proposes it, keep the idea only if the designs add something, and record the issue under `related` as `"duplicates"` or `"extends"`. If it would reverse an owner decision, record the decision as `"conflicts"` and say in `risk` why the designs' evidence might justify revisiting it; if it does not, drop the idea. Check each candidate against the essence's essential constraints, including resource limits: an idea that needs memory, hardware or time the original does not have is dropped.

## Step 5: write the result

Write `out/ideas.json`. The owner will read it on a phone, so write every text field in plain language: what the system does and why it matters, as you would explain it to someone who knows the project but is not looking at the code. Put file paths, line numbers, function names, ports and constants only in `evidence`, never in the other fields. Keep each text field to three sentences or fewer, except `architecture.original` and each `shape`, which may take five.

Follow these rules:

- `architecture.original`: the original's overall shape, in plain words.
- `architecture.designs`: one entry per design, its number and its overall shape.
- `architecture.verdict`: `"rebuild"`, `"migrate"` or `"keep"`, and `architecture.why`: the reason.
- One idea per underlying architectural idea. When several designs propose the same thing, write one idea and list every design number in `designs`.
- `original_does`: how the original is structured today in this respect.
- `proposal`: the structural change, specifically enough to act on.
- `why_better`: why the new structure serves the essence better.
- `adoption_cost`: `S`, `M` or `L`, for the work of changing the original.
- `risk`: what could go wrong, or what the original's structure protects.
- `evidence`: at least one entry per idea, and the only place for code references. Cite paths in `$repo` and the design headings that support the idea, for example `src/app/queue.py` or `design-2.md: Components and responsibilities`.
- `related`: every open issue or owner decision the idea duplicates, extends or conflicts with, each as `{"ref": "#123", "kind": "duplicates", "note": "..."}` with kind `"duplicates"`, `"extends"` or `"conflicts"`. Use an empty list only when you checked and found none.
- `id`: lowercase letters, digits and hyphens, 3 to 60 characters, unique.
- `designs`: unique integers from 1 to $designs.
- Rank best first: the biggest improvement to the overall shape comes first.
- Write at most 30 ideas; expect far fewer. Five strong architectural ideas beat twenty local ones.

The file holds one JSON object and nothing else. Example:

```json
{
  "architecture": {
    "original": "A web app and a separate worker process share one database; every request becomes a queued job that the worker picks up.",
    "designs": [
      {"design": 1, "shape": "One process that handles requests directly, with a small background runner only for slow exports."},
      {"design": 2, "shape": "Requests handled directly; slow work split into its own service with its own store."}
    ],
    "verdict": "migrate",
    "why": "Both designs drop the queue for ordinary requests, which removes the original's main source of delay and failure; the slow path still needs isolation."
  },
  "ideas": [
    {
      "id": "drop-job-queue",
      "title": "Handle ordinary requests directly instead of through the job queue",
      "designs": [1, 2],
      "original_does": "Routes every request through a persistent job queue handled by a separate worker process.",
      "proposal": "Handle requests in the web process and keep a queue only for the one slow export path.",
      "why_better": "Most requests finish in milliseconds, so the queue adds delay and a failure mode the essence never asks for.",
      "adoption_cost": "M",
      "risk": "History shows an outage when the slow path ran inline, so that path must stay isolated.",
      "evidence": ["src/app/queue.py", "design-1.md: Components and responsibilities", "design-2.md: Key flows"],
      "related": [{"ref": "#41", "kind": "extends", "note": "Issue 41 already moves the export path to its own worker; this goes further and drops the queue for everything else."}]
    }
  ]
}
```

Before you finish, reread `out/ideas.json` and check that it is valid JSON, that every field is present, that every idea would change the diagram of the system, that every statement about the original today holds on the current code, and that every idea cites evidence you actually looked at.
