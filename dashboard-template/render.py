#!/usr/bin/env python3
"""Render mymanager-data/ into a static dashboard.html.

Invoked by the build-dashboard skill. Pure read on data files, pure write on
the output. Does not modify state.

Stdlib only — no Jinja2, no Tailwind CDN. All values are HTML-escaped before
substitution (see _esc); the template uses string.Template ($var) substitution
so there's no `{{ }}` arbitrary-expression surface to misuse.

Inputs (read):
  $CLAUDE_PLUGIN_ROOT/dashboard-template/index.html         # outer shell
  $CLAUDE_PLUGIN_ROOT/dashboard-template/dashboard.css      # styles
  <data_dir>/projects.yaml
  <data_dir>/goals/*.yaml

Outputs (write):
  <data_dir>/dashboard.html
  <data_dir>/dashboard.css                                  # copy, so the file is self-contained
"""

from __future__ import annotations

import datetime as dt
import html
import json
import pathlib
import shutil
import string
import sys

# Make `lib/` importable: the renderer lives at <plugin_root>/dashboard-template/render.py.
_HERE = pathlib.Path(__file__).resolve().parent
_PLUGIN_ROOT = _HERE.parent
sys.path.insert(0, str(_PLUGIN_ROOT / "lib"))

from resolve_data_dir import resolve_data_dir  # noqa: E402

try:
    import yaml  # PyYAML — only external dep, ships on Homebrew/system Python.
except ImportError:
    sys.exit("MyManager: PyYAML is required. Install with: pip3 install --user pyyaml")


# ────────────────────────────── helpers ────────────────────────────── #


def _now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _parse_iso(s):
    """Accept None, strings, or already-parsed datetimes (PyYAML coerces ISO timestamps)."""
    if s is None:
        return None
    if isinstance(s, dt.datetime):
        return s if s.tzinfo else s.replace(tzinfo=dt.timezone.utc)
    if not isinstance(s, str):
        return None
    s = s.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)


def _relative(when, now=None):
    if when is None:
        return "—"
    now = now or _now_utc()
    delta = now - when
    secs = int(delta.total_seconds())
    if secs < 0:
        return f"in {_humanize(-secs)}"
    if secs < 60:
        return "just now"
    return f"{_humanize(secs)} ago"


def _humanize(secs):
    minutes = secs // 60
    if minutes < 60:
        return f"{minutes}m"
    hours = minutes // 60
    if hours < 48:
        return f"{hours}h"
    days = hours // 24
    if days < 14:
        return f"{days}d"
    weeks = days // 7
    if weeks < 8:
        return f"{weeks}w"
    months = days // 30
    return f"{months}mo"


def _track_class(pct):
    if pct >= 70:
        return "ok"
    if pct >= 40:
        return "warn"
    return "miss"


def _pct(current, target):
    try:
        c = float(current)
        t = float(target)
    except (TypeError, ValueError):
        return 0
    if t <= 0:
        return 0
    return max(0, min(100, int(round(100 * c / t))))


def _load_yaml(path):
    try:
        with path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return None


def _read_version(plugin_root):
    manifest = plugin_root / ".claude-plugin" / "plugin.json"
    try:
        return json.loads(manifest.read_text())["version"]
    except Exception:  # noqa: BLE001
        return "0.0.0"


def _esc(value):
    """HTML-escape ANY value for safe substitution. Numbers/None pass through as strings."""
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def _render(template_text, mapping):
    """string.Template safe_substitute with pre-escaped values."""
    return string.Template(template_text).safe_substitute(mapping)


# ────────────────────────────── card templates ────────────────────────────── #


_BLOCKER_CARD = """      <article class="card">
        <div class="card-row">
          <div>
            <h3 class="card-h">$project_name</h3>
            <p class="card-sub">$description</p>
          </div>
          <div class="meta mono">
            <div>Waiting on: $waiting_on</div>
            <div class="mt-1">Since: $since_relative</div>
          </div>
        </div>
      </article>
"""

