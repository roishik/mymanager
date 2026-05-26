---
description: Re-evaluate milestones and next action for a project (or all active projects if none specified).
argument-hint: [project-id]
allowed-tools: Read, Edit, Write, Bash, Skill, Task
---

Invoke the `mymanager:replan` skill via the Skill tool.

- If an argument is provided, pass it as `project`.
- If no argument, ask the user whether to replan all active projects (loop through `projects.yaml` projects with `is_active: true`) or pick one.

The replan skill delegates to the `mymanager-planner` subagent and writes the planner's structured output back to the data repo.
