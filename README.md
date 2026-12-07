# reorg

A project that lives long enough ends up shaped by its history. Features get added where there was room for them. Rewrites stop halfway. Workarounds for old problems outlive the problems. Each change made sense on the day it was made, and together they leave a structure nobody would draw from scratch. The people closest to the project are the least able to see this, because they remember why every piece is there.

reorg asks what your project would look like if someone built it today, knowing what it is for and nothing about how it got that way.

It reads your repository, its history and its issues, and writes down the project's purpose: who it serves, what they need, what the project values, what it refuses to do, and what it learned the hard way. Fresh agents then design the project again from that description alone. A final agent who knows your project in full compares their architectures with yours and gives you a verdict: rebuild, migrate in stages, or keep the shape you have.

## Why use it

Architecture reviews are expensive and rare, and the reviewer usually starts by reading the code, which pulls them toward the shape that is already there. reorg's designers never see your code. They can't inherit its assumptions, so when they reach a different structure, the difference shows you where your project is shaped by its past rather than by its purpose.

Several designers work independently. When two or three of them arrive at the same structure on their own, take that seriously. When they disagree, the description of your project was probably vague at that point, which is also useful to know.

The comparison is grounded. The comparer has read your code, your commit history and your issue tracker, and it checks every design against the lessons your project paid for. A redesign that would repeat a mistake you already fixed loses the argument.

You get a short report in plain language: the shape of your project today, the shape each designer chose instead, the verdict, and the structural changes ranked from biggest to smallest. Small defects are left out on purpose; your tests and reviewers already find those.

It costs little to try. A run on a project with 37,000 files and over a thousand issues took about 25 minutes, on a Claude Code subscription.

The description of purpose that reorg writes along the way is useful on its own. It is the document a new contributor needs and almost no project has.

## What you need

- [Claude Code](https://claude.com/claude-code), logged in with a subscription. reorg removes any API key from the agents' environment, so a run can't bill an API account by accident.
- [uv](https://docs.astral.sh/uv/) and git.
- Optional: the [GitHub CLI](https://cli.github.com/), logged in. With it, the agents also read your project's issues and pull requests, which is where most of a project's reasoning lives.

## Install

```
git clone https://github.com/unxmaal/reorg
cd reorg
uv sync
```

## Use

Point it at a local checkout:

```
uv run reorg run ~/code/yourproject
```

It prints a run id, works through its steps, and ends by printing the report.

Tell it what you know. Anything that lives only in your head, such as what the project went through, what you suspect is wrong, or what you have already ruled out, goes in a notes file:

```
uv run reorg run ~/code/yourproject --notes notes.md
```

More designers give a stronger signal when they agree, at the cost of a longer run:

```
uv run reorg run ~/code/yourproject --designs 5
```

If a run stops partway, resume it. Finished steps are skipped:

```
uv run reorg run ~/code/yourproject --resume 20261206T235054Z-e057d2
```

Look at past runs:

```
uv run reorg runs                  # every run, newest first
uv run reorg summary <run_id>      # the report again
uv run reorg ideas <run_id> --full # each idea with its evidence
uv run reorg report <run_id>       # writes a markdown page of the ideas
```

Runs are kept in `~/.reorg/runs/<run_id>/` (set `REORG_HOME` to move them). Each holds the description of purpose (`essence.md`), every design, the comparison (`ideas.json`) and the report (`summary.md`), along with what each agent was given and what it said.

## What it touches

reorg reads your repository and never writes to it. The agents that describe and compare your project run as ordinary Claude Code sessions with your settings and tools, with read access to the checkout. The designers see only the description of purpose. Nothing is posted anywhere. If you want the ideas filed as issues, ask your own agent to do it after you have read them.

## How it works

Four steps, each a separate Claude Code session in its own working directory:

1. Distill: read the repository, its history and its issues, and write the project's purpose with no implementation detail.
2. Design, several times: from the purpose alone, weigh at least two overall shapes and design one.
3. Compare: with full knowledge of the original, compare its architecture with each design's and decide rebuild, migrate or keep.
4. Summarize: turn the comparison into the report.

[RUNBOOK.md](RUNBOOK.md) is the plan the toolkit was built from, step by step.

## Status

Early. reorg has been run on one large project so far, and its prompts are still being tuned toward architectural findings and away from local fixes.