_ATTENTION_CARD = """      <article class="card">
        <div class="card-row">
          <div>
            <h3 class="card-h">$name</h3>
            <p class="card-sub">$reason</p>
          </div>
          <div class="meta mono">
            <div>Last check-in: $last_user_checkin_relative</div>
            <div class="mt-1">$path</div>
          </div>
        </div>
        $next_action_block
      </article>
"""

_ACTIVE_CARD = """      <article class="card">
        <div class="card-row">
          <div>
            <h3 class="card-h">$name <span class="pill $status">$status</span></h3>
            <p class="card-sub">$language</p>
          </div>
          <div class="meta mono">
            <div>Last commit: $last_commit_relative</div>
            <div class="mt-1">Last check-in: $last_user_checkin_relative</div>
          </div>
        </div>
        $next_action_block
      </article>
"""

_GOAL_CARD = """      <div class="card">
        <div class="goal-row">
          <div>
            <span class="goal-desc">$description</span>
            <span class="goal-project mono">($project_id)</span>
          </div>
          <div class="goal-current mono">
            <span class="strong">$current</span>
            <span class="muted">/ $target $unit</span>
          </div>
        </div>
        <div class="progress-track">
          <div class="progress-fill $track_class" style="width: $pct%"></div>
        </div>
        <div class="goal-foot">
          <span>$cadence check-in · last: $last_check_in_relative</span>
          <span>$pct%</span>
        </div>
      </div>
"""

_NEXT_ACTION_BLOCK = """<div class="next-action">
          <span class="next-action-label">Next action:</span>
          <span>$next_action</span>
        </div>"""


def _wrap_grid_or_empty(cards, empty_message):
    if not cards:
        return f'    <p class="empty">{_esc(empty_message)}</p>'
    return '    <div class="card-grid">\n' + "".join(cards) + "    </div>"


# ────────────────────────────── core ────────────────────────────── #


