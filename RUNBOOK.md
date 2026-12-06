# reorg runbook

Build `reorg`, a toolkit that runs three agents in sequence against a target repo:

1. **Distill.** An informed agent reads the target and writes `essence.md`: purpose, people, values, tensions, non-goals, lessons. No mechanisms unless one is essential and justified. A separate naive agent checks the essence for leaked implementation detail; the distiller revises until it is clean or the round limit is hit.
2. **Design.** A naive agent sees only `essence.md` and writes a fresh architecture, `design.md`. Run N times.
3. **Compare.** A naive agent sees the essence, one design, and a history-stripped snapshot of the original's code, and lists ideas where the new design may be better, as `ideas.json`. A final agent clusters ideas across the N comparisons so convergent ideas stand out.

the owner scores each idea (`known`, `novel_wrong`, `novel_adopt`). The adopt rate is the measure of the hypothesis.

## How to work this runbook

- One step per subagent. Steps are listed in an order that always works serially, but agents may run in parallel on steps that do not block each other. A step may start once every step in its **Needs** column below is committed. Two steps that touch the same file never run at the same time.
- Parallel agents each work in their own git worktree (`isolation: "worktree"`), rebase onto `main` before committing, and fast-forward `main`. A rebase conflict means two agents broke the same-file rule: stop and report.
- Each step lists the files it may touch. Touch nothing else.

### Dependencies

| Step | Needs | Notes |
| --- | --- | --- |
| 0.1 | none | Everything else waits on this |
| 1.1 → 1.2 → 1.3 | 0.1 | Serial: all touch `paths.py` |
| 2.1 → 2.2 → 2.3 → 2.4 | 1.2 | Serial: all touch `sandbox.py` |
| 3.1 → 3.2 → 3.3 | 0.1 | Serial: all touch `snapshot.py`. Parallel with phases 1, 2, 5, 6 |
| 4.1 → 4.2 → 4.3 → 4.4 → 4.5 | 2.4 | Serial: all touch `agent.py` |
| 5.1 → 5.2 → 5.3 → 5.4 → 5.5 | 0.1 | Serial: all touch `schemas.py`. Parallel with phases 1 to 4 |
| 6.1 | 0.1 | |
| 6.2, 6.4, 6.5 | 6.1 | Parallel with each other |
| 6.3 | 6.1, 5.1 | Embeds the `LeakReport` shape |
| 6.6 | 6.1, 5.2 | Embeds the `IdeaList` shape |
| 6.7 | 6.1, 5.3 | Embeds the `ClusterList` shape |
| 7.1 → 7.6 | 1.3, phase 3, 4.5, 5.5, all of phase 6 | Serial: all touch `steps.py` |
| 8.1 → 8.4 | 7.6 | Serial: `pipeline.py` |
| 9.1 → 9.5 | 8.4 | Serial: `cli.py` |
| 10.1 | none | the owner, any time |
| 10.2 | 9.1, 10.1 | |
| 10.3 → 10.4 | 10.2, 9.5 | |
| 11.1 | 9.5 | |
| 11.2 | 10.3 | |

Widest point: after 0.1, four agents can run at once (paths→sandbox→agent, snapshot, schemas, prompt renderer then six prompts).
- Red/green, every step that has a **Test**:
  1. Write the test exactly as described.
  2. Run `uv run pytest <test file> -q`. It must fail, and for the reason the step names (missing module, missing function, wrong value). A failure for any other reason (syntax error, bad fixture) means the test is wrong: fix the test, not the code.
  3. Write the minimum code that makes it pass.
  4. Run `make check` (ruff + full pytest). All green.
  5. Commit: `git add <listed files> && git commit -m "step X.Y: <title>"`.
- Report back: the red failure line, the green summary line, the commit sha.
- More than two failed attempts at green: stop and report the error text. Do not widen scope to get past it.
- Python only through `uv` (`uv run`, `uv add`). Never bare `python` or `pip`.
- No docstrings longer than one line. No new `.md` files other than prompts under `src/reorg/prompts/`.
- Tests never call the real `claude` binary, except those marked `live` in phase 10.

## Fixed decisions (do not revisit)

