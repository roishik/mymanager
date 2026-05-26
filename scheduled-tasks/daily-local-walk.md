---
name: mymanager-daily-local-walk
description: Daily desktop scheduled task. Walks each tracked project's local path, gathers git/fs activity, updates the day's snapshot, and rebuilds the dashboard. Needed because Anthropic Routines have no local filesystem access.
schedule: "0 8 * * *"
timezone: "local"
allowed-tools: Read, Edit, Write, Bash, Skill
---

# Daily local walk

Runs once a day on the user's laptop (Claude Code desktop scheduled task). Complement to the cloud `daily-check` routine: handles everything that needs local filesystem visibility.

## Steps

1. Locate the data repo via the shared helper:
   ```bash
   data_dir="$(python3 "$CLAUDE_PLUGIN_ROOT/lib/resolve_data_dir.py")"
   ```
   The helper errors out (and points the user at `docs/PRIVACY.md`) if no data dir exists or if the resolved path lives inside the framework checkout.

2. Today's snapshot path: `<data_dir>/snapshots/YYYY-MM-DD.json` (UTC date). If the cloud routine already wrote one today, merge into it; otherwise create a new structure.

3. For each project in `projects.yaml` where `status in {active, paused}`:
   - If `path` exists on disk:
     - `git -C "$path" log -1 --format='%H %ai %s' 2>/dev/null` → write `last_commit_sha`, `last_commit_at`
     - `git -C "$path" log --since="24 hours ago" --oneline 2>/dev/null` → count commits last 24h
     - `git -C "$path" status --porcelain 2>/dev/null | wc -l` → count uncommitted changes
     - Portable last-mtime: `stat -c %Y "$path" 2>/dev/null || stat -f %m "$path"` (Linux first, macOS fallback) → approximate "did you touch files"
   - If `path` missing:
     - Write `path_missing: true` to the snapshot entry for this project. The dashboard surfaces this as a warning.
4. Update `projects.yaml` in place: write back `last_commit_sha`, `last_commit_at` for each project. Use a small Python or yq snippet — preserve comments and ordering.
5. Append today's local-walk fields to `snapshots/YYYY-MM-DD.json` under each project's entry.
6. Invoke the `mymanager:build-dashboard` skill to regenerate `dashboard.html`.
7. If any project has `last_commit_at > previous_snapshot.last_commit_at` AND `last_user_checkin < last_commit_at`, append a gentle nudge to today's status-log:
   ```
   [LOCAL-WALK NUDGE] <project_name>: code activity since your last check-in (<N> commits in 24h). Want to log a status update? Run /check-in <project_id> "..."
   ```
8. Print a one-line summary to stdout: `mymanager local walk: N projects, M committed in 24h, K need check-in`.

## Notes

- **Don't auto-commit changes** to the data repo from this task. Modify `projects.yaml` in-place but leave it to the user to commit. This is intentionally less aggressive than the cloud routine's PR flow because changes here are mechanical (just timestamps).
- **Do not invoke `replan`** automatically here. Status changes detected by the walk are *hints*, not user input. Surfaces them as nudges in the snapshot/dashboard; doesn't re-plan.
- **Be quiet on no-change days.** If nothing moved, the dashboard rebuild is enough — no need to spam the status log.

## Setup

Two ways to run this on a schedule. Pick one.

### Option A: macOS launchd (recommended on a laptop)

This is the most reliable way to fire on a desktop that sleeps. Create `~/Library/LaunchAgents/com.mymanager.daily-walk.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.mymanager.daily-walk</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>-lc</string>
    <string>claude --task "$HOME/code/mymanager/scheduled-tasks/daily-local-walk.md"</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>8</integer><key>Minute</key><integer>0</integer></dict>
  <key>RunAtLoad</key><false/>
  <key>StandardOutPath</key><string>/tmp/mymanager-walk.out</string>
  <key>StandardErrorPath</key><string>/tmp/mymanager-walk.err</string>
</dict>
</plist>
```

Load it once: `launchctl load -w ~/Library/LaunchAgents/com.mymanager.daily-walk.plist`. Replace the path in `ProgramArguments` with your actual framework checkout.

### Option B: plain cron (Linux or macOS without sleep)

```cron
0 8 * * *  /usr/local/bin/claude --task "$HOME/code/mymanager/scheduled-tasks/daily-local-walk.md"
```

The exact `claude` CLI invocation depends on your Claude Code version. Verify with `claude --help` once before relying on the cron. If your Claude Code build doesn't expose a `--task` flag yet, run the equivalent: `claude "Run the scheduled-tasks/daily-local-walk skill from the mymanager plugin."` — it's slower but works.
