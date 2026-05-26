---
description: Interactively add a new project to MyManager. Asks for name, path, remote, and at least one goal.
argument-hint: [project-name] [path]
allowed-tools: Read, Edit, Write, Bash, AskUserQuestion, Skill
---

Invoke the `mymanager:add-project` skill, passing through any positional arguments as defaults for `name` and `path`. The skill handles the rest interactively.