| Area | Decision |
| --- | --- |
| Language | Python 3.12, src layout, package `reorg`, managed by uv |
| Deps | runtime: `pydantic`; dev: `pytest`, `ruff` |
| Storage | Plain files under `REORG_HOME` (default `~/.reorg`): `runs/<run_id>/` |
| Agent binary | `claude -p --bare`, prompt on stdin, cwd = sandbox. Auth via `ANTHROPIC_API_KEY` (bare mode never reads OAuth or keychain) |
| Agent tools | Only from `Read, Write, Edit, Glob, Grep`. Never `Bash`, `WebFetch`, `WebSearch`, `Agent`: Bash escapes the sandbox, web lets a naive agent look up the original |
| Isolation | Each agent gets a fresh sandbox dir: `in/` (allowed inputs), `out/` (expected outputs), its own empty `home/` used as `HOME` and `CLAUDE_CONFIG_DIR`, a scrubbed env, no MCP servers |
| Audit | Every sandbox writes `MANIFEST.txt` (what the agent could see), `PROMPT.md`, `transcript.json`, `stderr.log` |
| Run layout | `runs/<run_id>/run.json`, `sandboxes/<step>/`, `artifacts/` (essence.vN.md, leak.vN.json, designs/design-i.md, ideas/ideas-i.json, clusters.json), `scores.jsonl` |

---

## Phase 0: scaffold

### 0.1 Package skeleton
Files: `pyproject.toml`, `src/reorg/__init__.py`, `tests/test_smoke.py`, `Makefile`, `.gitignore`
- `uv init --package --lib --name reorg` style layout (src). `uv add pydantic`, `uv add --dev pytest ruff`.
- `Makefile` target `check`: `uv run ruff check src tests && uv run pytest -q -m "not live"`. Register the `live` marker in `pyproject.toml` under `[tool.pytest.ini_options]`.
- **Test** `tests/test_smoke.py`: `import reorg; assert reorg.__version__ == "0.1.0"`.
- Red reason: `ModuleNotFoundError` or missing `__version__`.

---

## Phase 1: paths

### 1.1 reorg_home and run ids
Files: `src/reorg/paths.py`, `tests/test_paths.py`
- `reorg_home() -> Path`: `$REORG_HOME` if set, else `~/.reorg`. Creates it.
- `new_run_id() -> str`: `YYYYMMDDTHHMMSSZ-<6 hex>` in UTC.
- **Test**: with `monkeypatch.setenv("REORG_HOME", tmp_path/"h")` the function returns that path and it exists. Two ids differ; ids generated a second apart sort in time order (patch the clock, do not sleep). Id matches regex `^\d{8}T\d{6}Z-[0-9a-f]{6}$`.

