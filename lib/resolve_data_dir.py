"""Single source of truth for locating mymanager-data/.

Used by every skill that reads or writes the data repo. Import this rather than
re-implementing the resolution order.

Resolution order:
  1. $MYMANAGER_DATA (explicit override)
  2. $CLAUDE_PLUGIN_ROOT/../mymanager-data/ (sibling-of-framework, recommended layout)
  3. $HOME/mymanager-data/

After resolution, asserts that the resolved path is NOT inside the framework
checkout — guards against a typo like `export MYMANAGER_DATA=~/code/mymanager`
silently writing data into the public plugin repo.
"""

from __future__ import annotations

import os
import pathlib
import sys


class DataDirError(SystemExit):
    """Raised when the data dir can't be located or is unsafe."""

    def __init__(self, message: str) -> None:
        super().__init__(f"MyManager: {message}")


def _plugin_root() -> pathlib.Path | None:
    raw = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if not raw:
        return None
    return pathlib.Path(raw).expanduser().resolve()


def resolve_data_dir() -> pathlib.Path:
    """Return the data dir, raising DataDirError on failure.

    Caller may catch DataDirError or let it propagate; either way the message
    points the user at docs/PRIVACY.md for setup.
    """
    candidates: list[pathlib.Path] = []

    env = os.environ.get("MYMANAGER_DATA")
    if env:
        candidates.append(pathlib.Path(env).expanduser())

    plugin_root = _plugin_root()
    if plugin_root is not None:
        candidates.append(plugin_root.parent / "mymanager-data")

    candidates.append(pathlib.Path.home() / "mymanager-data")

    for candidate in candidates:
        if candidate.is_dir():
            resolved = candidate.resolve()
            _guard_not_inside_plugin(resolved, plugin_root)
            return resolved

    raise DataDirError(
        "data repo not found. Set $MYMANAGER_DATA, place mymanager-data/ "
        "next to the framework checkout, or symlink it to ~/mymanager-data. "
        "See docs/PRIVACY.md for the setup steps."
    )


def _guard_not_inside_plugin(
    resolved: pathlib.Path, plugin_root: pathlib.Path | None
) -> None:
    if plugin_root is None:
        return
    try:
        resolved.relative_to(plugin_root)
    except ValueError:
        return  # not inside — good
    raise DataDirError(
        f"resolved data dir ({resolved}) is INSIDE the framework checkout "
        f"({plugin_root}). This would write personal data into the public repo. "
        "Refusing. Fix $MYMANAGER_DATA or move the data dir to a sibling location."
    )


if __name__ == "__main__":
    # Allow `python3 lib/resolve_data_dir.py` for shell scripts that just want the path.
    try:
        print(resolve_data_dir())
    except DataDirError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
