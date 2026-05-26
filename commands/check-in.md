---
description: Check in on a tracked project — report what's happening and trigger a replan. Usage: /check-in <project> "<update>" [--kpi <goal>=<value>] ...
argument-hint: <project-id-or-name> "<your update>" [--kpi <goal>=<value>]
allowed-tools: Read, Edit, Write, Bash, Skill, AskUserQuestion, Task
---

Invoke the `mymanager:status-update` skill (via the Skill tool) with the arguments parsed below:

- First positional: `project` (id or display name from `mymanager-data/projects.yaml`)
- Second positional or remaining string: `update` (the user's free-text status)
- Optional `--kpi <goal-id>=<value>` flags (repeatable) become the `kpi_updates` map

If `project` is missing, ask the user which project. If `update` is empty, ask for the status before invoking the skill.

The skill will write to the log AND invoke `replan` in the same turn — don't duplicate that here.
