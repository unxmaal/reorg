# kb — clean-room implementation plan

Derived from `spec.md` alone. No existing system was consulted.

## 1. Key decisions

| Area | Decision | Why |
| --- | --- | --- |
| Language | Python 3.12 | Mature MCP SDK, fast to build, strong testing tools. Go if a single static binary becomes a requirement. |
| Storage | SQLite (WAL, FTS5) behind a `Store` interface | Durable single file; deterministic BM25 ranking; transactional writes. Postgres adapter later. |
| Core | One domain library holds all behavior | Every interface calls it, so interfaces can't drift. |
| Interfaces | HTTP JSON API (FastAPI/OpenAPI), MCP (stdio + streamable HTTP), CLI, admin web UI (Jinja + htmx) | Machine use and human inspection. |
| IDs | ULIDs | Stable, sortable, merge-safe across instances. |
| Identity | Authorship comes from the auth token, never from client claims | Needed to enforce "you can't certify your own claim". |
| Ranking | Fixed tiered scoring with explicit tie-break | Stable, testable order. |
| Hooks | Thin client with locally cached safety rules | Normal actions continue when the service is down; denials still apply. |
| Audit | Hash-chained append-only log + git-friendly Markdown export | Tampering detectable; changes reviewable as diffs. |

## 2. Data model

| Table | Holds | Notes |
| --- | --- | --- |
| `items` | `id`, `kind` (rule, fact, decision, error, failed_approach, handoff, checkpoint), `project`, `scope`, `title`, `body`, `remedy`, `priority` (critical/high/normal/low), `pinned`, `status` (active/retired/superseded), `version`, `content_hash`, `tags`, timestamps; provenance `created_by`, `session_id`, `source` | Scope is a path like `api/db/migrations`; `*` = everywhere. |
| `item_versions` | Full snapshot after every change, who and why | Never overwritten in place. |
| `links` | src, dst, type (causes, fixes, contradicts, replaces, related), who, when | |
| `evidence` | item, outcome (success/failure), reporter, session, context, note, `independent` | `independent` = false when reporter created the item. |
| `retrieval_log` | Reads | Diagnostics and reminder dedup only; never affects trust. |
| `sessions`, `reminders_shown` | Session lifecycle; what was shown when | |
| `audit_log` | Every mutation and admin action, with `prev_hash` | Hash chain. |
| `principals`, `tokens` | Identities, hashed tokens, per-project role grants | |
| `policies` | Deny rules for actions | Also cached locally by the hook client. |

Migrations are numbered SQL files; schema version recorded in the DB and every export.

## 3. Capabilities

### Remember
- Per-kind validation: an error needs a remedy, or is marked `open`.
- Each save writes version 1 and an audit entry.
- Identical content in the same project+scope returns the existing ID.

### Recall
Inputs: `q`, `project`, `scope`, `kinds`, `include_retired`, `expand_links`, `limit`.
1. Candidates: FTS5 BM25, filtered by project. Scope matches if equal, a parent, or `*`.
2. Score: `1000*rel_band + 100*trust + 10*priority + scope_fit`. `rel_band` = BM25 normalized, rounded to 2 decimals. Tie-break `updated_at` desc, then `id` asc.
3. Retired/replaced hidden unless `include_retired`.
4. Return `results`, `pinned` (always when scope applies, even with no text match, outside `limit`), `related` (only when expanding; each has `via` link type and `from` id).
5. Stored text returned in a field marked `trust: "untrusted_data"`, fenced in text output, control chars stripped. Injection-looking text flagged, never altered.

### Learn from outcomes
- `trust = (s+1)/(s+f+2)`, independent evidence only. Creator's own success stored, weight 0.
- One count per reporter per item per 24 h.
- Failure evidence counts from anyone, including the creator.
- `reinforce` adds evidence/notes without changing original content.

### Correct
- `revise` (requires `expected_version`), `retire(reason)`, `restore`, `replace(old,new)` (adds replaces link, old → superseded; restore keeps the link, marked historical).
- `hygiene_scan` never mutates; findings carry reason codes:
    - Duplicates: trigram/MinHash similarity over threshold, same project+kind; shows score and overlapping terms.
    - Contradictions: explicit links; same scope + high similarity + opposite wording; rule recommending what a failed_approach warns against.
    - Staleness: no edits/evidence for N days, mostly negative recent evidence, or paths missing from a client-supplied manifest.
- Suggested resolution: priority, then trust, then recency. Advisory; acknowledging a flag is audited.

