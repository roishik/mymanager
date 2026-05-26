#!/usr/bin/env bash
# pre-push hook for mymanager-data.
# Aborts the push unless the remote is a private GitHub repo.
#
# Install: cp scripts/pre-push-private-check.sh ../mymanager-data/.git/hooks/pre-push && chmod +x ../mymanager-data/.git/hooks/pre-push
#
# Requires: gh (https://cli.github.com), authenticated.
# If the remote isn't on github.com, the hook prints a warning and asks for explicit
# confirmation rather than blocking — you may be pushing to a self-hosted remote
# you've already vetted.

set -euo pipefail

remote_name="${1:-origin}"
remote_url="${2:-}"

# Resolve the URL if git didn't pass it (older git versions / direct invocation).
if [ -z "$remote_url" ]; then
  remote_url="$(git remote get-url "$remote_name" 2>/dev/null || echo '')"
fi

if [ -z "$remote_url" ]; then
  echo "pre-push: could not determine remote URL for '$remote_name'." >&2
  exit 1
fi

# Extract owner/repo from common URL forms:
#   https://github.com/<owner>/<repo>(.git)
#   git@github.com:<owner>/<repo>(.git)
case "$remote_url" in
  *github.com[/:]*)
    slug="${remote_url#*github.com[/:]}"
    slug="${slug%.git}"
    ;;
  *)
    echo "pre-push: remote is not github.com ('$remote_url')." >&2
    echo "          This hook only verifies GitHub repos. Confirm yourself that this remote is private." >&2
    printf "          Push anyway? [y/N] " >&2
    read -r reply </dev/tty || reply=""
    case "$reply" in
      [yY]|[yY][eE][sS]) exit 0 ;;
      *) echo "pre-push: aborted." >&2; exit 1 ;;
    esac
    ;;
esac

if ! command -v gh >/dev/null 2>&1; then
  echo "pre-push: 'gh' CLI not found. Install it (https://cli.github.com) so this hook can verify privacy." >&2
  exit 1
fi

is_private="$(gh repo view "$slug" --json isPrivate -q .isPrivate 2>/dev/null || echo '')"

case "$is_private" in
  true)
    exit 0
    ;;
  false)
    echo "pre-push: '$slug' is PUBLIC on GitHub. Refusing to push the data repo to a public remote." >&2
    echo "         Fix: gh repo edit '$slug' --visibility private --accept-visibility-change-consequences" >&2
    exit 1
    ;;
  *)
    echo "pre-push: could not verify privacy of '$slug' (gh returned no answer)." >&2
    echo "         Make sure 'gh auth status' is OK and the repo exists, then retry." >&2
    exit 1
    ;;
esac
