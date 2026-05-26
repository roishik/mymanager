#!/usr/bin/env bash
# Shell counterpart of lib/resolve_data_dir.py.
# Source this file from a skill's bash block: `. "$CLAUDE_PLUGIN_ROOT/lib/resolve_data_dir.sh"`
# then call `resolve_data_dir` — it prints the absolute path or exits non-zero.
#
# Resolution order matches the Python lib. Realpath guard included.

resolve_data_dir() {
  local candidate resolved plugin_resolved
  local candidates=()

  if [ -n "${MYMANAGER_DATA:-}" ]; then
    candidates+=("$(eval echo "$MYMANAGER_DATA")")
  fi

  if [ -n "${CLAUDE_PLUGIN_ROOT:-}" ]; then
    candidates+=("$CLAUDE_PLUGIN_ROOT/../mymanager-data")
  fi

  candidates+=("$HOME/mymanager-data")

  for candidate in "${candidates[@]}"; do
    if [ -d "$candidate" ]; then
      # macOS lacks GNU readlink; use python's realpath if available, else manual.
      if command -v python3 >/dev/null 2>&1; then
        resolved="$(python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$candidate")"
      else
        resolved="$(cd "$candidate" && pwd -P)"
      fi

      if [ -n "${CLAUDE_PLUGIN_ROOT:-}" ]; then
        if command -v python3 >/dev/null 2>&1; then
          plugin_resolved="$(python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$CLAUDE_PLUGIN_ROOT")"
        else
          plugin_resolved="$(cd "$CLAUDE_PLUGIN_ROOT" && pwd -P)"
        fi
        case "$resolved/" in
          "$plugin_resolved"/*)
            echo "MyManager: resolved data dir ($resolved) is INSIDE the framework checkout ($plugin_resolved). Refusing — would write personal data into the public repo." >&2
            return 1
            ;;
        esac
      fi

      printf '%s\n' "$resolved"
      return 0
    fi
  done

  echo "MyManager: data repo not found. Set \$MYMANAGER_DATA, place mymanager-data/ next to the framework checkout, or symlink to ~/mymanager-data. See docs/PRIVACY.md." >&2
  return 1
}

# Run as a script too, for one-off invocations from skills:
#   data_dir="$(bash "$CLAUDE_PLUGIN_ROOT/lib/resolve_data_dir.sh")" || exit 1
if [ "${BASH_SOURCE[0]:-$0}" = "${0}" ]; then
  resolve_data_dir
fi
