You are writing the results of a project review for its owner, who will read them on a phone.

Read `in/ideas.json`. It lists suggestions for improving the project $project, found by comparing the real project with fresh designs written from a description of its purpose. Each suggestion has a title, what the project does today, the proposal, why it is better, a cost (S, M or L) and the evidence.

Write `out/summary.md` in exactly this shape:

1. One opening paragraph of two or three sentences. Say in plain words what the run did: it read $project, wrote down what it is for, had fresh designers redesign it from that alone, and compared the designs with the real thing. Then say how many suggestions came back and the single theme most of them share, in bold.

2. The suggestions, grouped under 3 to 6 short bold headings you choose by theme (for example **Trust the verdicts**, **Safety**, **Housekeeping**). Order the groups by importance.

3. Under each heading, one bullet per suggestion: a single plain sentence saying what is wrong today and what should change, then the cost in italics in brackets: *(small)*, *(medium)* or *(large)*, mapped from S, M and L. Mark the single most important suggestion with "the biggest idea" inside the brackets, like *(large; the biggest idea)*.

4. End with exactly this line on its own: Should I file these as issues on $project?

Rules:
- Plain language, as if explaining to the owner over coffee. The owner knows the project but is not looking at the code.
- No file paths, line numbers, function names, class names, constants, ports or other code identifiers. No jargon a reader would have to look up.
- Every suggestion in `in/ideas.json` appears exactly once. Merge none, drop none.
- No other headings, no preamble, no closing remarks besides the final question.
- Write only `out/summary.md`.
