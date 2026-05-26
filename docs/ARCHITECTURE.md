# Architecture

## Principles

1. **Framework ≠ data.** This repo (`mymanager/`) ships only code, schemas, prompts, and templates. Your project list, goals, and status log live in a separate private repo (`mymanager-data/`). The boundary is enforced by `.gitignore` and by separate `git init`s.
2. **Curated, not auto-discovered.** Projects are added explicitly. `scan-projects` only *suggests*; the user confirms each one.
3. **Re-plan on every check-in.** `/status` writes a log entry *and* invokes the `replan` skill in the same turn — that's the canonical re-evaluation hook.
4. **Three scheduling tiers, one job each.** Anthropic Routines for off-laptop cloud cron, desktop scheduled tasks for local-fs walks, slash commands for interactive use.
5. **Subagent memory is the long-term narrative.** Data files are state; the planner subagent's memory is the AI's understanding of *why* the state looks like it does.

## Components

### `skills/` — slash-command-invokable units

Each skill is a markdown file with YAML front matter (`name`, `description`, `allowed-tools`) followed by instructions Claude Code follows when the skill is invoked.

| Skill | Purpose | Reads | Writes |
|---|---|---|---|
| `add-project` | Interactive registration of a new project | user input | `projects.yaml` |
| `scan-projects` | Suggest candidates from a filesystem path | filesystem (`ls`, `git`) | proposes only; user confirms via `add-project` |
| `status-update` | Capture a status report → invoke `replan` | user input, current state | `status-log/YYYY-MM-DD-NNN.md` |
| `replan` | Re-evaluate milestones + next action for a project | `projects.yaml`, `goals/`, `milestones/`, latest status | updates `milestones/` and `projects.yaml.next_action` |
| `weekly-brief` | Generate a markdown summary of the last 7 days | `status-log/`, KPI deltas | `presentations/YYYY-WW.md` |
| `build-dashboard` | Render the static HTML dashboard | `projects.yaml`, `snapshots/`, `goals/` | `mymanager-data/dashboard.html` |

### `subagents/mymanager-planner/` — long-running manager persona

System prompt that frames the agent as a persistent PM: not a yes-man, surfaces tradeoffs, doesn't let the user wave away off-track KPIs. Has its own `memory/` directory that survives across Claude Code sessions.

### `commands/` — thin slash-command wrappers

Each command is a markdown file with `description`, `argument-hint`, `allowed-tools`. The command body is one or two lines invoking the corresponding skill via the Skill tool. Kept dumb on purpose — argument parsing only.

### `routines/daily-check.json` — Anthropic-cloud cron

Runs on Anthropic infrastructure. Clones `mymanager-data` via the user's git remote, reads `projects.yaml`, fetches GitHub & Linear signal via MCP, writes a snapshot, opens a PR back to `mymanager-data`. The user reviews PRs — agent commits aren't auto-merged. Minimum interval 1 hour; we use daily.

### Desktop scheduled task — local-fs walker

Runs on the user's laptop daily at 8am local. Walks each project's `path`, runs `git log --since="24 hours ago"`, updates the snapshot, rebuilds `dashboard.html`. Necessary because Routines run in the cloud and can't see local files.

### `dashboard-template/` — static HTML

Single Tailwind page, three panels:
- **Needs attention** — overdue check-ins, off-track KPIs, no-recent-activity projects
- **Active projects** — last commit, next action, current milestone
- **Goals** — progress bars (`current/target`)

Rendered by `build-dashboard` skill; lives at `mymanager-data/dashboard.html`. Open via `open` (macOS).

### `schema/` — YAML schemas

`project.schema.yaml` and `goal.schema.yaml` define the shape of the data files. Not enforced at runtime (v1) — used as documentation and by skills to know what fields to read/write.

## Data flow on a `/status` call

```
user types:
  /status my-app "Shipped the v2 redesign; demo Friday"
       │
       ▼
commands/status.md           ── invokes ──▶ skills/status-update/SKILL.md
                                              │
                                              ├─ writes <data>/status-log/YYYY-MM-DD-NNN.md
                                              │
                                              └─ invokes ──▶ skills/replan/SKILL.md
                                                              │
                                                              ├─ reads projects.yaml, goals/, milestones/
                                                              ├─ updates milestones/my-app.yaml
                                                              ├─ updates projects.yaml.next_action
                                                              └─ writes a one-paragraph rationale to log
```

## Data flow on the daily Routine

```
1. Anthropic cron fires daily-check routine
2. routine clones mymanager-data via user's git remote
3. routine reads projects.yaml
4. for each project:
     - MCP github: list open PRs/issues
     - MCP linear: list issues with project label (if linked)
     - check goals: any overdue? off-track?
5. write mymanager-data/snapshots/2026-05-25.json
6. for each off-track item, append a nudge to status-log/
7. git push branch + open PR (user reviews and merges)
```

## Where the lines are drawn

- **Framework** (this repo) decides *how* projects are tracked, *which* skills exist, *what* the schema looks like.
- **Data** (`mymanager-data/`) is *which* projects you track, *what* goals you set, *how* you've been progressing.
- **Memory** (planner subagent) is the *story* — the AI's running understanding of you and your work.

Mixing these makes forking impossible. Keeping them separate makes the framework trivially shareable.
