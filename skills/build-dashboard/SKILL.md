---
name: build-dashboard
description: Render the static HTML dashboard from projects.yaml + goals/ + latest snapshot. Writes mymanager-data/dashboard.html and opens it (macOS/Linux/Windows). Read-only on data.
allowed-tools: Bash
---

# build-dashboard

Regenerate the static dashboard. Pure read on data, write on the output file.

The rendering itself lives in `dashboard-template/render.py` — a stdlib-only Python script that does HTML-escaping for every substitution. **Do not re-implement the rendering in the LLM** — invoke the script.

## What the skill does

1. Run the renderer:

   ```bash
   python3 "$CLAUDE_PLUGIN_ROOT/dashboard-template/render.py"
   ```

   The script:
   - Resolves the data dir via `lib/resolve_data_dir.py` (guards against writing into the framework checkout).
   - Reads `projects.yaml`, `goals/*.yaml`.
   - Categorizes projects into blocked / needs-attention / active (rules below).
   - Writes `<data_dir>/dashboard.html` and copies `<data_dir>/dashboard.css`.
   - HTML-escapes every substituted value.
   - Exits non-zero with a clear message on failure.

2. Open the dashboard:

   ```bash
   data_dir="$(MYMANAGER_DATA_ONLY=1 python3 "$CLAUDE_PLUGIN_ROOT/lib/resolve_data_dir.py")"
   case "$(uname -s)" in
     Darwin)  open "$data_dir/dashboard.html" ;;
     Linux)   xdg-open "$data_dir/dashboard.html" ;;
     MINGW*|MSYS*|CYGWIN*) start "$data_dir/dashboard.html" ;;
     *)       echo "Open manually: $data_dir/dashboard.html" ;;
   esac
   ```

3. Print the path so the user can re-open later.

## Categorization rules (implemented in render.py)

A project is in **needs-attention** if `status == active` AND any of:
- `last_user_checkin` is missing OR more than 14 days old
- any `blocked_on[]` entry is older than 3 days

A project is in **blocked** if it has any `blocked_on[]` entries (regardless of age, but sorted oldest-first; the >3-day rule only escalates it into the attention list).

A project is in **active** if `status in {active, paused}` AND it's not in needs-attention.

Goals (separate panel) show progress bars colored by `current / target`: ≥70% green, ≥40% amber, else red.

## What you do NOT do

- Don't open `render.py` and rewrite its logic in this skill. If the logic needs to change, edit `render.py`.
- Don't fetch live data (GitHub commits, Linear, etc.) — the dashboard reflects what's in the data repo.
- Don't include personal info in error messages that might end up in shared logs.

## Dependencies

- Python 3 (stdlib only + PyYAML, which ships on Homebrew Python and most distros). If `import yaml` fails, instruct the user: `pip3 install --user pyyaml`. Do not install it yourself.
