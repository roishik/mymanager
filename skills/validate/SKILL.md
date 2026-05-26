---
name: validate
description: Validate the mymanager-data/ repo against the framework schemas. Reports orphaned refs, missing files, duplicate ids, and field-shape violations. Read-only.
allowed-tools: Bash, Read
---

# validate

Quick integrity check on the data repo. Run it before/after any write skill, or just on demand:

```
/validate
```

## What it does

Invokes `lib/validate.py`. The script walks `mymanager-data/`:

- Every project in `projects.yaml` has the required fields, a kebab-case `id`, a valid `status` enum value, and no deprecated fields (`is_active`, `kpis`).
- Every `goals/<id>.yaml` has a matching id (filename ↔ `id:` field), valid `cadence`, and points at a real project.
- Every `milestones/<project-id>.yaml` exists per project, has a matching `project:` field, every milestone has required fields, valid `status` and `size_label` enums, and `blocks_goal` references a real goal.
- Foreign keys cross-validate in both directions: `project.goals[]` ↔ `goals/*.yaml`, `project.milestones[]` ↔ entries in the milestone file, `goal.project` ↔ projects.

## Steps

```bash
python3 "$CLAUDE_PLUGIN_ROOT/lib/validate.py"
```

The script exits non-zero if anything is wrong; relay the stderr verbatim to the user. If it exits 0, just print `OK — data repo is consistent`.

## When to invoke

- Before `replan` writes (defensive — fail fast on a corrupt repo).
- After `add-project` writes (sanity check that the new entries are well-formed).
- On `/validate` from the user.

## What it does NOT do

- Doesn't fix anything. Read-only.
- Doesn't validate `status-log/*.md` markdown or `snapshots/*.json` — those are append-only and shouldn't break replan/dashboard.
- Doesn't call out style issues (trailing whitespace, comment phrasing). Only structural problems.
