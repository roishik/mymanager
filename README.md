# MyManager

An AI project manager that lives inside Claude Code. You hand it a curated set of your projects; it tracks goals + KPIs + milestones, re-plans on every status update, and surfaces what to work on next via a static HTML dashboard and a handful of slash commands.

**Status:** v0.1 — framework scaffolding. See [`docs/design-log/`](docs/design-log/) for the design provenance.

---

## TL;DR

```bash
# 1. Get the framework + your private data repo side-by-side
git clone https://github.com/roishik/mymanager.git   ~/code/mymanager
mkdir                                                ~/code/mymanager-data
cd ~/code/mymanager-data && git init
# (later: add a PRIVATE remote — see docs/PRIVACY.md)

# 2. Install the plugin in Claude Code
/plugin install ~/code/mymanager

# 3. Add your first project
/add-project

# 4. Check in any time you ship something
/check-in <project> "what you did"

# 5. See where you stand
/dashboard
```

That's it. Sections below: the longer story, the daily/weekly cheat sheet, and what's intentionally not here in v1.

> Paths above (`~/code/...`) are illustrative — pick any parent directory. The framework finds the data repo by checking `$MYMANAGER_DATA`, then a sibling `../mymanager-data/` next to itself, then `~/mymanager-data/`.

---

## What it does (and doesn't)

| Does | Doesn't (v1) |
|---|---|
| Tracks a **curated** list of projects you explicitly add | Auto-discover every folder you own |
| Re-evaluates milestones on every `/check-in` you give | Push-nag you on Slack/Telegram |
| Surfaces overdue check-ins on a static HTML dashboard | Schedule your calendar |
| Generates weekly briefs (markdown / mdpage / PPTX) | Auto-pull revenue from Stripe |
| Runs a daily cloud Routine for off-hours updates | Replace Linear/Jira for team workflows |
| Survives across Claude Code sessions via subagent memory | Lock you in (skills are portable to Hermes Agent) |

---

## Architecture, one diagram

```
<your-code-dir>/                                ┌──────────────────────────────────┐
├── mymanager/        ◄── this repo (MIT) ──►   │  Claude Code (your existing      │
│   ├── skills/         add-project, replan,    │  install). Slash commands +      │
│   │                   status-update, ...      │  subagent with persistent        │
│   ├── subagents/      mymanager-planner       │  memory + Anthropic Routine.     │
│   ├── commands/       /check-in, /replan, ... └──────────────────────────────────┘
│   ├── routines/       daily-check.json                          │
│   ├── dashboard-template/                                       │
│   └── schema/         project + goal YAML                       ▼
│                                              ┌──────────────────────────────────┐
└── mymanager-data/   ◄── YOUR private repo ──►│  Your YAML + markdown:           │
    ├── projects.yaml                          │  - which projects exist          │
    ├── goals/                                 │  - what their goals are          │
    ├── milestones/                            │  - your status log               │
    ├── status-log/                            │  - daily snapshots               │
    ├── snapshots/                             │  - generated dashboard.html      │
    └── presentations/                         └──────────────────────────────────┘
```

Framework is open-source. **Your data lives in a separate private repo you own.** See [`docs/PRIVACY.md`](docs/PRIVACY.md) and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Start here

### Prerequisites