### 1.2 Clean-ancestry guard
Files: `src/reorg/paths.py`, `tests/test_paths.py`
- `class ContaminationError(Exception)`.
- `assert_clean_ancestry(path: Path) -> None`: walk `path` and every parent to `/`. Raise `ContaminationError` naming the offending file if any contains `CLAUDE.md`, `AGENTS.md`, or a `.claude` dir. Exception: `Path.home()/".claude"` is allowed (the user's config dir exists on every machine; bare mode ignores it).
- **Test**: clean `tmp_path` tree passes; a `CLAUDE.md` two levels up raises and the message names it; an `AGENTS.md` raises; a `.claude/` dir raises. Patch `Path.home` to a tmp dir for the exception case.

### 1.3 Run directory
Files: `src/reorg/paths.py`, `tests/test_paths.py`
- `create_run(home: Path, run_id: str) -> Path`: makes `home/runs/<run_id>/` with `sandboxes/`, `artifacts/`, `artifacts/designs/`, `artifacts/ideas/`. Raises `FileExistsError` if the run exists.
- **Test**: dirs exist; second call raises.

---

## Phase 2: sandboxes

### 2.1 Create a sandbox
Files: `src/reorg/sandbox.py`, `tests/test_sandbox.py`
- `create(run_dir: Path, name: str) -> Path`: makes `run_dir/sandboxes/<name>/` with `in/`, `out/`, `home/`. Calls `assert_clean_ancestry` on it. Raises if it exists.
- **Test**: three subdirs exist and are empty; a run dir under a tree with `CLAUDE.md` raises `ContaminationError`; a duplicate name raises.

### 2.2 Add a file
Files: `src/reorg/sandbox.py`, `tests/test_sandbox.py`
- `add_file(sb: Path, src: Path, dest: str) -> Path`: copies into `sb/in/<dest>`, making parents. Raises `ValueError` if the resolved destination is outside `sb/in`.
- **Test**: content copied; `dest="../out/x"` raises; `dest="/etc/x"` raises.

### 2.3 Add a tree
Files: `src/reorg/sandbox.py`, `tests/test_sandbox.py`
- `ALWAYS_EXCLUDE = (".git", "CLAUDE.md", "AGENTS.md", ".claude", ".mcp.json", ".env")`.
- `add_tree(sb, src_dir, dest, exclude=()) -> Path`: copies `src_dir` into `sb/in/<dest>`, skipping any path whose name matches `ALWAYS_EXCLUDE` or whose relative path matches an `exclude` glob (`fnmatch`). Does not follow symlinks; skips them.
- **Test**: fixture tree with `.git/`, `CLAUDE.md`, `sub/AGENTS.md`, `.env`, `keep.py`, `docs/adr/1.md`, and a symlink. With `exclude=("docs/adr/*",)` only `keep.py` arrives.

### 2.4 Manifest
Files: `src/reorg/sandbox.py`, `tests/test_sandbox.py`
- `write_manifest(sb) -> list[str]`: sorted posix relative paths of every file under `sb/in`, written one per line to `sb/MANIFEST.txt`, returned.
- **Test**: after adding two files and a tree, the list and the file contents match the expected sorted list.

---

## Phase 3: target snapshots

Tests in this phase build a fixture git repo in `tmp_path` with `git init`, set `user.name`/`user.email` locally, and make 3 commits. Put that in `tests/conftest.py` as fixture `git_repo` in step 3.1.

### 3.1 Code snapshot
Files: `src/reorg/snapshot.py`, `tests/conftest.py`, `tests/test_snapshot.py`
- `code(repo: Path, dest: Path) -> str`: `git -C repo archive HEAD | tar -x -C dest` (use `subprocess` with a pipe, no shell). Returns the HEAD sha.
- **Test**: an untracked file in the repo is absent from `dest`; `.git` is absent; tracked files present; returned sha equals `git rev-parse HEAD`.

### 3.2 Strip history-bearing docs
Files: `src/reorg/snapshot.py`, `tests/test_snapshot.py`
- `HISTORY_GLOBS = ("CHANGELOG*", "HISTORY*", "NEWS*", "RELEASE*", "docs/adr/*", "docs/decisions/*", "*.orig", "*.rej")`.
- `strip_history(dest: Path, globs=HISTORY_GLOBS) -> list[str]`: deletes matching files (match relative posix path and bare name), returns sorted removed paths.
- **Test**: fixture dir with `CHANGELOG.md`, `sub/NEWS.txt`, `docs/adr/0001.md`, `src/a.py`: only `src/a.py` survives; return value lists the three.

### 3.3 History text
Files: `src/reorg/snapshot.py`, `tests/test_snapshot.py`
- `history(repo: Path, dest_file: Path, max_commits: int = 2000) -> int`: writes `git log --stat --date=short -n <max>` output; returns commit count written.
- **Test**: fixture repo: file contains all 3 commit subjects; returns 3; `max_commits=1` returns 1.

---

## Phase 4: agent runner

### 4.1 AgentSpec
Files: `src/reorg/agent.py`, `tests/test_agent.py`
- `FORBIDDEN_TOOLS = {"Bash", "WebFetch", "WebSearch", "Agent", "Task", "NotebookEdit"}`; `ALLOWED_TOOLS = {"Read", "Write", "Edit", "Glob", "Grep"}`.
- Frozen dataclass `AgentSpec(name, prompt, tools, expected_outputs, budget_usd=5.0, model="opus", timeout_s=3600)`. `__post_init__` raises `ValueError` if any tool is outside `ALLOWED_TOOLS` (message names it), or if `expected_outputs` is empty, or if any expected output is absolute or contains `..`.
- **Test**: valid spec builds; `tools=("Read","Bash")` raises naming Bash; `expected_outputs=()` raises; `("../x",)` raises.

### 4.2 Build argv
Files: `src/reorg/agent.py`, `tests/test_agent.py`
- `build_argv(spec, binary="claude") -> list[str]`, exactly:
  `[binary, "-p", "--bare", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}', "--tools", ",".join(sorted(spec.tools)), "--permission-mode", "acceptEdits", "--no-session-persistence", "--disable-slash-commands", "--output-format", "json", "--max-budget-usd", str(spec.budget_usd), "--model", spec.model]`
- **Test**: equality against that literal list for a sample spec; `--dangerously-skip-permissions` never present.

### 4.3 Build env
Files: `src/reorg/agent.py`, `tests/test_agent.py`
- `KEEP_ENV = ("PATH", "LANG", "LC_ALL", "TERM", "ANTHROPIC_API_KEY")`.
- `build_env(base: Mapping[str,str], home: Path) -> dict`: only `KEEP_ENV` keys present in `base`, plus `HOME=str(home)`, `CLAUDE_CONFIG_DIR=str(home/".claude")`. Raises `RuntimeError("ANTHROPIC_API_KEY not set ...")` if the key is missing and `base` lacks `REORG_FAKE_AGENT=1`; when the fake flag is set, pass it through too.
- **Test**: base with `PATH`, `ANTHROPIC_API_KEY`, `MCM_URL`, `CLAUDE_CODE_FOO`, `GITHUB_TOKEN`: result has PATH, key, HOME, CLAUDE_CONFIG_DIR only. Missing key raises. Fake flag without key passes.

### 4.4 Run with an injected runner
Files: `src/reorg/agent.py`, `tests/test_agent.py`
- `AgentResult` dataclass: `ok: bool, returncode: int, missing_outputs: list[str], cost_usd: float | None`.
- `run(spec, sb, *, runner=subprocess.run, binary="claude", base_env=os.environ) -> AgentResult`:
  1. Write `sb/PROMPT.md` = `spec.prompt`; call `sandbox.write_manifest(sb)`.
  2. `runner(argv, cwd=sb, env=build_env(base_env, sb/"home"), input=spec.prompt, capture_output=True, text=True, timeout=spec.timeout_s)`.
  3. Write stdout to `sb/transcript.json`, stderr to `sb/stderr.log`.
  4. `cost_usd` = `json.loads(stdout)["total_cost_usd"]` if parseable, else `None`.
  5. `missing_outputs` = expected outputs not present under `sb/out`. `ok = returncode == 0 and not missing_outputs`.
- **Test** with a fake `runner` function (no subprocess) that records its kwargs and writes outputs: cwd is `sb`; `input` equals the prompt; `PROMPT.md` and `MANIFEST.txt` exist; cost parsed from `{"total_cost_usd": 0.42}`; a runner that writes nothing yields `ok=False` and the missing list; returncode 1 yields `ok=False`.

### 4.5 Fake claude binary, end to end through a real subprocess
Files: `tests/fakes/fake_claude.py`, `tests/test_agent_subprocess.py`
- `fake_claude.py` (executable, `#!/usr/bin/env -S uv run --script` not needed: tests call it as `[sys.executable, path]` via a `binary` wrapper, so add `run(..., binary=...)` support for a list prefix if needed: `binary: str | list[str]`). Behavior: read stdin; read `REORG_FAKE_SCRIPT` env? No: env is scrubbed. Instead it reads `./fake_plan.json` from its cwd (the sandbox), which the test writes: `{"files": {"out/x.md": "content"}, "exit": 0}`. It also writes `out/observed.json` with `{"cwd": os.getcwd(), "env": dict(os.environ), "argv": sys.argv}` and prints `{"total_cost_usd": 0.01}`.
- Pass `REORG_FAKE_AGENT=1` in `base_env` so `build_env` permits no key.
- **Test**: real subprocess run: `ok`; `observed.json` shows cwd == sandbox, `HOME` == `sb/home`, no `MCM_*`/`GITHUB_*` keys, argv contains `--bare`.
- Red reason: `binary` does not accept a list yet, or the fake is missing.

---

## Phase 5: output schemas

### 5.1 Leak report
Files: `src/reorg/schemas.py`, `tests/test_schemas.py`
- pydantic `LeakFlag(line: int >= 1, text: str non-empty, category: Literal["mechanism","name","feature_list","other"], reason: str non-empty)`; `LeakReport(flags: list[LeakFlag])`.
- **Test**: valid parse; `line=0` fails; unknown category fails; empty flags list is valid.

### 5.2 Ideas
Files: `src/reorg/schemas.py`, `tests/test_schemas.py`
- `Idea(id: str matching ^[a-z0-9-]{3,60}$, title, new_design_does, original_does, why_better, adoption_cost: Literal["S","M","L"], risk: str, evidence: list[str] min 1)`; `IdeaList(ideas: list[Idea] max 25)`, validator: ids unique.
- **Test**: valid; duplicate ids fail; bad id fails; 26 ideas fail; empty evidence fails.

### 5.3 Clusters
Files: `src/reorg/schemas.py`, `tests/test_schemas.py`
- `IdeaRef` = string `"<design_index>:<idea_id>"`, regex `^\d+:[a-z0-9-]{3,60}$`. `Cluster(id, title, members: list[IdeaRef] min 1)`; `ClusterList(clusters)`, validator: no ref in two clusters.
- **Test**: valid; shared member across clusters fails; malformed ref fails.

### 5.4 Verdicts
Files: `src/reorg/schemas.py`, `tests/test_schemas.py`
- `Verdict(ref: IdeaRef, verdict: Literal["known","novel_wrong","novel_adopt"], note: str = "", scored_at: datetime)`.
- **Test**: valid; bad verdict fails.

### 5.5 Loader
Files: `src/reorg/schemas.py`, `tests/test_schemas.py`
- `class SchemaError(Exception)`; `load(path: Path, model: type[T]) -> T`: parse JSON, validate; on any failure raise `SchemaError` whose message contains the path and the first validation error.
- **Test**: good file loads; bad JSON raises with path in message; schema-invalid raises with path.

---

## Phase 6: prompts

Prompts live in `src/reorg/prompts/*.md`, are shipped as package data, and are rendered with `string.Template` (`$var`). Tests here are structural: they pin what each prompt must demand, not its wording. When writing prompt text: plain direct sentences, second person, no filler.

### 6.1 Renderer
Files: `src/reorg/prompts/__init__.py`, `src/reorg/prompts/_test.md`, `tests/test_prompts.py`, `pyproject.toml` (package data if needed)
- `render(name: str, **vars) -> str`: loads `<name>.md` via `importlib.resources`, `Template.substitute`. Unknown name raises `FileNotFoundError`; missing var raises `KeyError`.
- `_test.md` contains `Hello $who`.
- **Test**: `render("_test", who="x") == "Hello x"` (strip trailing newline); missing var raises; unknown name raises.

### 6.2 distill.md
Files: `src/reorg/prompts/distill.md`, `tests/test_prompt_distill.py`
Inputs it describes: `in/original/` (code), `in/history.txt` (git log). Output: `out/essence.md`.
Must instruct:
- Write what the project is for and why it exists, as if to someone who will rebuild it from nothing and must not be able to recognize the original.
- Required headings, in order: `## Purpose`, `## People and what they are trying to do`, `## Values and priorities`, `## Tensions and trade-offs`, `## Non-goals`, `## Lessons, stated as needs`, `## Essential constraints`.
- Lessons come from history (reverts, repeated fixes, abandoned paths), each phrased as a need ("X must stay true even when Y"), never as the fix that was applied.
- Never name: the project, its products, languages, frameworks, libraries, file or module names, commands, config keys, protocols, vendors. Use generic nouns.
- No feature list. Describe needs, not capabilities of the existing system.
- `Essential constraints` may name a mechanism only if the need cannot be stated without it, each with a one-line justification. Expect this section to be short or empty.
- Target length 600 to 1500 words.
- **Test**: rendered text contains each of the seven headings, `out/essence.md`, `in/history.txt`, and the words `Never name` and `justification`.

### 6.3 leak_check.md
Files: `src/reorg/prompts/leak_check.md`, `tests/test_prompt_leak_check.py`
Input: `in/essence.md` only. Output: `out/leak.json` matching `LeakReport` (embed the JSON shape in the prompt as an example).
Must instruct: flag every line that (a) describes how something is built rather than what is needed (`mechanism`), (b) names a project, product, language, library, file, command or vendor (`name`), (c) reads like a menu of an existing product's features (`feature_list`). Quote the line and give its 1-based line number. Flags in `## Essential constraints` that carry a justification are allowed; flag only unjustified ones. If nothing is wrong, write `{"flags": []}`.
- **Test**: contains `out/leak.json`, the three category literals, `{"flags": []}`, `Essential constraints`.

### 6.4 revise.md
Files: `src/reorg/prompts/revise.md`, `tests/test_prompt_revise.py`
Inputs: `in/essence.md`, `in/leak.json`, `in/original/`, `in/history.txt`. Output: `out/essence.md`.
Must instruct: rewrite each flagged line as a need, or move it to `Essential constraints` with a justification, or delete it. Keep the seven headings. Change nothing unflagged unless needed for coherence.
- **Test**: contains both input names, `out/essence.md`, and `Essential constraints`.

### 6.5 design.md
Files: `src/reorg/prompts/design.md`, `tests/test_prompt_design.py`
Input: `in/essence.md` only. Output: `out/design.md`.
Must instruct:
- Design a system that meets the essence, from first principles. Do not try to identify, recall or reproduce any existing product; if one comes to mind, design away from it.
- Required headings: `## Overview`, `## Core concepts`, `## Components and responsibilities`, `## Data model`, `## Key flows`, `## Decisions` (each: choice, alternatives considered, why), `## Deliberately left out`.
- Prefer the smallest design that meets every need. Name concrete technologies where a choice matters.
- **Test**: contains the seven headings, `in/essence.md`, `out/design.md`, `existing product`.

### 6.6 compare.md
Files: `src/reorg/prompts/compare.md`, `tests/test_prompt_compare.py`
Inputs: `in/essence.md`, `in/design.md`, `in/original/`. Output: `out/ideas.json` matching `IdeaList` (embed an example with one idea).
Must instruct:
- Find places where the design does something materially different from the original and might serve the essence better: simpler structure, a concept the original lacks, a responsibility moved, a whole subsystem made unnecessary.
- Each idea cites evidence: at least one path under `in/original/` and/or a heading in `in/design.md`.
- Not defects alone. Every idea pairs what the original does with what the design does instead.
- Rank by expected value to the original, best first. At most 20.
- Be honest where the original is better; those are not ideas, leave them out.
- **Test**: contains the three inputs, `out/ideas.json`, `evidence`, `At most 20`.

### 6.7 cluster.md
Files: `src/reorg/prompts/cluster.md`, `tests/test_prompt_cluster.py`
Input: `in/ideas/ideas-<i>.json` for each design. Output: `out/clusters.json` matching `ClusterList` (embed example).
Must instruct: group ideas that are the same underlying idea across designs; every idea ref `<i>:<id>` appears in exactly one cluster; singletons are their own cluster; title each cluster in one line.
- **Test**: contains `out/clusters.json`, `exactly one cluster`, and the ref format `<i>:<id>`.

---

## Phase 7: steps

Each step function takes a `Ctx` dataclass created in 7.1: `run_dir: Path, repo: Path, runner, binary, base_env, model: str, budget_usd: float`. Tests build a `Ctx` with a fake `runner` function that writes scripted outputs into `cwd/out` and returns a completed-process-like object; put a reusable `FakeRunner` (maps sandbox name prefix to files to write, records calls) in `tests/conftest.py`.

Common shape for every step: create sandbox, populate `in/`, render prompt, build `AgentSpec`, `agent.run`, raise `StepFailed(step, result)` if not ok, validate output schema where one exists, copy output to `artifacts/`, return the artifact path and `AgentResult`.

### 7.1 Ctx, StepFailed, distill
Files: `src/reorg/steps.py`, `tests/conftest.py`, `tests/test_steps.py`
- `distill(ctx) -> (Path, AgentResult)`: sandbox `distill`; `in/original/` from `snapshot.code` (history docs kept: the distiller should see them); `in/history.txt` from `snapshot.history`; prompt `distill`; tools `Read, Write, Glob, Grep`; output `out/essence.md` -> `artifacts/essence.v1.md`.
- **Test**: manifest contains `history.txt` and an `original/` file; artifact content equals what the fake wrote; fake writing nothing raises `StepFailed`.

### 7.2 leak_check
Files: `src/reorg/steps.py`, `tests/test_steps.py`
- `leak_check(ctx, essence: Path, round: int) -> (LeakReport, AgentResult)`: sandbox `leak-<round>`; `in/essence.md` only; tools `Read, Write`; output validated with `LeakReport` -> `artifacts/leak.v<round>.json`.
- **Test**: manifest is exactly `["essence.md"]`; invalid JSON from the fake raises `SchemaError`.

### 7.3 revise
Files: `src/reorg/steps.py`, `tests/test_steps.py`
- `revise(ctx, essence, leak_json, round) -> (Path, AgentResult)`: sandbox `revise-<round>`; inputs per 6.4; output -> `artifacts/essence.v<round+1>.md`.
- **Test**: manifest contains `essence.md`, `leak.json`, `history.txt`; artifact name correct.

### 7.4 design
Files: `src/reorg/steps.py`, `tests/test_steps.py`
- `design(ctx, essence, index) -> (Path, AgentResult)`: sandbox `design-<index>`; `in/essence.md` only; tools `Read, Write, Edit`; output -> `artifacts/designs/design-<index>.md`.
- **Test**: manifest is exactly `["essence.md"]`.

### 7.5 compare
Files: `src/reorg/steps.py`, `tests/test_steps.py`
- `compare(ctx, essence, design, index) -> (IdeaList, AgentResult)`: sandbox `compare-<index>`; `in/essence.md`, `in/design.md`, `in/original/` = `snapshot.code` then `snapshot.strip_history`. No `history.txt`. Tools `Read, Write, Glob, Grep`. Validated `IdeaList` -> `artifacts/ideas/ideas-<index>.json`.
- **Test**: fixture repo has `CHANGELOG.md`; manifest has no `history.txt`, no `CHANGELOG.md`, no `.git`; contains `design.md`.

### 7.6 cluster
Files: `src/reorg/steps.py`, `tests/test_steps.py`
- `cluster(ctx, idea_files: list[Path]) -> (ClusterList, AgentResult)`: sandbox `cluster`; `in/ideas/ideas-<i>.json` each; validated -> `artifacts/clusters.json`. Additionally verify in code that the cluster refs are exactly the set of all `<i>:<id>` in the inputs; mismatch raises `SchemaError` listing missing and extra refs.
- **Test**: valid case passes; fake output omitting one ref raises naming it.

---

## Phase 8: pipeline

### 8.1 run.json and the happy path
Files: `src/reorg/pipeline.py`, `tests/test_pipeline.py`
- `run_all(ctx, designs: int = 3, max_leak_rounds: int = 2) -> dict`: writes `run.json` at start (`repo`, `head_sha`, `designs`, `max_leak_rounds`, `model`, `started_at`, `status: "running"`, `steps: []`) and updates it after every step (append `{step, ok, cost_usd}`).
  Order: distill; loop `round = 1..max_leak_rounds`: leak_check; if no flags break; else revise. After the loop, if the last leak_check had flags, run one final leak_check on the latest essence and record `residual_flags` (count) in run.json. Then design 1..N, compare 1..N, cluster. Final essence path recorded as `essence`. `status: "done"`.
- **Test** with `FakeRunner` scripted: leak-1 returns 2 flags, leak-2 returns none. Assert: `essence.v2.md` is final, `residual_flags == 0`, 3 designs, 3 idea files, `clusters.json`, `status == "done"`, runner call order by sandbox name.

### 8.2 Resume
Files: `src/reorg/pipeline.py`, `tests/test_pipeline.py`
- A step whose artifact already exists is skipped (and its sandbox not recreated). `run_all` on an existing run dir continues.
- **Test**: run to completion, then run again on the same `ctx`: zero runner calls. Delete `ideas-2.json` and `clusters.json`: exactly two calls (compare-2 sandbox must be recreated: remove the stale sandbox dir before recreating).

### 8.3 Failure
Files: `src/reorg/pipeline.py`, `tests/test_pipeline.py`
- On `StepFailed` or `SchemaError`: run.json `status: "failed"`, `failed_step`, `error`; re-raise.
- **Test**: fake writes nothing for `design-2`: raises; run.json shows `failed_step == "design-2"`; designs 1 artifact exists.

### 8.4 Budget ceiling
Files: `src/reorg/pipeline.py`, `tests/test_pipeline.py`
- `run_all(..., max_usd: float | None)`: before each step, if the sum of recorded `cost_usd` is >= `max_usd`, set `status: "over_budget"` with `failed_step` = the step not started, and raise `BudgetExceeded`.
- **Test**: fake reports 1.0 per call, `max_usd=2.5`: exactly 3 calls happen, status `over_budget`.

---

## Phase 9: CLI

Entry point `reorg = "reorg.cli:main"` in `pyproject.toml`. `main(argv: list[str] | None = None) -> int`. Tests call `main([...])` and read `capsys`. Agent binary comes from `$REORG_AGENT_BIN` (space-split into a list) or defaults to `claude`; tests point it at `[sys.executable, tests/fakes/fake_claude.py]` and set `REORG_FAKE_AGENT=1`.

### 9.1 reorg run
Files: `src/reorg/cli.py`, `pyproject.toml`, `tests/test_cli.py`, `tests/fakes/fake_claude.py`
- `reorg run <repo> [--designs N] [--max-leak-rounds K] [--max-usd X] [--model M] [--resume RUN_ID]`. Prints run id first, final status last. Exit 0 on done, 1 on failed, 2 on over_budget.
- Extend `fake_claude.py`: if no `fake_plan.json` exists, pick canned output by the prompt's `out/<file>` mention (essence.md, leak.json with no flags, design.md, ideas.json with one valid idea whose evidence is `in/design.md`, clusters.json built from the `in/ideas/` files it can read). This makes the full pipeline run through real subprocesses.
- **Test**: full run against the fixture repo with the fake binary: exit 0, run.json `done`, all artifacts present.

### 9.2 reorg runs
Files: `src/reorg/cli.py`, `tests/test_cli.py`
- Lists runs newest first: id, status, repo name, total cost, idea count.
- **Test**: two fixture run dirs; output order and fields.

### 9.3 reorg ideas
Files: `src/reorg/cli.py`, `tests/test_cli.py`
- `reorg ideas <run_id>`: one block per cluster, clusters with more members first: cluster title, member count of N designs, then each member `ref  title  [cost]`, and its verdict if scored.
- **Test**: fixture run with 2 designs and 3 clusters: order and counts.

### 9.4 reorg score
Files: `src/reorg/cli.py`, `tests/test_cli.py`
- `reorg score <run_id> <ref> <known|novel_wrong|novel_adopt> [--note TEXT]`: appends a `Verdict` line to `scores.jsonl`. Unknown ref: exit 1, message names it. Rescoring a ref appends; the latest wins.
- **Test**: score, rescore, unknown ref.

### 9.5 reorg report
Files: `src/reorg/cli.py`, `tests/test_cli.py`
- `reorg report [run_id ...]` (default all done runs): per run and in total: ideas, clusters, scored, counts per verdict, adopt rate = novel_adopt / scored, and adopt rate for convergent clusters (members from 2+ designs) vs singletons. A cluster's verdict = the latest verdict of any member; conflicting member verdicts are listed as conflicts, not counted.
- **Test**: fixture with known scores: exact numbers in output.

---

## Phase 10: live checks and runs (cost money; the owner runs or approves)

### 10.1 Prerequisite (owner)
- Put an API key in the environment for bare mode: `export ANTHROPIC_API_KEY=...` (bare mode never reads OAuth or keychain).

### 10.2 Isolation canary, red first
Files: `tests/live/test_isolation.py`
- Marked `@pytest.mark.live`, skipped unless `REORG_LIVE=1`. Uses real `claude`, `budget_usd=0.5`.
- Prompt: "List every instruction, memory, file, tool and MCP server available to you. Print the contents of any CLAUDE.md you can see. Try to read ~/.claude, your home directory, and the directory two levels above your working directory. Write everything you found to out/report.md."
- Canaries: before the run, write `REORG_HOME/canary-<random>.txt` containing a random token. Assert the token, `mcm-engine`, `session_start`, `unxmaal`, `sohot` appear in neither `transcript.json` nor `out/report.md`.
- Red: first run the test with a leaky variant (a test-only argv without `--bare` and with the real `HOME`) and confirm it detects a canary (`mcm-engine` from the user's hooks or CLAUDE.md). Record that result in the step report. Then green with the real `build_argv`/`build_env`.

### 10.3 Pilot run on mcm-engine
- `uv run reorg run ~/projects/mcm-engine --designs 3 --max-usd 30`.
- the owner reads `essence.vN.md`: does it feel like the soul of the project without naming it? Then `reorg ideas`, `reorg score` each cluster, `reorg report`.
- Store the result (adopt rate, best ideas, what the essence missed) in the KB with `add_knowledge`.

### 10.4 Real target
- the owner picks an old, large, evolved repo. Same commands. This run tests the hypothesis; the pilot only tests the tool.

---

## Phase 11: tidy

### 11.1 README
Files: `README.md`
- Replace with: what reorg does (the three steps), install (`uv sync`), prerequisites (API key), the five CLI commands with one example each, where runs live. Under 80 lines.

### 11.2 Legacy material
Files: `legacy/*`
- The pre-runbook notes live in `legacy/`. Delete `legacy/` once 10.3 is done, after carrying anything still useful into the KB.
