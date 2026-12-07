# agent-orchestrator

Portable backup of the personal development team for Codex and Claude Code. The live setup has **21 personal skills as physical twin folders**, six agent contracts rendered into each client's format, and a shared policy. Configuration belongs in the user directory and works across repositories.

## Twin layout

```text
~/.codex/skills/<skill>/          physical complete skill folder
~/.claude/skills/<skill>/         physical complete skill folder, same content
~/.agents/skills/<skill>          compatibility symlink → Codex copy
~/.agents/agent-definitions/     six canonical role contracts
~/.agents/POLICY.md              shared policy
~/.codex/AGENTS.md               symlink → shared policy
~/.claude/CLAUDE.md              symlink → shared policy
```

Either client copy can be edited. Reconciliation uses the previous successful hashes, propagates one changed version and refuses differing edits. It does not choose by modification time. This is an explicit maintenance command, not a watcher or an upstream updater. Removing one copy restores it from the remaining copy; skill removal is a separate deliberate operation.

The repo stores **one sanitized portable copy** of each skill under `home/agents/skills/`. Restore expands that copy into both physical client folders. `{{HOME}}` paths are expanded on the destination machine. Skill data, references, scripts and executable permissions travel with the skill. Nested symlinks, including a symlinked `SKILL.md`, are refused before export, restore or reconciliation writes; intentional top-level shared aliases and legacy per-skill links remain supported.

| Repository path | Local role |
|---|---|
| `home/agents/POLICY.md` | Shared rules linked into both clients |
| `home/agents/skills/` | Portable snapshot of the 21 personal skills |
| `home/agents/agent-definitions/` | Canonical role contracts with `{{SKILLS}}` references |
| `home/agents/dev-team/scripts/` | State, context/guard hooks, twin utility and its tests |
| `home/claude/hooks.json` | Reference copy of Claude's hooks block; never auto-merged |
| `scripts/sync.py` | Repository backup, restore, adapter generation and diagram commands |
| `diagram/index.html` | Generated interactive map; hover for instructions, click to pin |

Generated adapters in `~/.claude/agents/*.md` and `~/.codex/agents/*.toml` are rebuilt from the contracts rather than stored twice. Contract parity does not mean identical client permissions, tools, hook events or enforcement.

## Maintenance

Stop concurrent skill editors and other sync commands before reconciliation, backup or restore. Filesystem operations are backed up but are not a cross-directory atomic transaction; if interrupted, inspect the backups and local copies before retrying.

```bash
# Reconcile local edits first (no Git or remote writes).
python3 ~/.agents/dev-team/scripts/twin_skills.py check
python3 ~/.agents/dev-team/scripts/twin_skills.py apply
python3 ~/.agents/dev-team/scripts/twin_skills.py check

# From this repository:
python3 scripts/sync.py status   # compare reconciled local files with backup
python3 scripts/sync.py push     # local → repo, sanitize, scan, rebuild diagram
python3 scripts/sync.py pull     # repo → local, back up replacements, create twins, render
python3 scripts/sync.py render   # regenerate client adapters from local contracts
python3 scripts/sync.py diagram # regenerate the map from repo contents
```

`check` exits 0 for parity, 1 for drift and 2 for conflicting copies. `apply` refuses conflicts without mutation. Its hash manifest stays local at `~/.agents/dev-team/twin-skills.json`; backups are in `~/.agents-sync-backup/twin-<timestamp>/`.

`status` and `push` require reconciled local twins so a stale client cannot overwrite the backup. `push` is a local export command, **not a Git push**. Review the diff, then follow the personal commit/PR policy. Secrets are scanned across the whole changed export, including hooks, before writes. An empty personal-skill catalog refuses export. Repo-only entries are retained, so a partially populated machine cannot prune the backup. If local Claude settings are absent, the backed-up hooks remain unchanged.

`pull` is an explicit **repository-authoritative restore** of backed-up entries, with replacements saved in `~/.agents-sync-backup/restore-<timestamp>/`. It supports fresh machines, the legacy shared-folder layout, and existing twins. Divergent local skill copies block restore; reconcile or resolve them first. Identical existing copies may be replaced by the repository version. Local-only skill folders and non-skill configuration files are retained. A backed-up skill is replaced as a whole folder: local-only files inside that skill are removed from the active copy and remain recoverable in the folder backup. `.system`, Claude `synced`, plugin/runtime folders without personal skill metadata and unrelated settings are preserved. Symlinked configuration containers are refused; per-skill shared aliases are supported. Restore validates and stages every contract before writes, then regenerates adapters with replaced adapter files or symlinks saved in the same restore backup. Unrelated adapters are untouched. Standalone `render` also backs up replaced paths. Individual installs use a staged sibling and rename; the backup/recovery location is printed before writes, including when a later step fails. If a failure leaves a target absent, recover it from that backup before retrying. Restore never edits client settings or activates hook wiring.

For upstream updates, deliberately update the selected skill, inspect the diff and validate its behavior, reconcile twins, then export. Reconciliation itself does not fetch Matt Pocock or any other upstream source.

## Skills and routing

