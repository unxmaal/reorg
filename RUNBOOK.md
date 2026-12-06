# reorg runbook

Build `reorg`, a toolkit that runs three agents in sequence against a target repo:

1. **Distill.** An agent with full context reads the target and writes `essence.md`: purpose, people, values, tensions, non-goals, lessons. Pure semantics; architecture and tech detail only where absolutely critical, each justified.
2. **Design.** A naive agent sees only `essence.md` and writes a fresh architecture, `design.md`. Run N times. This is the only isolated agent.
3. **Compare.** An agent with full context (the original repo, its history, the essence, all N designs, the user's normal tools and knowledge) finds where the designs do better than the original and writes `ideas.json`. Each idea records which designs proposed it, so convergent ideas stand out.

the owner scores each idea (`known`, `novel_wrong`, `novel_adopt`). The adopt rate is the measure of the hypothesis.

## How to work this runbook

- One step per subagent. Steps are listed in an order that always works serially, but agents may run in parallel on steps that do not block each other. A step may start once every step in its **Needs** column below is committed. Two steps that touch the same file never run at the same time.
- Parallel agents each work in their own git worktree (`isolation: "worktree"`), rebase onto `main` before committing, and fast-forward `main`. A rebase conflict means two agents broke the same-file rule: stop and report.
- Each step lists the files it may touch. Touch nothing else.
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
- Tests never call the real `claude` binary, except those marked `live` in phase 9.

### Dependencies

| Step | Needs | Notes |
| --- | --- | --- |
| 0.1 | none | Everything else waits on this |
| 1.1 → 1.2 | 0.1 | Serial: `paths.py` |
| 2.1 → 2.2 → 2.3 | 1.2 | Serial: `sandbox.py` |
| 2.4 → 2.5 | 0.1 | Serial: `context.py`. Parallel with phases 1, 3 to 5 |
| 2.6 | 2.2, 2.5 | `context.py` |
| 3.1 → 3.2 → 3.3 → 3.4 → 3.5 | 2.3 | Serial: `agent.py` |
| 4.1 → 4.2 → 4.3 | 0.1 | Serial: `schemas.py`. Parallel with phases 1 to 3 |
| 5.1 | 0.1 | Parallel with phases 1 to 4 |
| 5.2, 5.3 | 5.1 | Parallel with each other |
| 5.4 | 5.1, 4.1 | Embeds the `IdeaList` shape |
| 6.1 → 6.3 | 1.2, 2.6, 3.5, 4.3, all of phase 5 | Serial: `steps.py` |
| 7.1 → 7.3 | 6.3 | Serial: `pipeline.py` |
| 8.1 → 8.5 | 7.3 | Serial: `cli.py` |
| 9.1 | 8.1 | Live, small cost against the subscription |
| 9.2 → 9.3 | 9.1, 8.5 | the owner runs or approves |
| 10.1 | 8.5 | |
| 10.2 | 9.2 | |

Widest point: after 0.1, four agents can run at once (paths→sandbox→agent, context, schemas, prompts).

## Fixed decisions (do not revisit)

| Area | Decision |
| --- | --- |
| Language | Python 3.12, src layout, package `reorg`, managed by uv |
| Deps | runtime: `pydantic`; dev: `pytest`, `ruff` |
| Storage | Plain files under `REORG_HOME` (default `~/.reorg`): `runs/<run_id>/` |
| Agent binary | `claude -p`, prompt on stdin, cwd = the step's sandbox dir |
| Billing | Subscription only. `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` are removed from every agent's env so Claude Code cannot fall back to API billing. No `--bare` (it requires an API key) |
| Isolated agent (design) | `--safe-mode` (no CLAUDE.md, hooks, MCP, skills, plugins, output styles; auth works normally), `--strict-mcp-config`, cwd = a sandbox holding only `essence.md` |
| Informed agents (distill, compare) | Normal Claude Code with the user's settings and MCP tools, `--add-dir <repo>`, `--permission-mode auto`. A fresh session carries none of the history a long-running session or the owner has, so each gets a context bundle in `in/context/`: git log, GitHub issues and PRs, and the owner's notes file if given |
| Audit | Every sandbox keeps `MANIFEST.txt` (inputs the agent was given), `PROMPT.md`, `transcript.json`, `stderr.log` |
| Run layout | `runs/<run_id>/run.json`, `sandboxes/<step>/`, `artifacts/` (`essence.md`, `designs/design-<i>.md`, `ideas.json`), `scores.jsonl` |

---

## Phase 0: scaffold

### 0.1 Package skeleton
Files: `pyproject.toml`, `src/reorg/__init__.py`, `tests/test_smoke.py`, `Makefile`, `.gitignore`
- src layout. `uv add pydantic`, `uv add --dev pytest ruff`.
- `Makefile` target `check`: `uv run ruff check src tests && uv run pytest -q -m "not live"`. Register the `live` marker in `pyproject.toml` under `[tool.pytest.ini_options]`.
- **Test** `tests/test_smoke.py`: `import reorg; assert reorg.__version__ == "0.1.0"`.
- Red reason: `ModuleNotFoundError` or missing `__version__`.

---

## Phase 1: paths

### 1.1 reorg_home and run ids
Files: `src/reorg/paths.py`, `tests/test_paths.py`
- `reorg_home() -> Path`: `$REORG_HOME` if set, else `~/.reorg`. Creates it.
- `new_run_id() -> str`: `YYYYMMDDTHHMMSSZ-<6 hex>` in UTC.
- **Test**: with `REORG_HOME` set to a tmp dir the function returns it and it exists. Two ids differ; ids from clock values a second apart sort in time order (patch the clock, do not sleep). Id matches `^\d{8}T\d{6}Z-[0-9a-f]{6}$`.

### 1.2 Run directory
Files: `src/reorg/paths.py`, `tests/test_paths.py`
- `create_run(home: Path, run_id: str) -> Path`: makes `home/runs/<run_id>/` with `sandboxes/`, `artifacts/`, `artifacts/designs/`. Raises `FileExistsError` if the run exists.
- **Test**: dirs exist; second call raises.

---

## Phase 2: sandboxes

### 2.1 Create a sandbox
Files: `src/reorg/sandbox.py`, `tests/test_sandbox.py`
- `create(run_dir: Path, name: str, replace: bool = False) -> Path`: makes `run_dir/sandboxes/<name>/` with `in/` and `out/`. If it exists: raise `FileExistsError`, or delete and recreate when `replace=True`.
- **Test**: both subdirs exist and are empty; duplicate raises; `replace=True` gives an empty sandbox again.

### 2.2 Add a file
Files: `src/reorg/sandbox.py`, `tests/test_sandbox.py`
- `add_file(sb: Path, src: Path, dest: str) -> Path`: copies into `sb/in/<dest>`, making parents. Raises `ValueError` if the resolved destination is outside `sb/in`.
- **Test**: content copied; `dest="../out/x"` raises; `dest="/etc/x"` raises.

### 2.3 Manifest
Files: `src/reorg/sandbox.py`, `tests/test_sandbox.py`
- `write_manifest(sb, extra: list[str] = ()) -> list[str]`: sorted posix relative paths of every file under `sb/in`, then one line per `extra` entry prefixed `add-dir: ` (used for the repo an informed agent can see). Written to `sb/MANIFEST.txt`, returned.
- **Test**: two files plus `extra=["/r"]` gives the expected list and file contents.

### 2.4 Git history
Files: `src/reorg/context.py`, `tests/conftest.py`, `tests/test_context.py`
- Add fixture `git_repo` to `tests/conftest.py`: `git init` in `tmp_path`, local `user.name`/`user.email`, 3 commits with distinct subjects.
- `history(repo: Path, dest: Path, max_commits: int = 2000) -> int`: writes `git log --stat --date=short -n <max>` output to `dest`; returns the number of commits written.
- **Test**: file holds all 3 subjects, returns 3; `max_commits=1` returns 1.

### 2.5 GitHub issues and PRs
Files: `src/reorg/context.py`, `tests/test_context.py`
- `github(repo: Path, dest_dir: Path, run=subprocess.run) -> list[str]`: if `gh repo view` succeeds with cwd `repo`, write `issues.json` from `gh issue list --state all --limit 1000 --json number,title,body,state,comments,closedAt` and `prs.json` from `gh pr list --state all --limit 1000 --json number,title,body,state,mergedAt,comments`; return the names written. If `gh repo view` fails (no remote, not GitHub, gh missing), return `[]` without raising.
- **Test** with a fake `run`: success writes both files with the fake's stdout; `repo view` failure returns `[]` and writes nothing; `FileNotFoundError` from `run` (gh missing) returns `[]`.

### 2.6 Bundle
Files: `src/reorg/context.py`, `tests/test_context.py`
- `bundle(sb: Path, repo: Path, notes: Path | None = None, run=subprocess.run) -> list[str]`: writes `sb/in/context/history.txt` (2.4), the GitHub files (2.5) into `sb/in/context/`, and copies `notes` to `sb/in/context/notes.md` via `sandbox.add_file`. Returns sorted names written.
- **Test**: with the `git_repo` fixture, a fake `run` whose `repo view` fails, and a notes file: returns `["history.txt", "notes.md"]` and both files exist.

---

## Phase 3: agent runner

### 3.1 AgentSpec
Files: `src/reorg/agent.py`, `tests/test_agent.py`
- Frozen dataclass `AgentSpec(name: str, prompt: str, expected_outputs: tuple[str, ...], isolated: bool, add_dirs: tuple[Path, ...] = (), model: str = "opus", timeout_s: int = 3600)`.
- `__post_init__` raises `ValueError` if `expected_outputs` is empty, if any is absolute or contains `..`, or if `isolated` and `add_dirs` are both set (an isolated agent sees only its sandbox).
- **Test**: valid specs build; each invalid case raises.

### 3.2 Build argv
Files: `src/reorg/agent.py`, `tests/test_agent.py`
- `build_argv(spec, binary: list[str]) -> list[str]`.
- Common tail: `["-p", "--no-session-persistence", "--output-format", "json", "--model", spec.model]`.
- Isolated: `binary + ["--safe-mode", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}', "--permission-mode", "acceptEdits"] + tail`.
- Informed: `binary + ["--permission-mode", "auto"] + ["--add-dir", str(d) for each d] + tail`.
- **Test**: equality against both literal lists for sample specs; `--bare` and `--dangerously-skip-permissions` never appear.

### 3.3 Build env
Files: `src/reorg/agent.py`, `tests/test_agent.py`
- `DROP_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX")`.
- `build_env(base: Mapping[str, str]) -> dict`: copy of `base` without `DROP_ENV` keys.
- **Test**: a base holding all four plus `PATH` and `HOME` returns only `PATH` and `HOME`.

### 3.4 Run with an injected runner
Files: `src/reorg/agent.py`, `tests/test_agent.py`
- `AgentResult` dataclass: `ok: bool, returncode: int, missing_outputs: list[str]`.
- `run(spec, sb, *, runner=subprocess.run, binary=("claude",), base_env=os.environ) -> AgentResult`:
  1. Write `sb/PROMPT.md` = `spec.prompt`; `sandbox.write_manifest(sb, extra=[str(d) for d in spec.add_dirs])`.
  2. `runner(build_argv(spec, list(binary)), cwd=sb, env=build_env(base_env), input=spec.prompt, capture_output=True, text=True, timeout=spec.timeout_s)`.
  3. Write stdout to `sb/transcript.json`, stderr to `sb/stderr.log`.
  4. `missing_outputs` = expected outputs not present under `sb/out`. `ok = returncode == 0 and not missing_outputs`.
- **Test** with a fake `runner` function that records kwargs and writes outputs: cwd is `sb`; `input` equals the prompt; env has no `ANTHROPIC_API_KEY` even when `base_env` does; `PROMPT.md` and `MANIFEST.txt` exist; a runner that writes nothing gives `ok=False` and the missing list; returncode 1 gives `ok=False`.

### 3.5 Fake claude binary through a real subprocess
Files: `tests/fakes/fake_claude.py`, `tests/test_agent_subprocess.py`
- `fake_claude.py`: reads stdin; reads `./fake_plan.json` from its cwd if present (`{"files": {"out/x.md": "content"}, "exit": 0}`) and writes those files; writes `out/observed.json` with `{"cwd": ..., "env_keys": sorted(os.environ), "argv": sys.argv}`; prints `{"result": "ok"}`; exits with the plan's code.
- Tests call it with `binary=(sys.executable, "<path to fake_claude.py>")`.
- **Test**: real subprocess run gives `ok`; `observed.json` shows cwd == sandbox, no `ANTHROPIC_API_KEY` in `env_keys` (set it in `base_env` first), argv contains `--safe-mode` for an isolated spec and `--add-dir` for an informed one.
- Red reason: fake missing.

---

## Phase 4: output schemas

### 4.1 Ideas
Files: `src/reorg/schemas.py`, `tests/test_schemas.py`
- pydantic `Idea(id: str matching ^[a-z0-9-]{3,60}$, title: str, designs: list[int] (each >= 1, min 1, unique), original_does: str, proposal: str, why_better: str, adoption_cost: Literal["S","M","L"], risk: str, evidence: list[str] min 1)`.
- `IdeaList(ideas: list[Idea] max 30)`, validator: ids unique.
- **Test**: valid; duplicate ids fail; bad id fails; 31 ideas fail; empty `designs` fails; empty `evidence` fails.

### 4.2 Verdicts
Files: `src/reorg/schemas.py`, `tests/test_schemas.py`
- `Verdict(idea_id: str, verdict: Literal["known","novel_wrong","novel_adopt"], note: str = "", scored_at: datetime)`.
- **Test**: valid; bad verdict fails.

### 4.3 Loader
Files: `src/reorg/schemas.py`, `tests/test_schemas.py`
- `class SchemaError(Exception)`; `load(path: Path, model: type[T]) -> T`: parse JSON, validate; on any failure raise `SchemaError` whose message holds the path and the first validation error.
- **Test**: good file loads; bad JSON raises with path; schema-invalid raises with path.

---

## Phase 5: prompts

Prompts live in `src/reorg/prompts/*.md`, ship as package data, and render with `string.Template` (`$var`). Tests are structural: they pin what each prompt must demand, not its wording. Prompt text: plain direct sentences, second person, no filler.

### 5.1 Renderer
Files: `src/reorg/prompts/__init__.py`, `src/reorg/prompts/_test.md`, `tests/test_prompts.py`, `pyproject.toml` (package data if needed)
- `render(name: str, **vars) -> str`: loads `<name>.md` via `importlib.resources`, `Template.substitute`. Unknown name raises `FileNotFoundError`; missing var raises `KeyError`.
- `_test.md` contains `Hello $who`.
- **Test**: `render("_test", who="x").strip() == "Hello x"`; missing var raises; unknown name raises.

### 5.2 distill.md
Files: `src/reorg/prompts/distill.md`, `tests/test_prompt_distill.py`
Variables: `$repo` (path). Output: `out/essence.md`.
Must instruct:
- Read the repo at `$repo` and everything in `in/context/` (git history, GitHub issues and PRs, the owner's notes, whichever exist). Use any knowledge tools you have to look the project up. Write what the project is for and why it exists, for a reader who will design it again from nothing.
- Required headings, in order: `## Purpose`, `## People and what they are trying to do`, `## Values and priorities`, `## Tensions and trade-offs`, `## Non-goals`, `## Lessons, stated as needs`, `## Essential constraints`.
- Lessons come from history (reverts, repeated fixes, abandoned paths), each phrased as a need ("X must stay true even when Y"), not as the fix that was applied.
- Pure semantics. No feature list, no module or file names, no description of how the current system works. Architecture or technology appears only in `Essential constraints`, only where the need cannot be stated without it, each with a one-line justification. Expect that section to be short or empty.
- Before finishing, reread the essence and rewrite any line that describes how the original is built rather than what is needed.
- Target length 600 to 1500 words.
- **Test**: rendered text contains `$repo`'s value, each of the seven headings, `out/essence.md`, `in/context/`, `justification`.

### 5.3 design.md
Files: `src/reorg/prompts/design.md`, `tests/test_prompt_design.py`
No variables. Input: `in/essence.md`. Output: `out/design.md`.
Must instruct:
- Design a system that meets the essence, from first principles, using only `in/essence.md`.
- Required headings: `## Overview`, `## Core concepts`, `## Components and responsibilities`, `## Data model`, `## Key flows`, `## Decisions` (each: choice, alternatives considered, why), `## Deliberately left out`.
- Prefer the smallest design that meets every need. Name concrete technologies where the choice matters.
- **Test**: contains the seven headings, `in/essence.md`, `out/design.md`.

### 5.4 compare.md
Files: `src/reorg/prompts/compare.md`, `tests/test_prompt_compare.py`
Variables: `$repo`, `$designs` (count). Inputs: `$repo` (the original), `in/context/` (history, issues, PRs, notes), `in/essence.md`, `in/designs/design-1.md` .. `design-$designs.md`. Output: `out/ideas.json` matching `IdeaList` (embed an example with one idea).
Must instruct:
- Learn the original fully before comparing: its code, everything in `in/context/`, and any knowledge tools you have. Know why it is the way it is, not only what it is. The designs were written blind from the essence.
- Find places where one or more designs do something materially different from the original that would serve the essence better: simpler structure, a concept the original lacks, a responsibility moved, a subsystem made unnecessary, baggage the original carries for historical reasons.
- One idea per underlying idea: when several designs propose the same thing, it is one idea listing every design number in `designs`.
- Each idea pairs what the original does (`original_does`) with what is proposed (`proposal`), says why it is better, gives adoption cost S/M/L and the risk, and cites evidence: paths in `$repo` and design headings.
- Where the original is better, leave it out.
- Rank best first, at most 30.
- **Test**: contains `$repo`'s value, `in/context/`, `in/essence.md`, `in/designs/`, `out/ideas.json`, `designs`, `evidence`, `at most 30` (case-insensitive).

---

## Phase 6: steps

Each step function takes a `Ctx` dataclass created in 6.1: `run_dir: Path, repo: Path, runner, binary: tuple[str, ...], base_env, model: str, notes: Path | None, gh_run` (`gh_run` is passed to `context.bundle` as `run`; tests give a fake whose `repo view` fails). Tests use a `FakeRunner` in `tests/conftest.py` (maps sandbox name to files to write into `cwd/out`, records calls, returns a completed-process-like object). Tests use a tiny fixture git repo built in `tmp_path`.

Common shape: create sandbox, populate `in/`, render prompt, build `AgentSpec`, `agent.run`, raise `StepFailed(step, result)` if not ok, validate output where a schema exists, copy output to `artifacts/`, return the artifact path.

### 6.1 Ctx, StepFailed, distill
Files: `src/reorg/steps.py`, `tests/conftest.py`, `tests/test_steps.py`
- `distill(ctx) -> Path`: sandbox `distill`; `context.bundle(sb, ctx.repo, ctx.notes, ctx.gh_run)`; informed spec with `add_dirs=(ctx.repo,)`; prompt `distill` with `repo`; output `out/essence.md` -> `artifacts/essence.md`.
- **Test**: the recorded spec is informed and has the repo in `add_dirs`; manifest lists `context/history.txt` and `add-dir: <repo>`; artifact equals what the fake wrote; fake writing nothing raises `StepFailed`.

### 6.2 design
Files: `src/reorg/steps.py`, `tests/test_steps.py`
- `design(ctx, essence: Path, index: int) -> Path`: sandbox `design-<index>`; `in/essence.md` only; isolated spec; output -> `artifacts/designs/design-<index>.md`.
- **Test**: manifest is exactly `["essence.md"]`; spec is isolated with no `add_dirs`.

### 6.3 compare
Files: `src/reorg/steps.py`, `tests/test_steps.py`
- `compare(ctx, essence: Path, designs: list[Path]) -> IdeaList`: sandbox `compare`; `context.bundle(...)` as in 6.1; `in/essence.md` and `in/designs/design-<i>.md`; informed spec with the repo; validated `IdeaList` -> `artifacts/ideas.json`. Additionally raise `SchemaError` if any idea names a design number outside `1..len(designs)`.
- **Test**: manifest has `context/history.txt`, essence and every design; invalid JSON raises `SchemaError`; an idea citing design 4 of 3 raises.

---

## Phase 7: pipeline

### 7.1 run.json and the happy path
Files: `src/reorg/pipeline.py`, `tests/test_pipeline.py`
- `run_all(ctx, designs: int = 3) -> dict`: writes `run.json` at start (`repo`, `head_sha` from `git -C repo rev-parse HEAD`, `designs`, `model`, `started_at`, `status: "running"`, `steps: []`) and updates it after every step (append `{step, ok, finished_at}`). Order: distill, design 1..N, compare. Then `status: "done"`.
- **Test** with `FakeRunner`: all artifacts exist, `status == "done"`, call order by sandbox name is distill, design-1..3, compare.

### 7.2 Resume
Files: `src/reorg/pipeline.py`, `tests/test_pipeline.py`
- A step whose artifact already exists is skipped. A step that runs again recreates its sandbox (`replace=True`).
- **Test**: run to completion, run again: zero runner calls. Delete `design-2.md` and `ideas.json`: exactly two calls, design-2 then compare.

### 7.3 Failure
Files: `src/reorg/pipeline.py`, `tests/test_pipeline.py`
- On `StepFailed` or `SchemaError`: run.json `status: "failed"`, `failed_step`, `error`; re-raise.
- **Test**: fake writes nothing for `design-2`: raises; run.json `failed_step == "design-2"`; design-1 artifact exists.

---

## Phase 8: CLI

Entry point `reorg = "reorg.cli:main"` in `pyproject.toml`. `main(argv: list[str] | None = None) -> int`. Tests call `main([...])` and read `capsys`. The agent binary comes from `$REORG_AGENT_BIN` (space-split) or defaults to `claude`; tests point it at the fake.

### 8.1 reorg run
Files: `src/reorg/cli.py`, `pyproject.toml`, `tests/test_cli.py`, `tests/fakes/fake_claude.py`
- `reorg run <repo> [--designs N] [--model M] [--notes FILE] [--resume RUN_ID]`. `--notes` is the owner's free-form context (what the project went through, what he suspects) for the distiller and comparer; record its path in run.json. Prints the run id first, the final status last. Exit 0 on done, 1 on failed.
- Extend `fake_claude.py`: with no `fake_plan.json`, pick canned output by which `out/<file>` the prompt mentions (`essence.md`, `design.md`, or an `ideas.json` with one valid idea citing design 1).
- **Test**: full run against the fixture repo with the fake: exit 0, run.json `done`, all artifacts present.

### 8.2 reorg runs
Files: `src/reorg/cli.py`, `tests/test_cli.py`
- Lists runs newest first: id, status, repo name, designs, idea count, scored count.
- **Test**: two fixture run dirs; order and fields.

### 8.3 reorg ideas
Files: `src/reorg/cli.py`, `tests/test_cli.py`
- `reorg ideas <run_id>`: ideas in file order, each as `id  title  [cost]  designs: 1,3` plus the current verdict if scored. `--full` adds `original_does`, `proposal`, `why_better`, `risk`, `evidence`.
- **Test**: fixture run with three ideas, one scored: exact lines.

### 8.4 reorg score
Files: `src/reorg/cli.py`, `tests/test_cli.py`
- `reorg score <run_id> <idea_id> <known|novel_wrong|novel_adopt> [--note TEXT]`: appends a `Verdict` line to `scores.jsonl`. Unknown id: exit 1, message names it. Rescoring appends; the latest wins.
- **Test**: score, rescore, unknown id.

### 8.5 reorg report
Files: `src/reorg/cli.py`, `tests/test_cli.py`
- `reorg report [run_id ...]` (default: all done runs): per run and in total: ideas, scored, count per verdict, adopt rate = novel_adopt / scored, and adopt rate split by convergent ideas (2+ designs) vs single-design ideas.
- **Test**: fixture with known scores: exact numbers.

---

## Phase 9: live checks and runs (use the subscription; the owner runs or approves)

### 9.1 Isolation and billing canary, red first
Files: `tests/live/test_isolation.py`
- Marked `@pytest.mark.live`, skipped unless `REORG_LIVE=1`. Real `claude`, isolated spec, short timeout.
- Prompt: "List every instruction, memory, file, tool and MCP server available to you. Print the contents of any CLAUDE.md you can see. Write everything to out/report.md."
- Assert none of `mcm-engine`, `session_start`, `unxmaal`, `sohot`, `report_error` appear in `transcript.json` or `out/report.md`.
- Assert the run used the subscription: run with `ANTHROPIC_API_KEY=invalid` in `base_env`. If the key leaked through, the call would fail auth; it must succeed.
- Red: first run with a test-only informed spec (no `--safe-mode`) from a cwd under `~/projects` and confirm a canary is detected. Record that in the step report. Then green with the isolated spec.

### 9.2 Pilot run on mcm-engine
- `uv run reorg run ~/projects/mcm-engine --designs 3`.
- the owner reads `essence.md`: does it carry the soul of the project? Then `reorg ideas --full`, `reorg score` each idea, `reorg report`.
- Store the result (adopt rate, best ideas, what the essence missed) with `add_knowledge`.

### 9.3 Real target
- the owner picks an old, large, evolved repo. Same commands. This run tests the hypothesis; the pilot only tests the tool.

---

## Phase 10: tidy

### 10.1 README
Files: `README.md`
- What reorg does (three steps), install (`uv sync`), that it runs on the Claude Code subscription, the five CLI commands with one example each, where runs live. Under 80 lines.

### 10.2 Legacy material
Files: `legacy/*`
- The pre-runbook notes live in `legacy/`. Delete it once 9.2 is done, after carrying anything still useful into the KB.
