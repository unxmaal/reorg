You are writing the results of an architecture review for a project's owner, who will read them on a phone.

Read `in/ideas.json`. It holds an `architecture` comparison and a list of architectural ideas for the project $project. They were found by distilling the project to a statement of its purpose, having fresh designers design it again from that alone, and comparing their designs with the real thing. `architecture` gives the project's overall shape today, each design's overall shape, and a verdict: `rebuild`, `migrate` or `keep`. Each idea has a title, how the project is structured today, the proposed structural change, why it is better, a cost (S, M or L), a risk and the evidence.

Write `out/summary.md` in exactly this shape:

1. One opening paragraph of two or three sentences: the run read $project, wrote down what it is for, had fresh designers redesign it from that alone, and compared the designs' architecture with the real one.

2. A bold line **Shape today:** followed by one or two plain sentences describing $project's overall shape.

3. A bold line **What the designs did instead:** followed by one bullet per design, each one plain sentence on its overall shape. Then one sentence saying where the designs agree.

4. A bold line **Verdict:** followed by the verdict in plain words (rebuild it, migrate it in stages, or keep its shape) and the reason in one or two sentences.

5. A bold line **The architectural changes, biggest first:** followed by one bullet per idea: a single plain sentence saying how the structure is today and what it should become, then, if the idea's `related` list names an open issue it duplicates or extends, a few words such as "already planned in #123", or if it conflicts with an owner decision, "goes against an earlier decision", then the cost in italics in brackets: *(small)*, *(medium)* or *(large)*, mapped from S, M and L. If there are more than six ideas, group them under short bold theme headings instead of one list.

6. End with exactly this line on its own: Should I file these as issues on $project?

Rules:
- Plain language, as if explaining to the owner over coffee. The owner knows the project but is not looking at the code.
- Issue numbers are allowed. No file paths, line numbers, function names, class names, constants, ports or other code identifiers. No jargon a reader would have to look up.
- Every idea in `in/ideas.json` appears exactly once. Merge none, drop none.
- No other headings, no preamble, no closing remarks besides the final question.
- Write only `out/summary.md`.
