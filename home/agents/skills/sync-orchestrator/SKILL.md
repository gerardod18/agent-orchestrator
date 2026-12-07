---
name: sync-orchestrator
description: Reconcile the agent-orchestrator repo with the local agent folders (~/.agents skills, agent definitions, policy, hooks; ~/.claude and ~/.codex adapters). Use when the user asks to sync, back up, save, restore, or reconcile the orchestrator config, or after editing skills or agents.
---

# Sync orchestrator

The GitHub repo `gerardod18/agent-orchestrator` (local clone: `~/Documents/Github/agent-orchestrator`) keeps a sanitized copy of the user's agent configuration. `scripts/sync.py` reconciles it with the local folders. Personal skills are physical twin copies in `~/.codex/skills/` and `~/.claude/skills/`. `~/.agents/skills/<name>` aliases the Codex copy so existing agent references remain valid. The repo is a sanitized backup, not an instruction to replace the local twin layout.

## Local twin parity

For a local sync, rollback to replicated folders, or after editing a skill:

1. Run `python3 ~/.agents/dev-team/scripts/twin_skills.py check`.
2. Run `python3 ~/.agents/dev-team/scripts/twin_skills.py apply` to reconcile complete skill folders. It backs up replacements, preserves metadata and scripts, and maintains physical copies in both client folders.
3. A single changed copy is propagated using the last successful snapshot. If different edits exist on both sides, stop, compare them, and ask which content to retain; never select a winner by modification time.
4. Run `check` again. Report count, parity, and backup location. Preserve `.system`, Claude `synced`, plugins, and runtime-managed folders.

Either client copy can be edited. Reconcile after edits; this is an explicit command, not a background watcher. Do not replace either client skill directory with symlinks. Keep client-specific agent formats, tools and settings distinct; validate equivalent contracts instead of copying TOML over Markdown. A local-only request does not authorize GitHub publication.

## Repository backup or restore

Use this section only when repository backup/restore is requested. Before external access, verify available GitHub access. Local reconciliation and repository restore are different operations. Stop other skill editors before either operation. `sync.py pull` deliberately restores repository content for each backed-up skill, with recoverable backups; it refuses divergent local copies. It preserves local-only skill folders and managed directories. A backed-up skill is replaced as a whole folder; local-only files inside it move into the recoverable folder backup. Contracts are validated before writes; replaced generated adapters are also backed up without following output symlinks. The backup/recovery location prints before writes, so a failed restore can be recovered before retrying. Review `status` and the intended direction first.


1. `git -C ~/Documents/Github/agent-orchestrator pull --ff-only` (clone it first if missing: `gh repo clone gerardod18/agent-orchestrator ~/Documents/Github/agent-orchestrator`).
2. `python3 ~/Documents/Github/agent-orchestrator/scripts/sync.py status`: lists `changed`, `local-only`, `repo-only` files. Status and export refuse local twin drift; run local reconciliation first. Repo paths hold one portable copy of each skill, not a second pair of duplicates. Export refuses zero personal skills and preserves repo-only entries; absent local Claude settings do not erase backed-up hooks. Nested skill symlinks, including a symlinked SKILL.md, are refused by export, restore and local reconciliation. Top-level shared aliases and legacy skill links remain supported.
3. Decide the direction from the user's words:
   - **Save / back up / after edits** → `sync.py push` (local → repo, paths stored as `{{HOME}}`, secret scan, diagram rebuilt). Then follow the user's current publication policy through `commit`, `ci-prepush-guardian` and `create-pr`. Use the authorized branch/PR workflow; this skill does not grant direct-main pushes or merges.
   - **Restore / pull on a new machine** → `sync.py pull` (repo → local; replaced content is backed up to `~/.agents-sync-backup/restore-<timestamp>/`; writes physical Codex and Claude skill folders, shared aliases, reconciles the manifest, and regenerates both agent adapters).
   - **Conflict** (same file `changed` and edited on both sides): show the diff, ask which side wins. Never overwrite silently.
4. Run `python3 ~/.agents/dev-team/scripts/twin_skills.py apply` and then `check` after any skill restore/update. After any pull or edit of `agent-definitions/`, run `sync.py render` so `~/.claude/agents` and `~/.codex/agents` match.
5. Report: files pushed/pulled, commit SHA, and anything skipped.

## Rules

- The repo is **public**. Never copy `dev-team/profiles/` (project-specific), `settings.json` (only its `hooks` block is synced), auth files, session data, or anything the secret scan flags. If the scan refuses a file, report it; do not bypass.
- The repository backs up only the Claude hooks block. Codex `hooks.json` remains local; shared hook scripts do not imply identical runtime enforcement.
- Hooks are not auto-merged on pull: show `home/claude/hooks.json` and ask before editing `~/.claude/settings.json`.
- Do not edit generated adapters by hand; edit `agent-definitions/` and render.
- After `push`, `diagram/index.html` is rebuilt from the live files. Offer to republish the artifact if the user keeps one.
