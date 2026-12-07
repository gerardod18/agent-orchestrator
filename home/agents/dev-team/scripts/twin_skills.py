#!/usr/bin/env python3
"""Check or reconcile physical Codex/Claude skill copies, preserving shared aliases."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
from datetime import datetime, timezone

SKIP = {'.DS_Store', '__pycache__', '.git', 'node_modules'}


def catalog(root):
    if not root.exists():
        return {}
    result = {}
    for p in root.iterdir():
        if p.name.startswith('.') or p.name == 'synced':
            continue
        marker = p / 'SKILL.md'
        if marker.is_file() or marker.is_symlink():
            validate_bundle(p)
            result[p.name] = p
    return result


def validate_bundle(root):
    # Top-level aliases are supported; links inside a bundle are not portable.
    for path in root.rglob('*'):
        if path.is_symlink():
            raise ValueError(f'Nested symlink in skill bundle: {path}')


def digest(root):
    validate_bundle(root)
    entries = []
    for p in sorted(root.rglob('*')):
        rel = p.relative_to(root)
        if set(rel.parts) & SKIP or not p.is_file():
            continue
        entries.append((str(rel), p.stat().st_mode & 0o111, hashlib.sha256(p.read_bytes()).hexdigest()))
    return hashlib.sha256(json.dumps(entries).encode()).hexdigest()


def reconcile(home, apply=False):
    roots = [home / '.agents/skills', home / '.codex/skills', home / '.claude/skills']
    manifest = home / '.agents/dev-team/twin-skills.json'
    previous = json.loads(manifest.read_text())['skills'] if manifest.exists() else {}
    catalogs = [catalog(r) for r in roots]
    names = sorted(set().union(*(set(c) for c in catalogs)))
    plans, errors = [], []
    for name in names:
        candidates = [c[name] for c in catalogs if name in c]
        versions = {str(p): digest(p) for p in candidates}
        changed = set(versions.values()) - ({previous[name]} if name in previous else set())
        if len(set(versions.values())) == 1:
            chosen = candidates[0]
        elif name in previous and len(changed) == 1:
            chosen = next(p for p in candidates if versions[str(p)] in changed)
        else:
            errors.append({'skill': name, 'conflicting_paths': versions})
            continue
        expected = versions[str(chosen)]
        cx, cl, shared = roots[1] / name, roots[2] / name, roots[0] / name
        healthy = (cx.is_dir() and not cx.is_symlink() and cl.is_dir() and not cl.is_symlink()
                   and digest(cx) == expected and digest(cl) == expected
                   and shared.is_symlink() and shared.resolve() == cx.resolve())
        plans.append((name, chosen, expected, healthy, versions))
    if errors:
        return {'status': 'conflict', 'conflicts': errors}, 2
    changes = [x for x in plans if not x[3]]
    if not apply:
        return {'status': 'drift' if changes else 'in_sync', 'skills': len(names),
                'changes': [x[0] for x in changes]}, 1 if changes else 0
    backup = home / '.agents-sync-backup' / ('twin-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    for name, source, expected, healthy, versions in changes:
        # Copy before moving paths: source may itself be a link to a destination.
        with tempfile.TemporaryDirectory(prefix='twin-skills-') as stage:
            staged = Path(stage) / name
            shutil.copytree(source, staged, symlinks=False, ignore=shutil.ignore_patterns(*SKIP))
            if digest(staged) != expected:
                raise RuntimeError(f'Source changed while staging: {name}')
            for old_path, old_hash in versions.items():
                if digest(Path(old_path)) != old_hash:
                    raise RuntimeError(f'Concurrent edit detected: {old_path}')
            # All old content is moved into a recoverable backup, never deleted.
            for root in roots:
                target = root / name
                if target.exists() or target.is_symlink():
                    saved = backup / target.relative_to(home)
                    saved.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(target), str(saved))
            for root in roots[1:]:
                root.mkdir(parents=True, exist_ok=True)
                shutil.copytree(staged, root / name)
            roots[0].mkdir(parents=True, exist_ok=True)
            (roots[0] / name).symlink_to(roots[1] / name, target_is_directory=True)
    hashes = {}
    for name in names:
        cx, cl = roots[1] / name, roots[2] / name
        if cx.is_symlink() or cl.is_symlink() or digest(cx) != digest(cl):
            raise RuntimeError(f'Parity verification failed: {name}')
        hashes[name] = digest(cx)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    temp = manifest.with_suffix('.tmp')
    temp.write_text(json.dumps({'version': 1, 'skills': hashes}, indent=2) + '\n')
    os.replace(temp, manifest)
    return {'status': 'in_sync', 'skills': len(names), 'updated': [x[0] for x in changes],
            'backup': str(backup) if changes else None}, 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['check', 'apply'])
    parser.add_argument('--home', type=Path, default=Path.home())
    args = parser.parse_args()
    result, status = reconcile(args.home, args.command == 'apply')
    print(json.dumps(result, indent=2))
    return status


if __name__ == '__main__':
    raise SystemExit(main())
