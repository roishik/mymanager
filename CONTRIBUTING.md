# Contributing to MyManager

This is a personal-productivity tool. The framework is MIT-licensed and forks are encouraged. PRs to the framework itself are welcome with two strong norms:

## Don't include personal data

- No real project names from your tracked list
- No real KPI numbers, goals, or status log content
- No screenshots of your dashboard with personal entries
- The `.design-log/` directory is gitignored — keep it that way for your own use; **never** add files to it in a PR

If you want to share a workflow improvement or an example, use the placeholder data in `docs/examples/` or invent fresh placeholders.

## Keep the framework / data split intact

- All persistent state goes through `mymanager-data/`
- No skill should hardcode a project id or goal id
- No subagent prompt should reference a specific user, project, or KPI
- The `mymanager-planner` system prompt is the one exception (it references "the user" — see `subagents/mymanager-planner/AGENT.md`); keep that generic if you change it

## Skill changes

- One skill, one job. Don't bundle.
- Skill front matter (`allowed-tools`, `version`) should stay minimal — only what the skill actually uses
- If a skill needs to invoke another skill, do it via the Skill tool (e.g. `status-update` → `replan`)
- Schemas in `schema/` are the source of truth — update them with any data-shape changes

## Forking for your own use

See `docs/PRIVACY.md` for the safe-fork checklist. The TL;DR:

1. Delete or empty `.design-log/`
2. Update `plugin.json` (`author`, `homepage`, `repository.url`) and `LICENSE` copyright
3. Run your own `git init` for `mymanager-data/` against a **private** remote (`gh repo create … --private`) — see `docs/PRIVACY.md` for the pre-push hook that enforces this
4. The planner subagent prompt is already generic; nothing to rename there

## What I'm interested in PRs for

- Better dashboard rendering / additional panels
- Schema fields that genuinely improve KPI/milestone modeling for solo founders
- Time-estimation calibration logic
- Integrations: read-only signal from Stripe, GitHub issues, etc.
- Translation of skill prompts to other languages

## What I'm not interested in PRs for (in v1)

- LangGraph rewrite
- Adding Slack/Telegram/email surfaces
- Adding a real backend DB
- Multi-user features

These aren't bad ideas — they're just deferred per the design log. Open an issue first to discuss before doing the work.
