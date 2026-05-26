# Privacy & data separation

This framework is MIT-licensed and forkable. Your data is yours and stays in a separate repo you control.

## The split

| `mymanager/` (this repo) | `mymanager-data/` (yours, private) |
|---|---|
| Public, MIT, forkable | Private, **never push to a public remote** |
| Skills, commands, subagent, schemas, dashboard template, routines | `projects.yaml`, `goals/`, `milestones/`, `status-log/`, `snapshots/`, `presentations/`, `dashboard.html` |
| Designed to be shared | Designed to be yours alone |

The two are **sibling directories**, not parent/child. Git treats them as independent repositories.

`.gitignore` alone is not the line of defense — it's brittle (case-insensitive filesystems, custom data dir names). The real guarantees are:

1. **The data repo points at a private remote.** Verify with `gh repo view --json isPrivate`. The data repo ships a `pre-push` hook that aborts if the remote isn't private — keep it active.
2. **Skills validate the resolved data dir.** Every skill that writes files checks `realpath($MYMANAGER_DATA)` is not inside `realpath($CLAUDE_PLUGIN_ROOT)`. A typo like `MYMANAGER_DATA=~/code/mymanager` will fail loudly, not write into the public repo.

## How to set this up safely

Paths below use `~/code/` as an illustrative parent directory — substitute whatever you prefer.

1. **Fork or clone `mymanager/`** to a working directory of your choice (`~/code/mymanager/`, `~/projects/mymanager/`, etc.).
2. **Create your data repo as a sibling, private from the first commit**:
   ```bash
   cd ~/code                 # whatever parent dir you used for the framework
   mkdir mymanager-data
   cd mymanager-data
   git init
   # Create the remote as PRIVATE explicitly — don't rely on a GitHub default.
   gh repo create <your-user>/mymanager-data --private --source=. --remote=origin
   ```
   Use a **private** GitHub repo, a private Gitea, a self-hosted bare repo on a server you control, or a cloud-synced folder. Never a public remote.
3. **Install the pre-push hook** that aborts if the remote isn't private:
   ```bash
   cp ../mymanager/scripts/pre-push-private-check.sh .git/hooks/pre-push
   chmod +x .git/hooks/pre-push
   ```
4. **Verify the boundary**:
   ```bash
   cd ~/code/mymanager
   git status                # should NOT mention anything under mymanager-data/
   cd ../mymanager-data
   git status                # tracks ONLY your data files
   gh repo view --json isPrivate -q .isPrivate   # must print: true
   ```

## What if I want to keep data inside the framework dir?

You can — but you must:

1. Place it at `mymanager/data/` (the framework's `.gitignore` already excludes `data/` and `mymanager-data/` patterns).
2. Run `git init` *inside* that `data/` directory so it's its own git repo with its own remote.
3. Double-check by attempting `git add data/` from the framework repo — git should refuse because of the inner `.git` dir.

This is supported but more error-prone than the sibling layout. Recommended only if you're already comfortable with nested git repos.

## What gets gitignored in the framework

- `.design-log/` — your private notes about prompts and decisions
- `data/`, `mymanager-data/` — guards in case you accidentally put data inside the framework checkout
- Standard OS / editor / language junk

See [`.gitignore`](../.gitignore).

## What I might accidentally commit anyway

- **Hardcoded project names in a skill or test** — review skill files when editing them; never put your real project names in framework code
- **Personal anecdotes in the planner subagent system prompt** — the subagent's *memory* is private (lives in `~/.claude/projects/.../memory/`, not in this repo) but its *system prompt* is in this repo. Keep that prompt generic.
- **Screenshots of dashboards in docs** — if you publish examples, redact them.

## Backups

The data repo and the design log are single points of failure:

- **`mymanager-data/`** — push to your private remote regularly. A `git push` after every `/check-in` is cheap and gets you off-disk durability. The pre-push hook keeps you honest about the remote being private.
- **`.design-log/` (in the framework checkout)** — this is gitignored, so it never reaches your remotes. Put the framework checkout on Time Machine / iCloud Drive / a backup tool, or maintain a private bare-repo mirror of it (`git remote add design-backup git@private:you/mymanager-design.git` in a *separate* clone, never the public one).
- **At-rest encryption** — if your private remote is a third party (GitHub, GitLab) and the data is sensitive, consider `git-crypt` for selective encryption (KPIs, revenue figures) or `age` for whole-tree encryption before push.

## Threat model

This is a personal productivity tool for one user. The threat model is:
- Accidentally pushing private project names / goals to a public GitHub
- Accidentally including personal context in an open-source PR
- Sharing screenshots of the dashboard publicly
- **Prompt injection** via free-text content the planner subagent ingests (status-log entries, `projects.yaml` `notes:` fields, MCP-sourced GitHub/Linear text). The planner subagent's tool list is intentionally minimal (no `Bash`, no `WebFetch`) and user content is delimiter-framed before being handed to the LLM. Treat any data file as untrusted input regardless.
- **Dashboard XSS** — the dashboard renderer (`dashboard-template/render.py`) HTML-escapes every substitution and the template ships a `Content-Security-Policy` meta tag. Don't disable either if you fork the template.

It is **not** designed to be secure against:
- A compromised laptop
- A malicious MCP server you've installed
- A compromised Anthropic account (routines run with your auth)

Plan accordingly.

## Removing yourself / forking cleanly

If you fork this repo to build your own variant:

1. Delete `.design-log/` (your private log) — it's gitignored already, but if you happen to copy it from your working tree, clear it.
2. Update `plugin.json`'s `author`, `homepage`, `repository` fields.
3. Update `LICENSE` copyright.
4. The planner subagent system prompt is already generic — verify it stays that way.

The data repo is yours by construction; nothing to remove there.
