#!/usr/bin/env python3
"""Walk mymanager-data/ and report integrity issues.

Checks:
  - projects.yaml schema (required fields, enum values, kebab-case ids)
  - goals/<id>.yaml each has matching id, valid `project` foreign key, all required fields
  - milestones/<project-id>.yaml exists for every project; each milestone has valid fields
  - foreign keys cross-validate:
      project.goals[]      → file in goals/
      project.milestones[] → entry in milestones/<id>.yaml
      milestone.blocks_goal → file in goals/
      goal.project         → entry in projects.yaml

Exit codes:
  0 — no issues
  1 — issues found (printed to stderr in the form "FILE:KEY  message")
  2 — couldn't run at all (missing data dir, etc.)

Stdlib + PyYAML only. Not a substitute for a real JSON Schema validator,
but covers the drift cases the senior eng review flagged.
"""

from __future__ import annotations

import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from resolve_data_dir import resolve_data_dir, DataDirError  # noqa: E402

try:
    import yaml
except ImportError:
    print("MyManager validate: PyYAML required. pip3 install --user pyyaml", file=sys.stderr)
    sys.exit(2)


_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_PROJECT_STATUSES = {"active", "paused", "dormant", "shipped", "abandoned"}
_GOAL_CADENCES = {"daily", "weekly", "biweekly", "monthly"}
_MILESTONE_STATUSES = {"open", "in_progress", "done", "dropped", "cancelled"}
_MILESTONE_SIZES = {"quick", "small", "medium", "large", "epic", None}

_PROJECT_REQUIRED = {"id", "name", "path", "status"}
_GOAL_REQUIRED = {"id", "project", "description", "target", "current", "cadence"}
_MILESTONE_REQUIRED = {"id", "description", "status", "order"}


def _check(issues, ok, file, key, message):
    if not ok:
        issues.append(f"{file}:{key}  {message}")


def validate(data_dir):
    issues = []

    # ─── projects.yaml ───
    projects_path = data_dir / "projects.yaml"
    if not projects_path.is_file():
        issues.append(f"{projects_path}:_  missing — nothing else to validate")
        return issues
    projects_raw = yaml.safe_load(projects_path.read_text(encoding="utf-8")) or {}
    projects = projects_raw.get("projects", [])
    project_ids = set()

    for p in projects:
        pid = p.get("id", "<no-id>")
        _check(issues, pid not in project_ids, projects_path, pid, "duplicate project id")
        project_ids.add(pid)
        for req in _PROJECT_REQUIRED:
            _check(issues, req in p, projects_path, pid, f"missing required field `{req}`")
        if "id" in p:
            _check(issues, bool(_SLUG.match(p["id"])), projects_path, pid, "id must be kebab-case (^[a-z0-9][a-z0-9-]*$)")
        if "status" in p:
            _check(issues, p["status"] in _PROJECT_STATUSES, projects_path, pid, f"status `{p['status']}` not in {sorted(_PROJECT_STATUSES)}")
        _check(issues, "is_active" not in p, projects_path, pid, "field `is_active` was removed; delete it (computed from status)")
        _check(issues, "kpis" not in p, projects_path, pid, "field `kpis` was removed; move KPI numbers to goals/<id>.yaml")
        for b in (p.get("blocked_on") or []):
            for req in ("description", "waiting_on", "since"):
                _check(issues, req in b, projects_path, pid, f"blocker missing `{req}`")

    # ─── goals/ ───
    goals_dir = data_dir / "goals"
    goal_files = sorted(goals_dir.glob("*.yaml")) if goals_dir.is_dir() else []
    goal_ids = set()
    for gf in goal_files:
        g = yaml.safe_load(gf.read_text(encoding="utf-8")) or {}
        gid = g.get("id", "<no-id>")
        _check(issues, gid == gf.stem, gf, gid, f"goal id `{gid}` doesn't match filename `{gf.stem}`")
        _check(issues, gid not in goal_ids, gf, gid, "duplicate goal id")
        goal_ids.add(gid)
        for req in _GOAL_REQUIRED:
            _check(issues, req in g, gf, gid, f"missing required field `{req}`")
        if "cadence" in g:
            _check(issues, g["cadence"] in _GOAL_CADENCES, gf, gid, f"cadence `{g['cadence']}` not in {sorted(_GOAL_CADENCES)}")
        if "project" in g:
            _check(issues, g["project"] in project_ids, gf, gid, f"project `{g['project']}` not in projects.yaml")

    # cross-check: project.goals[] → goals/
    for p in projects:
        pid = p.get("id", "<no-id>")
        for ref in (p.get("goals") or []):
            _check(issues, ref in goal_ids, projects_path, pid, f"references missing goal `{ref}`")

    # ─── milestones/<id>.yaml ───
    milestones_dir = data_dir / "milestones"
    for p in projects:
        pid = p.get("id")
        if not pid:
            continue
        mf = milestones_dir / f"{pid}.yaml"
        if not mf.is_file():
            # Allowed for newly-added projects, but flag as info.
            issues.append(f"{mf}:_  missing milestone file for project `{pid}` (run /replan to seed)")
            continue
        m = yaml.safe_load(mf.read_text(encoding="utf-8")) or {}
        _check(issues, m.get("project") == pid, mf, "_", f"`project:` field is `{m.get('project')}`, expected `{pid}`")
        seen_ids = set()
        for entry in (m.get("milestones") or []):
            mid = entry.get("id", "<no-id>")
            _check(issues, mid not in seen_ids, mf, mid, "duplicate milestone id in file")
            seen_ids.add(mid)
            for req in _MILESTONE_REQUIRED:
                _check(issues, req in entry, mf, mid, f"missing required field `{req}`")
            if "status" in entry:
                _check(issues, entry["status"] in _MILESTONE_STATUSES, mf, mid, f"status `{entry['status']}` not in {sorted(_MILESTONE_STATUSES)}")
            if "size_label" in entry:
                _check(issues, entry["size_label"] in _MILESTONE_SIZES, mf, mid, f"size_label `{entry['size_label']}` not allowed")
            bg = entry.get("blocks_goal")
            if bg is not None:
                _check(issues, bg in goal_ids, mf, mid, f"blocks_goal `{bg}` not in goals/")
        # cross-check: project.milestones[] → milestone ids in file
        for ref in (p.get("milestones") or []):
            _check(issues, ref in seen_ids, projects_path, pid, f"references missing milestone `{ref}` in {mf.name}")

    return issues


def main():
    try:
        data_dir = resolve_data_dir()
    except DataDirError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    issues = validate(data_dir)
    if not issues:
        print(f"OK — no issues in {data_dir}")
        return 0
    print(f"{len(issues)} issue(s) in {data_dir}:", file=sys.stderr)
    for line in issues:
        print(f"  {line}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
