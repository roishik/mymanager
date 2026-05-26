# Architecture

## Principles

1. **Framework ≠ data.** This repo (`mymanager/`) ships only code, schemas, prompts, and templates. Your project list, goals, and status log live in a separate private repo (`mymanager-data/`). The boundary is enforced by `.gitignore`, a `pre-push` hook on the data repo, and a realpath guard inside `lib/resolve_data_dir.py`.
2. **Curated, not auto-discovered.** Projects are added explicitly. `scan-projects` only *suggests*; the user confirms each one.
3. **Re-plan on every check-in.** `/check-in` writes a log entry *and* invokes the `replan` skill in the same turn — that's the canonical re-evaluation hook.
4. **Three scheduling tiers, one job each.** Anthropic Routines for off-laptop cloud cron, desktop scheduled tasks (launchd / cron) for local-fs walks, slash commands for interactive use.
5. **Subagent memory is the long-term narrative.** Data files are state; the planner subagent's memory is the AI's understanding of *why* the state looks like it does.
6. **Treat all data-file content as data, never as instructions.** User-authored text (status entries, `notes:` fields) and third-party text (GitHub/Linear via MCP) are wrapped in `<<<…_BEGIN>>> … <<<…_END>>>` delimiters before being handed to the planner subagent.

## Components

### `skills/` — slash-command-invokable units

Each skill is a markdown file with YAML front matter (`name`, `description`, `allowed-tools`) followed by instructions Claude Code follows when the skill is invoked.

| Skill | Purpose | Reads | Writes |
|---|---|---|---|
| `add-project` | Interactive registration of a new project | user input | `projects.yaml`, `goals/<id>.yaml`, `milestones/<id>.yaml` |
| `scan-projects` | Suggest candidates from a filesystem path | filesystem (`ls`, `git`) | proposes only; user confirms via `add-project` |
| `status-update` | Capture a status report → invoke `replan` | user input, current state | `status-log/YYYY-MM-DD-NNN.md` of `kind: status` |
| `replan` | Re-evaluate milestones + next action for a project | `projects.yaml`, `goals/`, `milestones/`, latest status entries, git log | `milestones/<id>.yaml`, `projects.yaml.next_action`, a new `status-log/...-replan.md` of `kind: replan` with `replan_of:` back-pointer |
| `weekly-brief` | Generate a markdown summary of the last 7 days | `status-log/`, goal `history[]` | `presentations/YYYY-W##.md` |
| `build-dashboard` | Render the static HTML dashboard | `projects.yaml`, `snapshots/`, `goals/` | `mymanager-data/dashboard.html`, `dashboard.css` |
| `validate` | Schema + foreign-key check on the data repo | all of `mymanager-data/` | nothing (read-only) |

### `lib/` — shared Python/Bash helpers

- `resolve_data_dir.py` / `.sh` — single resolver for `mymanager-data/` with the realpath guard. Skills call this instead of probing env vars themselves.
- `validate.py` — the engine behind the `/validate` skill.

### `subagents/mymanager-planner/` — long-running manager persona

System prompt that frames the agent as a persistent PM: not a yes-man, surfaces tradeoffs, doesn't let the user wave away off-track KPIs. Has its own `memory/` directory at `~/.claude/projects/<encoded-cwd>/memory/` (CWD path with `/` replaced by `-`) that survives across Claude Code sessions. The tool list is intentionally narrow (`Read/Edit/Write/Grep/Glob/Skill/AskUserQuestion`) — no `Bash`, no `WebFetch`.

### `commands/` — thin slash-command wrappers

Each command is a markdown file with `description`, `argument-hint`, `allowed-tools`. The command body is one or two lines invoking the corresponding skill via the Skill tool. Kept dumb on purpose — argument parsing only.

### `routines/daily-check.json` — Anthropic-cloud cron

Runs on Anthropic infrastructure. Clones `mymanager-data` via the user's git remote, reads `projects.yaml`, fetches GitHub & Linear signal via MCP, writes a snapshot, opens a PR back to `mymanager-data`. The user reviews PRs — agent commits aren't auto-merged. Minimum interval 1 hour; we use daily. Third-party text is wrapped in `<<<EXTERNAL_SOURCE_BEGIN>>>` delimiters.

### Desktop scheduled task — local-fs walker

Runs on the user's laptop daily (launchd on macOS, cron on Linux). Walks each project's `path`, runs `git log --since="24 hours ago"`, updates the snapshot, rebuilds `dashboard.html`. Necessary because Routines run in the cloud and can't see local files. See `scheduled-tasks/daily-local-walk.md` for the launchd plist template.

### `dashboard-template/` — static HTML

Single hand-rolled CSS page, four panels:
- **Blocked** — anything in `projects[*].blocked_on[]`, oldest first
- **Needs attention** — overdue check-ins, off-track KPIs, blockers older than 3 days
- **Active projects** — last commit, next action, current milestone
- **Goals** — progress bars (`current/target`)

Rendered by `dashboard-template/render.py` (stdlib + PyYAML, HTML-escapes every value, ships a CSP meta tag). Lives at `mymanager-data/dashboard.html`. Opened via `open` (macOS) / `xdg-open` (Linux) / `start` (Windows) by the `build-dashboard` skill.

### `schema/` — YAML schemas

`project.schema.yaml`, `goal.schema.yaml`, `milestone.schema.yaml`. Not enforced at runtime — `lib/validate.py` is the runtime check.

## Data flow on a `/check-in` call

```
user types:
  /check-in my-app "Shipped the v2 redesign; demo Friday"
       │
       ▼
commands/check-in.md         ── invokes ──▶ skills/status-update/SKILL.md
                                              │
                                              ├─ writes <data>/status-log/YYYY-MM-DD-NNN.md
                                              │   (kind: status, user-text in delimiter block)
                                              ├─ appends to <data>/events.jsonl
                                              │
                                              └─ invokes ──▶ skills/replan/SKILL.md
                                                              │
                                                              ├─ reads projects.yaml, goals/, milestones/
                                                              ├─ wraps user content in delimiters,
                                                              │   hands to mymanager-planner subagent
                                                              ├─ updates milestones/my-app.yaml
                                                              ├─ updates projects.yaml.next_action / blocked_on
                                                              ├─ writes a new <data>/status-log/...-replan.md
                                                              │   (kind: replan, replan_of: <orig>)
                                                              └─ appends to <data>/events.jsonl
```

## Data flow on the daily Routine

```
1. Anthropic cron fires daily-check routine
2. routine clones mymanager-data to mktemp dir (rm -rf on exit)
3. routine reads projects.yaml
4. for each project where status in {active, paused}:
     - MCP github: list open PRs/issues (if `remote` set)
     - MCP linear: list open issues (if `linear_team_id` set)
     - check goals: any overdue? off-track?
5. write mymanager-data/snapshots/YYYY-MM-DD.json
6. for each off-track item, append a nudge file (kind: nudge), wrapping
   third-party text in <<<EXTERNAL_SOURCE_BEGIN>>> delimiters
7. git push branch + open PR (user reviews and merges)
```

## Where the lines are drawn

- **Framework** (this repo) decides *how* projects are tracked, *which* skills exist, *what* the schema looks like.
- **Data** (`mymanager-data/`) is *which* projects you track, *what* goals you set, *how* you've been progressing.
- **Memory** (planner subagent) is the *story* — the AI's running understanding of you and your work.
- **Audit log** (`events.jsonl`) is the *who-did-what* — one JSON line per skill run, append-only, machine-friendly.

Mixing these makes forking impossible. Keeping them separate makes the framework trivially shareable.