def main():
    data_dir = resolve_data_dir()
    plugin_root = _PLUGIN_ROOT

    projects_raw = _load_yaml(data_dir / "projects.yaml") or {}
    projects = projects_raw.get("projects", [])

    goals_dir = data_dir / "goals"
    goal_files = sorted(goals_dir.glob("*.yaml")) if goals_dir.is_dir() else []
    goals = []
    for gf in goal_files:
        g = _load_yaml(gf)
        if g:
            goals.append(g)

    now = _now_utc()

    # ─── projects → categorize ───
    active_views, attention_views, blocker_views = [], [], []

    for p in projects:
        status = p.get("status", "dormant")
        is_active_or_paused = status in {"active", "paused"}

        last_checkin = _parse_iso(p.get("last_user_checkin"))
        last_commit = _parse_iso(p.get("last_commit_at"))
        next_action = p.get("next_action") or ""

        reasons = []
        if status == "active":
            if last_checkin is None:
                reasons.append("Never checked in")
            elif (now - last_checkin).days > 14:
                reasons.append(f"No check-in in {(now - last_checkin).days} days")

        for b in (p.get("blocked_on") or []):
            since = _parse_iso(b.get("since"))
            if since is None:
                continue
            blocker_views.append({
                "project_id": p.get("id"),
                "project_name": p.get("name", p.get("id", "?")),
                "description": b.get("description", ""),
                "waiting_on": b.get("waiting_on", "?"),
                "since_relative": _relative(since, now),
                "_since": since,
            })
            if (now - since).days > 3 and status == "active":
                reasons.append(f"Waiting on {b.get('waiting_on')} for {(now - since).days}d")

        view = {
            "id": p.get("id"),
            "name": p.get("name", p.get("id", "?")),
            "status": status,
            "language": p.get("language") or "",
            "path": p.get("path", ""),
            "next_action": next_action,
            "last_user_checkin_relative": _relative(last_checkin, now),
            "last_commit_relative": _relative(last_commit, now),
            "reason": "; ".join(reasons),
        }

        if reasons and is_active_or_paused:
            attention_views.append(view)
        elif is_active_or_paused:
            active_views.append(view)

    blocker_views.sort(key=lambda b: b["_since"])

    # ─── render each section ───
    def _next_action_block(view):
        if not view.get("next_action"):
            return ""
        return _render(_NEXT_ACTION_BLOCK, {"next_action": _esc(view["next_action"])})

    blocker_cards = [
        _render(_BLOCKER_CARD, {
            "project_name": _esc(b["project_name"]),
            "description": _esc(b["description"]),
            "waiting_on": _esc(b["waiting_on"]),
            "since_relative": _esc(b["since_relative"]),
        })
        for b in blocker_views
    ]

    attention_cards = [
        _render(_ATTENTION_CARD, {
            "name": _esc(v["name"]),
            "reason": _esc(v["reason"]),
            "last_user_checkin_relative": _esc(v["last_user_checkin_relative"]),
            "path": _esc(v["path"]),
            "next_action_block": _next_action_block(v),
        })
        for v in attention_views
    ]

    active_cards = [
        _render(_ACTIVE_CARD, {
            "name": _esc(v["name"]),
            "status": _esc(v["status"]),
            "language": _esc(v["language"]),
            "last_commit_relative": _esc(v["last_commit_relative"]),
            "last_user_checkin_relative": _esc(v["last_user_checkin_relative"]),
            "next_action_block": _next_action_block(v),
        })
        for v in active_views
    ]

    goal_cards = []
    for g in goals:
        pct = _pct(g.get("current"), g.get("target"))
        goal_cards.append(_render(_GOAL_CARD, {
            "description": _esc(g.get("description", "")),
            "project_id": _esc(g.get("project", "")),
            "current": _esc(g.get("current")),
            "target": _esc(g.get("target")),
            "unit": _esc(g.get("unit", "")),
            "cadence": _esc(g.get("cadence", "")),
            "pct": _esc(pct),
            "track_class": _esc(_track_class(pct)),
            "last_check_in_relative": _esc(_relative(_parse_iso(g.get("last_check_in_at")), now)),
        }))

    blocked_html = _wrap_grid_or_empty(blocker_cards, "Nothing blocked. Keep moving.")
    attention_html = _wrap_grid_or_empty(attention_cards, "All clear — nothing overdue or off-track.")
    active_html = _wrap_grid_or_empty(active_cards, "No active projects yet. Run /add-project or /scan-projects.")
    goals_html = _wrap_grid_or_empty(goal_cards, "No goals defined yet. Add one when registering a project.")

    # ─── assemble outer shell ───
    template_text = (plugin_root / "dashboard-template" / "index.html").read_text(encoding="utf-8")
    out_html = _render(template_text, {
        "generated_at": _esc(now.strftime("%Y-%m-%d %H:%M UTC")),
        "data_path": _esc(str(data_dir)),
        "version": _esc(_read_version(plugin_root)),
        "n_active": _esc(len(active_views)),
        "n_attention": _esc(len(attention_views)),
        "n_blocked": _esc(len(blocker_views)),
        "blocked_plural": "" if len(blocker_views) == 1 else "s",
        "attention_plural": "" if len(attention_views) == 1 else "s",
        "blocked_html": blocked_html,
        "attention_html": attention_html,
        "active_html": active_html,
        "goals_html": goals_html,
    })

    out_path = data_dir / "dashboard.html"
    css_path = data_dir / "dashboard.css"
    out_path.write_text(out_html, encoding="utf-8")
    shutil.copyfile(plugin_root / "dashboard-template" / "dashboard.css", css_path)

    print(f"Dashboard rendered → {out_path}")
    print(f"Stylesheet copied → {css_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
