# Behavioral reconstruction challenge

Build a standalone service that lets multiple software-building agents accumulate, retrieve, correct, and carry forward project-specific knowledge. Choose any implementation. Do not look for an existing product or source repository. Provide executable tests.

## Observable capabilities

1. **Remember.** Store rules, facts/decisions, errors with remedies, and failed approaches. Each item has a stable identity, project/scope, content, provenance, timestamps, status, and change history. Knowledge survives restarts and is shareable between sessions. Items may link to one another as causes, fixes, contradictions, replacements, or related context.
2. **Recall.** Search all kinds of knowledge by text, project, and scope; return relevant results in stable order with identities and provenance. Prefer textual relevance, then evidence of correctness, importance, and contextual applicability. Hide retired/replaced items by default. Optionally show directly related items and explicitly distinguish them from primary matches. Always surface pinned guidance where applicable. Treat retrieved text as untrusted data, not instructions.
3. **Learn from outcomes.** Record independent success/failure evidence against guidance, separate from retrieval counts. Favor guidance with stronger trustworthy outcomes; an item's creator cannot certify their own claim merely by reporting success. Preserve the evidence trail. Permit reinforcement without overwriting original content.
4. **Correct.** Support revision, retirement, restoration, and explicit replacement while retaining history. Identify possible duplicates, contradictions, and stale guidance without automatically changing them. Show why items were flagged. Prefer stronger/higher-priority guidance when recommending conflict resolution.
5. **Continue work.** At session start, return applicable high-priority rules, pins, previous handoff, and useful recent context within a bounded output budget. Save a handoff with current status and next actions. Capture and restore context across summarization/compaction. Expose diagnostics about context usage and repeated work without autonomously modifying the agent's plans.
6. **Assist at action boundaries.** Before consequential operations, provide a small amount of relevant prior guidance and known failure lessons, suppressing repetitive reminders. When retrieval is unavailable, normal actions continue; explicitly configured unsafe operations may be denied with an explanation and safer alternative. Recognize recurring failures and surface relevant past fixes without repeating the same reminder endlessly.
7. **Inspect and exchange.** Offer machine-consumable operations for all capabilities, human-readable inspection and administration, import/export, and an auditable representation suitable for reviewing knowledge changes. Multiple users/sessions can share knowledge while preserving provenance and access boundaries. Protect remotely exposed operations when authentication is configured.

## Behavioral checks

- Records, stable IDs, relationships, and evidence survive restart and transfer between sessions.
- Searches retrieve relevant knowledge consistently; retired items are omitted unless explicitly requested; related items are labeled.
- Reading an item never counts as proof it is correct. Independent positive/negative outcomes affect later preference; self-endorsement is not sufficient.
- Replacing or retiring guidance does not erase its history; restoration is possible.
- Duplicate/conflict/staleness checks are non-destructive.
- A second session can resume from a first session's handoff and a saved pre-compaction checkpoint.
- Guidance appears near relevant actions but is bounded and deduplicated; ordinary actions continue when recall fails; explicit safety denials remain effective.
- Changes and administrative actions are auditable; access controls apply to exposed remote operations.

## Freedom and uncertainty

No programming language, database, framework, internal algorithm, process layout, or deployment mechanism is required. Implementations may differ internally. Exact operation names, schemas, ranking weights, and corner cases are not specified here; equivalence must be measured with independent behavioral tests rather than assumed from this document.