### Continue work
- `session_start(project, scope, budget_tokens)`: greedy pack of pins → critical/high rules → latest handoff → open/recurring errors → recent decisions. Overflow listed by ID+title. Deterministic.
- `handoff_save`: status, next actions, blockers, refs. Latest per project/scope/lane; older in history.
- `checkpoint_save` / `checkpoint_restore`: summary, working set, open to-dos before compaction.
- `diagnostics` (read-only): tokens served, repeated queries, repeated error fingerprints, retried failed approaches.

### Action boundaries
- `preflight(action)` (type, command, paths, project, session) → ≤3 guidance items within a char budget + `decision: allow|deny` with reason and safer alternative.
- Dedup per session with cooldown; re-show if context changes or failure recurs.
- `report_failure(command, error_text)`: normalize (strip numbers, paths, hex, timestamps), fingerprint, match prior errors by fingerprint then text. Remind on occurrences 1, 2, 4, then one "recurring ×N" diagnostic.
- `kb-hook`: 300 ms timeout, fails open; checks deny rules from local `policies.yaml` before calling the service.
- ~20-line adapters for SessionStart, PreToolUse, PostToolUse, PreCompact hooks.

### Inspect and exchange
- MCP tools and HTTP endpoints call the same core functions.
- CLI: `kb search`, `kb show <id> --history`, `kb diff <id> v2 v3`, `kb hygiene`, `kb audit verify`, token/grant admin.
- Web UI: items, history diffs, evidence, hygiene flags, audit log.
- Export/import: JSONL + manifest (schema version, checksums); idempotent by ID+version; conflict policy `skip|newer|fork`.
- `kb export --format tree`: `items/<kind>/<id>.md` with sorted YAML frontmatter + `links.jsonl` + `evidence.jsonl`; round-trips.

## 4. Security and multi-user
- Localhost by default; stdio trusts the local user.
- With tokens configured: missing/bad → 401; no project access → 403.
- Roles reader/contributor/admin, per project.
- All writes and admin actions in the hash-chained audit log; `kb audit verify`.
- SQLite WAL + busy timeout; one server writer.

## 5. Repo layout
```
kb/
  core/        models, store/, ranking, trust, hygiene, packing, fingerprint, policy, audit
  api/http.py  api/mcp.py  cli.py  web/
  hooks/       kb-hook + adapters/
  migrations/
tests/
  unit/  behavioral/  property/
Makefile       test / lint / typecheck / serve
```

## 6. Tests
Black-box suite: real server on a temp DB, every test run over both HTTP and MCP.

| Spec check | Test |
| --- | --- |
| Persistence/transfer | Create items, links, evidence; restart; all intact. Export A → import B: identical. |
| Search | Stable order over 50 runs; retired hidden until requested; related labeled; pinned shown with zero text match. |
| Evidence | 100 reads don't change ranking; independent success raises; self-success does nothing; independent failure lowers; trail listable. |
| Correction | After replace/retire/restore: full history, correct search at each step. |
| Hygiene | DB snapshot hash identical before/after scan; reason codes present. |
| Continuation | Session A saves handoff+checkpoint; session B (other token) resumes; `session_start` within budget. |
| Action boundaries | ≤K items and size cap; dedup; recurring failure surfaces fix then backs off; server down: normal allowed, configured dangerous command denied with alternative. |
| Audit/access | Every mutation audited; tampering breaks verify; 401/403; injection text returned as flagged data. |

Property tests: deterministic order, export/import round-trip, monotonic versions. CI: pytest, ruff, mypy --strict.

## 7. Milestones
1. Core storage: schema, CRUD, versions, links, audit, persistence.
2. Recall: search, ranking, pins, related, scope.
3. Evidence and trust.
4. Correction and hygiene.
5. Continuation.
6. Action boundaries, `kb-hook`, service-down tests.
7. Interfaces: MCP/HTTP parity, CLI, web UI.
8. Exchange and auth.
9. Hardening: full suite green on both transports.

## 8. Risks / open questions
| Risk | Mitigation |
| --- | --- |
| Contradiction detection is heuristic | Label "possible"; tune on fixtures. |
| Trust gamed with multiple identities | One token per real principal; optional admin-weighted reporters. |
| Token estimates approximate | chars/4 is conservative; tiktoken optional. |
| SQLite single writer | Postgres adapter for busy multi-host. |

- [ ] Persist hygiene flags with acknowledgement, or recompute each scan? Leaning persist.
