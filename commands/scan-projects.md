---
description: Suggest candidate projects from a filesystem path. You confirm each one before it's added. Usage: /scan-projects <path> [<path2> ...]
argument-hint: <path> [<path2> ...]
allowed-tools: Read, Bash, AskUserQuestion, Skill
---

Invoke the `mymanager:scan-projects` skill with each positional argument as a scan path. If no path is given, ask the user which path to scan.

This command **never** auto-adds projects — every candidate is reviewed and confirmed by the user one at a time.
