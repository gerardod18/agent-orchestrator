#!/usr/bin/env python3
"""Reconcile this repo with the local agent folders (~/.agents, ~/.claude, ~/.codex).

  sync.py status             what differs (local vs repo)
  sync.py push               local -> repo/home (sanitized), then rebuild the diagram
  sync.py pull               repo/home -> physical twins (backs up replacements), then render adapters
  sync.py render             regenerate ~/.claude/agents/*.md and ~/.codex/agents/*.toml from agent-definitions
  sync.py diagram            rebuild diagram/index.html from the repo copy

Repo layout (home/ mirrors ~):
  home/agents/{POLICY.md,skills,agent-definitions,dev-team/scripts}   <- ~/.agents
  home/claude/hooks.json                                              <- hooks block of ~/.claude/settings.json

Paths are stored as {{HOME}} so the repo has no machine-specific or user-specific text.
Never synced (public repo): dev-team/profiles (project-specific), caches, state, settings.json secrets.
"""
import importlib.util, json, os, re, shutil, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

HOME = Path.home()
REPO = Path(__file__).resolve().parent.parent
H = REPO / "home"
MAP = [  # (local, repo) directory/file pairs under home/
    (HOME / ".agents/POLICY.md", H / "agents/POLICY.md"),
    (HOME / ".codex/skills", H / "agents/skills"),
    (HOME / ".agents/agent-definitions", H / "agents/agent-definitions"),
    (HOME / ".agents/dev-team/scripts", H / "agents/dev-team/scripts"),
]
SKIP = {"__pycache__", ".DS_Store", ".git", "node_modules"}
TEXT = {".md", ".yaml", ".yml", ".json", ".py", ".cjs", ".js", ".txt", ".toml", ".html", ".css"}
SECRET = re.compile(r"(sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY|lin_api_[A-Za-z0-9]{20,})")


def twins_module():
    path = H / "agents/dev-team/scripts/twin_skills.py"
    spec = importlib.util.spec_from_file_location("twin_skills", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def files(root):
    if root.is_file():
        yield root, Path(root.name)
        return
    if root in (HOME / ".codex/skills", H / "agents/skills"):
        # Enumerate explicit personal skill roots, not the shared alias directory.
        for name, skill in sorted(twins_module().catalog(root).items()):
            for p, rel in files(skill):
                yield p, Path(name) / rel
        return
    for p in sorted(root.rglob("*")):
        if p.is_file() and not (set(p.relative_to(root).parts) & SKIP) and not p.is_symlink():
            yield p, p.relative_to(root)


def validate_local_roots():
    for relative in (".agents", ".codex", ".claude", ".agents/skills", ".codex/skills", ".claude/skills",
                     ".agents/agent-definitions", ".agents/dev-team", ".agents/dev-team/scripts",
                     ".codex/agents", ".claude/agents"):
        path = HOME / relative
        if path.is_symlink():
            raise SystemExit(f"Unsupported symlink container: {path}")


def require_parity():
    validate_local_roots()
    result, code = twins_module().reconcile(HOME)
    if code:
        raise SystemExit("Local skill twins are not in sync; run twin_skills.py apply first: " + json.dumps(result))


def enc(b, p):  # local -> repo
    if p.suffix in TEXT:
        return b.replace(str(HOME).encode(), b"{{HOME}}")
    return b


def dec(b, p):  # repo -> local
    if p.suffix in TEXT:
        return b.replace(b"{{HOME}}", str(HOME).encode())
    return b


def plan():
    """yield (kind, local_path, repo_path) where kind in same|changed|local-only|repo-only"""
    for loc, rep in MAP:
        l = dict((str(r), p) for p, r in files(loc)) if loc.exists() else {}
        r = dict((str(x), p) for p, x in files(rep)) if rep.exists() else {}
        is_file_pair = loc.name == "POLICY.md"
        base_l = loc.parent if is_file_pair else loc
        base_r = rep.parent if is_file_pair else rep
        for k in sorted(set(l) | set(r)):
            lp = l.get(k); rp = r.get(k)
            if lp and rp:
                same = (enc(lp.read_bytes(), lp) == rp.read_bytes()
                        and lp.stat().st_mode & 0o111 == rp.stat().st_mode & 0o111)
                yield ("same" if same else "changed", lp, rp)
            elif lp:
                yield ("local-only", lp, base_r / k)
            else:
                yield ("repo-only", base_l / k, rp)
    # hooks block
    hl = settings_hooks()
    hr = H / "claude/hooks.json"
    cur = json.loads(hr.read_text()) if hr.exists() else None
    yield ("same" if cur == hl else "changed", HOME / ".claude/settings.json", hr)


def settings_hooks():
    path = HOME / ".claude/settings.json"
    s = json.loads(path.read_text()) if path.exists() else {}
    return json.loads(json.dumps(s.get("hooks", {})).replace(str(HOME), "{{HOME}}"))


def status():
    require_parity()
    n = 0
    for kind, l, r in plan():
        if kind != "same":
            n += 1
            print(f"{kind:11} {r.relative_to(REPO)}")
    print("in sync" if not n else f"{n} difference(s)")
    return n


def push():
    require_parity()
    changes = list(plan())
    payloads = {}
    # Validate the whole export, including hooks, before changing the backup.
    for kind, local, target in changes:
        if target == H / "claude/hooks.json":
            data = (json.dumps(settings_hooks(), indent=2) + "\n").encode()
        elif kind in ("changed", "local-only"):
            data = enc(local.read_bytes(), local)
        else:
            continue
        if SECRET.search(data.decode("utf-8", "ignore")):
            raise SystemExit(f"refusing to copy {local}: looks like it contains a secret")
        payloads[target] = data
    for kind, local, target in changes:
        if target in payloads:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(payloads[target])
            if target != H / "claude/hooks.json":
                shutil.copymode(local, target)
        elif kind == "repo-only":
            target.unlink()
            print("removed from repo:", target.relative_to(REPO))
    diagram()
    print("push done; review with `git status` then commit")


def backup_path(path, backup):
    if path.exists() or path.is_symlink():
        saved = backup / path.relative_to(HOME)
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(saved))