| Skill | Owns this part of the flow |
|---|---|
| `dev-team` | Explicit team invocation and Lead coordination |
| `implement` | Spec-first implementation and validation by the sole writer |
| `code-review` | Independent Standards, Spec and conditional Impact review modes |
| `review-loop` | Dispatch/repeat independent reviews before publication |
| `pr-followup` | Retrieve external feedback and coordinate correction rounds |
| `commit` | Authorized Conventional Commit and authorship rules |
| `create-pr` | Authorized PR preparation/publication |
| `ci-prepush-guardian` | Required checks and freshness before an authorized push |
| `api-and-interface-design` | Public API/module boundary design |
| `domain-modeling` | Domain terminology, entities and invariants |
| `security-audit` | Explicit security-focused audit |
| `frontend-design` | Frontend composition and visual design |
| `form-design` | Form behavior, fields and validation UX |
| `ui-ux-pro-max` | On-demand searchable UI/UX catalogs and design guidance |
| `record-product-demo` | Browser walkthrough capture and video export |
| `handoff` | Preserve task context for another session |
| `export-markdown-to-codex` | Export Markdown into Codex-readable context |
| `find-skills` | Discover additional capabilities when needed |
| `i-have-adhd` | User-invoked focus and task support |
| `skill-review` | Explicit metadata, references, trigger and overlap audit |
| `sync-orchestrator` | Local twin reconciliation and repository backup/restore |

Skills retain their own invocation metadata. For example, `ui-ux-pro-max` has Codex `allow_implicit_invocation: false` metadata but no corresponding `disable-model-invocation` frontmatter flag; discovery and invocation behavior can differ by client even with identical folders. These are available capabilities, not 21 instructions loaded into every run. `review-loop` coordinates the reviewers; `code-review` supplies their procedure. `pr-followup` handles external findings; it does not duplicate implementation. The engineering workflow uses spec-first and independent-review practices; this snapshot is a customized local setup, not a claim that all skills come from Matt Pocock.

## Invocation and agents

In Codex: `$dev-team Implement VOX-123 using its existing Linear criteria.` In Claude: `/dev-team Implement VOX-123 using its existing Linear criteria.` New sessions may be required after installing skills or agent adapters. The explicit skill is the entry point; the Lead remains the parent conversation.

| Role | Contract and ownership |
|---|---|
| Lead | Parent; scope, access, dispatch, evidence and status; never edits source code |
| Specs | `dev-team-specs`: clarify only unresolved criteria, dependencies and slices |
| Implementer | `dev-team-implementer`: one active source writer; tests and checks |
| Standards reviewer | `dev-team-review-standards`: conventions and correctness, read-only |
| Spec reviewer | `dev-team-review-spec`: acceptance criteria, read-only |
| Impact reviewer | `dev-team-review-impact`: conditional shared-state and regression analysis |
| Publisher | `dev-team-publisher`: checked commits, guarded push and PR operations |

Codex adapters use underscore role names; Claude uses hyphens. If a native role is unavailable, the Lead passes the full contract and skill paths to a supported generic subagent and discloses that fallback. Missing delegation is a blocker, not permission for the Lead to implement.

An existing Linear ticket supplies the initial scope and acceptance criteria. For an epic, inspect child tickets and dependencies, select the authorized next slice, and keep one implementation active; analyze and review independently in parallel. Do not recreate existing issues. Ask only for material ambiguity or actions outside authorization. A requested explicit spec/plan approval remains a gate; otherwise the current personal policy treats the user's scoped request as authorization and does not add a blanket approval ceremony.

After checks and independent reviews pass, current personal policy publishes through the Publisher: ticket if missing, conventional commit, guarded normal push and PR. Follow-up keeps ownership through CI and review feedback. Local-only instructions win. Merge, deploy, force-push and PR base changes require separate authorization. The user is the only author; no coauthor trailers or harness attribution.

## Hooks and public-backup boundary

`state.py` records run identity, checks and review evidence. `codex_hook.py` supplies run context and advisory guards. `followup_gate.py` blocks selected parent edit tools while follow-up is active. They do not make the operating system read-only or cover every possible write path.

The repository backs up Claude's `SessionStart`, `SubagentStart` and selected `PreToolUse` hook wiring. The current local Codex hook configuration uses its own role matcher and `apply_patch` event wiring, but **Codex `hooks.json` is not backed up by this repository**. Restore does not install it. Inspect and configure each client separately; identical skill content is not proof of hook enforcement parity.

Never store project profiles, runtime manifests/state, credentials, sessions, caches, or complete client settings in this public repository. Only Claude's hooks block is exported. No application repository agent configuration is installed or changed.

## Validation

```bash
python3 -m unittest discover -s tests -v
python3 home/agents/dev-team/scripts/test_twin_skills.py
python3 -m compileall -q scripts home/agents/dev-team/scripts tests
```

The CLI tests use isolated temporary homes and repositories for export, fresh/legacy/twin restore, conflicts, managed content, secret scanning and symlink guards. There is no configured repository lint/typecheck command or CI workflow; these local checks do not imply remote CI passed. Generated HTML can be validated statically; browser rendering requires a permitted browser surface.
