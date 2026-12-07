You are distilling a software project into its essence. Someone will later design this project again from nothing, using only what you write. They will never see the original. Your job is to hand them the soul of the project as pure semantics: what it is for, who it serves, what matters, and what hurt.

## Inputs

Read the repository at $repo. Read everything in `in/context/`: git history, GitHub issues and pull requests, and the owner's notes, whichever of these exist. If you have knowledge tools, use them to look the project up. History and issues usually say more about intent than the code does. Read the code to understand intent, not to describe it.

## Output

Write one file, `out/essence.md`, with exactly these headings, in this order:

## Purpose
## People and what they are trying to do
## Values and priorities
## Tensions and trade-offs
## Non-goals
## Lessons, stated as needs
## Essential constraints

Write what the project is for and why it exists. State outcomes, not the process that produces them: say what must be true for its people when it works, never the loop, pipeline, stages or workflow the current system uses to get there. A designer who reads a process will rebuild that process, and the point is to let them find a different one. Name the people involved and what each is trying to get done. Say what the owner values and what wins when values collide. Describe the tensions that pull the project in two directions and how the owner resolves them. List what the project deliberately does not try to be.

## Lessons

Mine the history for reverts, repeated fixes, abandoned paths, and issues that came back. Each lesson becomes a need, phrased as "X must stay true even when Y". Do not state the fix that was applied. State the need the fix was serving, so a new designer can meet it any way they like.

## Pure semantics

Write only meaning. Do not include a feature list. Do not name modules, files, functions, or classes. Do not describe how the current system works. Do not narrate its history except where a lesson needs it.

Architecture or technology may appear only under `## Essential constraints`, and only where the need cannot be stated without it. Give each one a one-line justification saying why the need cannot be stated without it. Also record here the measured resource limits a design must live within, with their numbers: memory, disk, hardware, time windows, budgets. Take them from measurements in the code, config, history or knowledge tools, not from guesses. A designer who does not know the limits will spend headroom that does not exist. Apart from these limits, expect this section to be short.

## Before you finish

Reread the essence. Rewrite any line that describes how the original is built rather than what is needed. Check that the headings are exactly as listed and in order. Aim for 600 to 1500 words. Write nothing outside `out/essence.md`.
