# AGENTS.md

## Roles

- **Claude** — plans and decides.
- **ChatGPT** — writes prompts from those plans.
- **Codex, opencode, Antigravity, GitHub Copilot** — execute.
- **Jules** — audits from GitHub.
- **Git and GitHub** — version control.

## Rules

1. Read `AGENTS.md` and `docs/MEMORY.md` before any task.
2. Do only what the task asks. No extra files without permission.
3. No application code until 22 December 2026.
4. Use relevant skills in `.agents/skills/` and name them in your summary. If none apply or none are installed, say so.
5. Never commit secrets or license signing keys.
6. After each task, update docs/MEMORY.md, add any decision to docs/DECISIONS.md, add notable changes to CHANGELOG.md, and update any other existing .md file the task made outdated. List the files you updated, then commit and push.
