---
name: add-project
description: Register a new project with MyManager. Asks the user for project metadata (name, path, remote, goals) and writes a valid entry to mymanager-data/projects.yaml.
allowed-tools: Read, Edit, Write, Bash, AskUserQuestion, Skill
---

# add-project

Interactive registration of a project. **Curated, not auto-scanned** — only proceed when the user explicitly asks to add a project, either by `/add-project` or by confirming a `scan-projects` suggestion.

## Inputs

If the invocation already provides any of {name, path, remote, language, goal description}, skip the corresponding question. Otherwise:

1. **Project name** (display name; ask if not provided).
2. **id** — derive a kebab-case slug from name, propose it, let user override. Must match `^[a-z0-9][a-z0-9-]*$`.
3. **Local path** — absolute path. **Validate it exists.** If not, ask user to fix or skip.
4. **Git remote** — run `git -C <path> remote get-url origin 2>/dev/null` and use that as the default. Allow user override or `null` (if no remote yet).
5. **Language / framework** — quick free-text. Use `Read` on a few files in the project to suggest a default (e.g. presence of `package.json`, `pyproject.toml`, `*.swift`).
6. **At least one goal** — use AskUserQuestion to capture: description, target, current (default 0), unit, cadence (`daily | weekly | biweekly | monthly`), optional `target_date`.
7. **Optional**: a Linear team id, if the project's issues live in Linear (so the cloud Routine can pull them).

## Steps

1. Resolve the data dir:
   ```bash
   data_dir="$(python3 "$CLAUDE_PLUGIN_ROOT/lib/resolve_data_dir.py")"
   ```
   The helper errors out (with a pointer to `docs/PRIVACY.md`) if no data dir exists or if the resolved dir lives inside the framework checkout.

2. Read `<data_dir>/projects.yaml`. Check whether `id` already exists; if so, ask user whether to update the existing entry or pick a new id.

3. Build the new project entry per `mymanager/schema/project.schema.yaml`. Required fields: `id`, `name`, `path`, `status: active`. Set:
   - `last_user_checkin: <now ISO 8601 UTC>`
   - `next_action: null` (replan will set it)
   - `goals: [<goal-id>]` where `<goal-id>` is the kebab-case slug of the goal description
   - `milestones: []`
   - `blocked_on: []`
   - `linear_team_id: <value or null>`
   - **Do NOT set `is_active`** — that field was removed from the schema. Compute it from `status` wherever needed.
   - **Do NOT set `kpis`** — KPI numbers live in the goal file, not on the project entry.

4. Append entry to `projects.yaml` under the `projects:` array, preserving YAML formatting and existing comments.

5. Write `<data_dir>/goals/<goal-id>.yaml` per `goal.schema.yaml`. **Set every required field**: `id`, `project`, `description`, `target`, `current` (default 0), `unit`, `cadence`. Plus: `last_check_in_at: <now>`, `target_date: <optional>`, and a first `history: [{at: <now>, value: <current>, source: user}]`.

6. Write `<data_dir>/milestones/<project-id>.yaml` per `mymanager/schema/milestone.schema.yaml`:
   ```yaml
   project: <id>
   generated_at: <now ISO 8601 UTC>
   source: add-project
   milestones: []
   ```
   Replan will populate the array on the next step.

7. Append a status-log entry `<data_dir>/status-log/YYYY-MM-DD-NNN.md` (next NNN for today, UTC date) of `kind: status`, documenting: project added, initial goal, target. Use the standard `<<<USER_REPORT_BEGIN>>> … <<<USER_REPORT_END>>>` delimiter pair around any user-typed description.

8. Append an `events.jsonl` line:
   ```json
   {"ts": "<now>", "skill": "add-project", "project": "<id>", "goals_created": 1, "milestones_created": 0}
   ```

9. Invoke the `replan` skill with the new project id so it seeds initial milestones + next action.

## Output to user

A one-paragraph confirmation:
- `Added **<name>** (\`<id>\`) to MyManager. First goal: <description> — target <target> <unit>, cadence <cadence>.`
- `Initial milestones queued. Run \`/dashboard\` to see it in the panel.`

## Error handling

- If the resolver errors, surface the message verbatim (it already points the user at `docs/PRIVACY.md`).
- If path doesn't exist or isn't a directory, ask before adding (some users may add a project that doesn't have local files yet).
- If `git remote get-url` fails, default to `null` rather than erroring.
- If the user-typed goal description has no clean kebab-case slug, ask them to provide one rather than picking a weird default.
