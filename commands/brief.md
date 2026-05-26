---
description: Generate a markdown brief of recent activity across active projects. Usage: /brief [weekly|today|monthly|YYYY-MM-DD..YYYY-MM-DD]
argument-hint: [weekly|today|monthly|<range>]
allowed-tools: Read, Write, Bash, Skill, Task
---

Invoke the `mymanager:weekly-brief` skill with `range` from the first positional argument, defaulting to `weekly` (last 7 days).

The skill writes a markdown file to `mymanager-data/presentations/` and returns the path. To share a brief as a web page, the user can pipe it through `/publish-to-mdpage <path>`.
