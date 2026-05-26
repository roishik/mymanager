---
entry: 000
date: 2026-05-25
author: MyManager framework example
type: decision
title: Example design-log entry for forkers
---

# How to use the design log (example)

The `.design-log/` directory in your fork is **gitignored by default**. Use it to keep a chronological record of every prompt you give the manager and every decision you make about your projects. Future you (and the manager itself) read this log to understand *why* the current state of your `mymanager-data/` looks the way it does.

## When to add an entry

- **Every kickoff prompt** you give the manager about scope, goals, or strategy
- **Every architectural or workflow decision** ("I want the manager to nudge me daily about Project X but only weekly about Project Y")
- **Every replan** that changes a project's milestones or goals materially
- **Retrospectives** ("This milestone took 3x longer than estimated — here's why")

## How to add an entry

1. Copy `TEMPLATE.md` to `.design-log/NNN-short-slug.md` where `NNN` is the next zero-padded number.
2. Fill in front matter.
3. Reference earlier entries in `references:` so a reader can walk the decision chain.

## Why bother

The manager's job is to re-evaluate every time you check in. Without a written rationale for *why* the current goals exist, every re-evaluation re-litigates settled decisions. The log is the cache.

## What goes in the log vs. data repo vs. memory

| Where | What |
|---|---|
| `.design-log/` (private, gitignored) | Prose: prompts, decisions, rationale, retros. Read by humans. |
| `mymanager-data/projects.yaml`, `goals/`, `milestones/` | Structured state. Read by skills + routines. |
| Planner subagent `memory/` | Long-running narrative the AI keeps for itself across sessions. |

The three are redundant on purpose. The data repo is your machine state; the memory is the AI's understanding; the log is your reasoning. When they diverge, the log is the source of truth.