def pull():
    validate_local_roots()
    twin = twins_module()
    roots = [HOME / ".agents/skills", HOME / ".codex/skills", HOME / ".claude/skills"]
    catalogs = [twin.catalog(root) for root in roots]
    # Restore is explicit, but unresolved local versions must never select a winner.
    for name in sorted(set().union(*(set(c) for c in catalogs))):
        versions = {twin.digest(c[name]) for c in catalogs if name in c}
        if len(versions) > 1:
            raise SystemExit(f"Conflicting local skill copies: {name}; reconcile before restore")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = HOME / ".agents-sync-backup" / ("restore-" + stamp)
    changes = list(plan())
    with tempfile.TemporaryDirectory(prefix="orchestrator-restore-") as temp:
        staged = Path(temp)
        skills = twin.catalog(H / "agents/skills")
        # Decode complete skill folders before moving any live content.
        for name, source in skills.items():
            for file, relative in files(source):
                target = staged / name / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(dec(file.read_bytes(), file))
                shutil.copymode(file, target)
        for name in skills:
            for root in roots:
                backup_path(root / name, backup)
            for root in roots[1:]:
                root.mkdir(parents=True, exist_ok=True)
                shutil.copytree(staged / name, root / name)
            roots[0].mkdir(parents=True, exist_ok=True)
            (roots[0] / name).symlink_to(roots[1] / name, target_is_directory=True)
        for kind, local, source in changes:
            if source == H / "claude/hooks.json" or H / "agents/skills" in source.parents:
                continue
            if kind in ("changed", "repo-only"):
                data = dec(source.read_bytes(), source)
                backup_path(local, backup)
                local.parent.mkdir(parents=True, exist_ok=True)
                local.write_bytes(data)
                shutil.copymode(source, local)
            # A restore does not delete unrelated local-only files.
    result, code = twin.reconcile(HOME, apply=True)
    if code:
        raise SystemExit(json.dumps(result))
    link_policy()
    render()
    print(f"pull done; replaced content backed up in {backup}; hooks require manual merge")


def link_policy():
    for target in (HOME / ".claude/CLAUDE.md", HOME / ".codex/AGENTS.md"):
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() and not target.is_symlink():
            target.symlink_to(HOME / ".agents/POLICY.md")


def front(text):
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        return {}, text
    fm, body = {}, m.group(2)
    key = None
    for line in m.group(1).split("\n"):
        if re.match(r"^[A-Za-z-]+:", line):
            key, _, v = line.partition(":")
            fm[key] = v.strip()
        elif line.startswith("- ") and key:
            fm.setdefault(key + "_list", []).append(line[2:].strip())
        elif key and line.strip():
            fm[key] = (fm[key] + " " + line.strip()).strip()
    return fm, body


def render():
    sk = str(HOME / ".agents/skills")
    ca, cx = HOME / ".claude/agents", HOME / ".codex/agents"
    ca.mkdir(parents=True, exist_ok=True); cx.mkdir(parents=True, exist_ok=True)
    for src in sorted((HOME / ".agents/agent-definitions").glob("*.md")):
        text = src.read_text().replace("{{SKILLS}}", sk)
        (ca / src.name).write_text(text)
        fm, body = front(text)
        out = ["# Generated from a canonical contract; edit the source, then render again.",
               f'name = {json.dumps(fm["name"].replace("-", "_"))}',
               f'description = {json.dumps(fm["description"])}',
               f"developer_instructions = {json.dumps(body)}"]
        for s in fm.get("skills_list", []):
            out += ["", "[[skills.config]]", f'path = "{sk}/{s}/SKILL.md"', "enabled = true"]
        (cx / (src.stem + ".toml")).write_text("\n".join(out) + "\n")
    print("rendered adapters for", len(list((HOME / ".agents/agent-definitions").glob("*.md"))), "agents")


def diagram():
    sys.path.insert(0, str(REPO / "scripts"))
    import build_diagram
    build_diagram.build(REPO)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"status": status, "push": push, "pull": pull, "render": render, "diagram": diagram}.get(cmd, lambda: sys.exit(__doc__))()
