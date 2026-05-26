---
name: scan-projects
description: Walk a filesystem path (or list of paths), surface candidate projects with last-modified dates, and ask the user to confirm each one. Does NOT auto-add — only suggests.
allowed-tools: Read, Bash, AskUserQuestion, Skill
---

# scan-projects

Suggest candidate projects from a filesystem path. The user reviews each candidate and confirms whether to add it. Never auto-adds.

## Inputs

- One or more filesystem paths to scan. If none given, ask the user. Common parent directories: `~/code/`, `~/projects/`, `~/Documents/`, `~/Developer/` — but never assume; always ask if the user hasn't specified.

## Steps

1. For each scan path, list immediate subdirectories with `ls -lt` (sorted by mtime, newest first).
2. For each subdir:
   - Is it a git repo? (`test -d <dir>/.git`)
   - When was the last commit? (`git -C <dir> log -1 --format=%ai 2>/dev/null`)
   - Last file modification? (portable: `stat -c %Y <dir> 2>/dev/null || stat -f %m <dir>` — handles Linux + macOS; convert to ISO)
   - Does a README exist? Capture first heading if so.
   - Detect language: package.json → JS/TS; pyproject.toml or requirements.txt → Python; Cargo.toml → Rust; *.swift → Swift; *.go → Go; etc.
3. Filter out:
   - Subdirs already present in `mymanager-data/projects.yaml` (skip — already added)
   - Dotfile directories (`.something`)
   - Obvious non-projects: `node_modules`, `__pycache__`, `.git`
4. Rank candidates by recency (newest commit / file activity first).
5. Present candidates in batches of 5 to the user using AskUserQuestion. For each batch, options per candidate:
   - **Add to MyManager** — proceeds to invoke the `add-project` skill with the prefilled metadata
   - **Skip for now** — moves on, doesn't add
   - **Never suggest again** — appends the path to `mymanager-data/.scan-blocklist` so we don't keep re-suggesting

## What you do NOT do

- **Never** write to `projects.yaml` directly. All adds go through `add-project`.
- **Never** add silently. Each candidate requires explicit user confirmation.
- **Never** modify the project's own files (e.g. don't add a `.mymanager` file inside the project dir).

## Output to user

Before showing candidates: "Found **N** candidates under `<path>`, **M** already tracked." Then the AskUserQuestion batches.

After: A summary of what was added vs skipped, with their ids.

## Optional: scan blocklist

`mymanager-data/.scan-blocklist` is a newline-separated list of absolute paths to skip on future scans. Check it before presenting candidates.