- **Claude Code** installed (CLI or desktop app). Tested on the Anthropic CLI; should work in any harness that supports plugins.
- **Git** installed (you'll have two local git repos).
- **A place to host your private data** — private GitHub repo, private Gitea, or just a local folder you back up. Never a public remote.
- *(Optional)* Anthropic Managed Agents access if you want the cloud Routine to fire daily.
- **Python 3 with PyYAML** — the dashboard renderer is stdlib + PyYAML. On Homebrew Python: `pip3 install --user pyyaml` (or use the system package manager).

Examples below use `~/code/` as the parent directory — substitute whatever you prefer.

### 1. Clone the framework

```bash
mkdir -p ~/code
cd ~/code
git clone https://github.com/roishik/mymanager.git
```

### 2. Create your private data repo

```bash
cd ~/code
mkdir mymanager-data
cd mymanager-data
git init
# Later, when you have a private remote:
# git remote add origin git@github.com:yourname/mymanager-data.git  # MUST be private
```

The framework discovers the data repo in this order:

1. `$MYMANAGER_DATA` env var
2. Sibling `../mymanager-data/` next to the cloned framework
3. `~/mymanager-data/`

Set `MYMANAGER_DATA` in your shell rc if you keep the data repo elsewhere.

### 3. Install the plugin in Claude Code

```bash
# Inside Claude Code:
/plugin install ~/code/mymanager
```

After install, `/help` should show `/check-in`, `/replan`, `/brief`, `/dashboard`, `/add-project`, `/scan-projects`, `/validate`.

### 4. Onboard your first project

Two ways. Pick one.

**A. You know which project you want to add** (recommended for the first one):

```
/add-project
```

The skill will ask for: name, path, git remote (auto-detected from `path/.git/config`), language, and at least one goal (description, target, current, unit, cadence).

**B. You want to see candidates from a folder:**

```
/scan-projects ~/code/
```

It lists subdirs sorted by recent activity and **asks you to confirm each one** — never auto-adds. Confirmed candidates roll into `/add-project`.

After adding, the planner runs `replan` automatically to seed initial milestones + a "next action."

### 5. Render the dashboard

```
/dashboard
```

Renders `<your-mymanager-data>/dashboard.html` and opens it. Bookmark the file. Re-render whenever you want — it's a static file, no server.

### 6. (Optional, for the "doesn't rest" part) Wire the daily checks

Two complementary jobs:

- **Cloud Routine** (`routines/daily-check.json`) — runs on Anthropic infra even when your laptop is closed. Pulls GitHub/Linear signal, writes a snapshot, opens a PR to your data repo. **Edit the file to put your data-repo URL and your name in, then import it via Anthropic Managed Agents dashboard.**
- **Desktop scheduled task** (`scheduled-tasks/daily-local-walk.md`) — runs on your laptop daily. Walks `git log` for each tracked project, updates `last_commit_at`, rebuilds the dashboard. Configure in Claude Code's scheduled-tasks panel.

You can skip both for a week and just use `/check-in` + `/dashboard` manually — the system still works, you just lose the off-hours auto-updates.

---

## Cheat sheet

The example project ids below (`my-blog`, `my-app`, `side-hustle`) are placeholders — substitute your own.

### Every day (the only command you really need)

```
/check-in <project> "<what you did, what's next, what's blocked>"
```

This writes a status log entry **and** triggers `replan` in the same turn. The planner updates milestones, recomputes the next action, and flags anything off-track. The "re-evaluate on every check-in" promise is wired here.

Variants:

```
/check-in my-app "Wrote the v2 redesign brief. Ready to lock scope."
/check-in side-hustle "Customer demo Friday" --kpi paying-customers=0
/check-in my-blog "Decided on Bluehost + Astra theme. Standing up VPS this weekend." --kpi self-hosted-launch=0
```

Use `--kpi <goal-id>=<new-value>` (repeatable) when a number actually moved.

### When you want the big picture

```
/dashboard
```

Three panels: **Needs attention** (overdue check-ins, off-track KPIs), **Active projects** (last activity + next action), **Goals** (progress bars). Open the HTML in your browser. Re-render any time — it's fast.

### End of week

```
/brief weekly
```

Generates a markdown brief covering the last 7 days across all active projects. Output: `<your-mymanager-data>/presentations/YYYY-WW.md`.

Optional shipping formats:

```
/brief weekly --format mdpage     # Publish via md.page, get shareable URL
/brief weekly --format pptx       # PowerPoint deck (one slide per project)
/brief weekly --format docx       # Word document
```

### When something needs a deeper re-think

```
/replan                # all active projects
/replan my-app         # just one
```

Standalone replan is rarely needed — `/check-in` already triggers it. Use this when no specific update happened but you've changed your mind about scope/priority.

### Adding / managing projects

```
/add-project                              # interactive
/scan-projects <path> [<path2> ...]       # suggest from filesystem
```

Once added, manage existing entries by **editing the YAML files directly**:

```
<your-mymanager-data>/projects.yaml         ← bulk edits, reordering, archiving
<your-mymanager-data>/goals/<id>.yaml       ← change target, target_date, cadence
<your-mymanager-data>/milestones/<id>.yaml  ← rarely edit by hand; let replan manage it
```

Run `/replan <project>` after manual edits so the planner re-aligns.

### Marking a project paused / dormant / shipped

Don't delete entries — change the status field:

```yaml
# in projects.yaml
- id: my-app
  status: paused       # active | paused | dormant | shipped | abandoned
```

`status: active` and `paused` both show on the dashboard; `dormant`, `shipped`, and `abandoned` are filtered out. (`is_active` used to be a separate field — removed in v0.2 because it kept drifting from `status`.)

Or just ask the planner: `/check-in my-app "pausing this for a month — focusing on side-hustle"`.

### Common everyday flows, all in one place

| You want to… | Do this |
|---|---|
| Tell the manager you made progress | `/check-in <project> "..."` |
| See the dashboard | `/dashboard` |
| Add a new project | `/add-project` |
| Get a weekly summary | `/brief weekly` (writes markdown to `<data>/presentations/`) |
| Make the brief shareable | `/publish-to-mdpage <data>/presentations/2026-W21.md` |
| Sanity-check the data repo | `/validate` |
| Change a goal's target/date | Edit `<data>/goals/<id>.yaml` directly, then `/replan` |
| Pause a project | `/check-in <project> "pausing for now"` → planner offers to set status |
| Mark a project shipped | Set `status: shipped` in `projects.yaml` → `/replan` |
| Get an honest assessment of where you actually are | `/replan <project>` and read the planner's STATUS paragraph |

---

## How "doesn't rest until goals are achieved" actually works

- Each goal has `target`, `current`, `cadence`, `last_check_in_at`, and optionally `target_date`.
- The cloud daily Routine (`routines/daily-check.json`) walks your goals. If `now - last_check_in_at > cadence` OR `current/target < pace * on_track_threshold`, it appends a nudge to your status log and opens a PR to your data repo.
- The desktop scheduled task does the same for local-filesystem signal (`git log`, file mtime).
- Both feed the dashboard's **Needs attention** panel.
- No push notifications in v1 — the dashboard's job is to be uncomfortable when you avoid it. Graduated nagging is a v2 surface decision (the design log explains why).

If a goal hits its target, the planner proposes `status: shipped` for that goal (or the whole project) on the next replan — you confirm or override.

---

## File locations cheat sheet

| If you need… | Look in |
|---|---|
| Your project list | `<data>/projects.yaml` |
| A specific goal's details | `<data>/goals/<goal-id>.yaml` |
| A project's milestone list | `<data>/milestones/<project-id>.yaml` |
| Your status history | `<data>/status-log/` (one file per entry) |
| The dashboard | `<data>/dashboard.html` (open in browser) |
| Weekly briefs | `<data>/presentations/` |
| Daily snapshots from routines | `<data>/snapshots/` |
| Why something is the way it is | `<framework>/.design-log/` (gitignored, personal) |
| Forker docs / examples | `<framework>/docs/` |
| Schemas (what the YAML should look like) | `<framework>/schema/` |
| Skill internals | `<framework>/skills/<skill>/SKILL.md` |
| The planner's persona | `<framework>/subagents/mymanager-planner/AGENT.md` |
| The planner's memory | `~/.claude/projects/<encoded-cwd>/memory/` (CWD with `/` replaced by `-`) |

(`<data>` = your `mymanager-data/` directory; `<framework>` = your clone of this repo.)

---

## What's intentionally not here (v1 deferrals)

- Leantime / Mem0 / OpenHands integration
- Slack / Telegram nudging surfaces
- Stripe / billing auto-pull
- Beeminder commitment device
- Graduated, configurable nag policies
- Next.js dashboard with auth

The competitive landscape research that informed each deferral is in the design log if/when you want to revisit one.

---

## Slash commands — full reference

| Command | What it does |
|---|---|
| `/check-in <project> "<update>" [--kpi <goal>=<value>]` | Append a status entry **and** trigger re-plan in the same turn |
| `/replan [project]` | Re-evaluate milestones + next action (defaults to all active projects) |
| `/brief [weekly\|today\|monthly] [--format markdown\|mdpage\|pptx\|docx]` | Generate a brief |
| `/dashboard` | Regenerate `dashboard.html` and open it |
| `/add-project [name] [path]` | Interactive add to `projects.yaml` |
| `/scan-projects <path> [<path2> ...]` | Suggest candidates from a filesystem path; you confirm each |

---

## Contributing

PRs welcome on the framework. Please don't include `mymanager-data/` content or personal project lists in PRs — see [`docs/PRIVACY.md`](docs/PRIVACY.md) and [`CONTRIBUTING.md`](CONTRIBUTING.md).

## License

MIT — see [`LICENSE`](LICENSE).
