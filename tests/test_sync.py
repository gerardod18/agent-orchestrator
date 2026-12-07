import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]

class SyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.home = self.base / 'user'
        self.home.mkdir()
        (self.home / '.claude').mkdir()
        (self.home / '.claude/settings.json').write_text('{}')
        self.repo = self.base / 'repo'
        shutil.copytree(SOURCE / 'scripts', self.repo / 'scripts')
        shutil.copytree(SOURCE / 'diagram', self.repo / 'diagram')
        helpers = self.repo / 'home/agents/dev-team/scripts'
        helpers.mkdir(parents=True)
        shutil.copy2(SOURCE / 'home/agents/dev-team/scripts/twin_skills.py', helpers)
        local_helpers = self.home / '.agents/dev-team/scripts'
        shutil.copytree(helpers, local_helpers)
        (self.home / '.agents/POLICY.md').write_text('Personal rules')
    def run_sync(self, command, code=0):
        result = subprocess.run([sys.executable, str(self.repo / 'scripts/sync.py'), command],
                                env={**os.environ, 'HOME': str(self.home)}, text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result
    def skill(self, root, name='demo', content='Original'):
        path = root / name
        path.mkdir(parents=True, exist_ok=True)
        (path / 'SKILL.md').write_text('---\nname: '+name+'\ndescription: Demo\n---\n'+content)
        return path
    def twins(self):
        cx = self.skill(self.home / '.codex/skills')
        cl = self.skill(self.home / '.claude/skills')
        shared = self.home / '.agents/skills/demo'
        shared.parent.mkdir(parents=True)
        shared.symlink_to(cx)
        return cx, cl, shared
    def test_export_alias_contents_and_exclude_managed(self):
        cx, cl, _ = self.twins()
        for root in (cx, cl):
            (root / 'run.sh').write_text('#!/bin/sh\nexit 0\n')
            (root / 'run.sh').chmod(0o755)
        self.skill(self.home / '.codex/skills/.system', 'managed')
        self.skill(self.home / '.claude/skills', 'synced')
        self.run_sync('push')
        exported = self.repo / 'home/agents/skills/demo'
        self.assertEqual((exported / 'SKILL.md').read_bytes(), (cx / 'SKILL.md').read_bytes())
        self.assertEqual((exported / 'run.sh').stat().st_mode & 0o111, 0o111)
        self.assertFalse((self.repo / 'home/agents/skills/.system').exists())
        self.assertFalse((self.repo / 'home/agents/skills/synced').exists())

    def test_restore_fresh_legacy_and_twins(self):
        for layout in ('fresh', 'legacy', 'twins'):
            with self.subTest(layout=layout):
                for name in ('.agents/skills', '.claude/skills', '.codex/skills'):
                    path = self.home / name
                    if path.exists():
                        shutil.rmtree(path)
                old = None
                if layout == 'legacy':
                    old = self.skill(self.home / '.agents/skills')
                    (self.home / '.claude/skills').mkdir(parents=True)
                    (self.home / '.claude/skills/demo').symlink_to(old)
                elif layout == 'twins':
                    old, _, _ = self.twins()
                self.skill(self.repo / 'home/agents/skills', content='Restored {{HOME}}')
                managed = self.skill(self.home / '.codex/skills/.system', 'managed')
                unrelated = self.skill(self.home / '.claude/skills', 'extra')
                self.run_sync('pull')
                cx = self.home / '.codex/skills/demo'
                cl = self.home / '.claude/skills/demo'
                shared = self.home / '.agents/skills/demo'
                self.assertFalse(cx.is_symlink())
                self.assertFalse(cl.is_symlink())
                self.assertEqual(shared.resolve(), cx.resolve())
                self.assertIn('Restored '+str(self.home), (cx / 'SKILL.md').read_text())
                self.assertEqual((cx / 'SKILL.md').read_bytes(), (cl / 'SKILL.md').read_bytes())
                self.assertIn('Original', (managed / 'SKILL.md').read_text())
                self.assertTrue((unrelated / 'SKILL.md').exists())
                if old:
                    saved = list((self.home / '.agents-sync-backup').glob('restore-*/**/demo/SKILL.md'))
                    self.assertTrue(any('Original' in p.read_text() for p in saved))

    def test_divergent_copies_refuse_export_and_restore_without_writes(self):
        cx, cl, _ = self.twins()
        self.skill(self.repo / 'home/agents/skills', content='Repository')
        (cl / 'SKILL.md').write_text('Claude edited')
        for command in ('push', 'pull'):
            result = self.run_sync(command, 1)
            self.assertIn('skill', result.stderr.lower())
            self.assertEqual((cl / 'SKILL.md').read_text(), 'Claude edited')
            self.assertIn('Original', (cx / 'SKILL.md').read_text())
            self.assertIn('Repository', (self.repo / 'home/agents/skills/demo/SKILL.md').read_text())
        self.assertFalse((self.home / '.agents-sync-backup').exists())

    def test_secret_scan_checks_hooks_before_export_writes(self):
        self.twins()
        hook = 'ghp_' + 'a' * 36
        (self.home / '.claude/settings.json').write_text('{"hooks":{"secret":"'+hook+'"}}')
        result = self.run_sync('push', 1)
        self.assertIn('looks like it contains a secret', result.stderr)
        self.assertFalse((self.repo / 'home/agents/skills').exists())
        self.assertFalse((self.repo / 'home/claude/hooks.json').exists())

    def test_symlinked_skill_container_refuses_without_mutation(self):
        external = self.home / 'external'
        self.skill(external)
        (self.home / '.codex').mkdir()
        (self.home / '.codex/skills').symlink_to(external)
        self.skill(self.repo / 'home/agents/skills', content='Replacement')
        result = self.run_sync('pull', 1)
        self.assertIn('symlink', result.stderr.lower())
        self.assertIn('Original', (external / 'demo/SKILL.md').read_text())
        self.assertFalse((self.home / '.agents-sync-backup').exists())

    def test_empty_export_refuses_and_partial_export_preserves_backup(self):
        saved = self.skill(self.repo / 'home/agents/skills', 'saved')
        hooks = self.repo / 'home/claude/hooks.json'
        hooks.parent.mkdir(parents=True)
        hooks.write_text('{"SessionStart": []}')
        (self.home / '.claude/settings.json').unlink()
        result = self.run_sync('push', 1)
        self.assertIn('zero personal skills', result.stderr)
        self.twins()
        self.run_sync('push')
        self.assertTrue((saved / 'SKILL.md').exists())
        self.assertEqual(hooks.read_text(), '{"SessionStart": []}')

    def test_nested_skill_links_refused_without_mutation(self):
        cx, cl, _ = self.twins()
        incoming = self.skill(self.repo / 'home/agents/skills', content='Repository')
        external = self.home / 'outside'
        external.mkdir()
        (external / 'data').write_text('Keep')
        for entry in ('linked-file', 'linked-dir', 'SKILL.md'):
            with self.subTest(entry=entry):
                for root in (cx, cl, incoming):
                    link = root / entry
                    if link.exists():
                        link.unlink()
                    link.symlink_to(external if entry == 'linked-dir' else external / 'data')
                for command in ('push', 'pull'):
                    result = self.run_sync(command, 1)
                    self.assertIn('Nested symlink', result.stderr)
                helper = self.repo / 'home/agents/dev-team/scripts/twin_skills.py'
                result = subprocess.run([sys.executable, str(helper), 'apply', '--home', str(self.home)], text=True, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Nested symlink', result.stderr)
                self.assertFalse((self.home / '.agents-sync-backup').exists())
                for root in (cx, cl, incoming):
                    (root / entry).unlink()
                    if entry == 'SKILL.md':
                        (root / entry).write_text('Restored fixture')
        self.assertEqual((external / 'data').read_text(), 'Keep')

    def test_restore_backs_up_adapters_without_following_output_links(self):
        self.skill(self.repo / 'home/agents/skills')
        definitions = self.repo / 'home/agents/agent-definitions'
        definitions.mkdir()
        (definitions / 'demo.md').write_text('---\nname: demo\ndescription: Demo agent\n---\nNew contract')
        outside = self.home / 'outside.txt'
        outside.write_text('External custom content')
        for dirname, filename in (('.claude/agents', 'demo.md'), ('.codex/agents', 'demo.toml')):
            directory = self.home / dirname
            directory.mkdir(parents=True)
            (directory / filename).symlink_to(outside)
            (directory / 'unrelated.txt').write_text('Untouched')
        self.run_sync('pull')
        self.assertEqual(outside.read_text(), 'External custom content')
        self.assertFalse((self.home / '.claude/agents/demo.md').is_symlink())
        self.assertIn('New contract', (self.home / '.codex/agents/demo.toml').read_text())
        backups = list((self.home / '.agents-sync-backup').glob('restore-*'))
        self.assertTrue((backups[0] / '.claude/agents/demo.md').is_symlink())
        self.assertEqual((self.home / '.claude/agents/unrelated.txt').read_text(), 'Untouched')

    def test_invalid_contract_refuses_before_replacing_live_skills(self):
        cx, _, _ = self.twins()
        self.skill(self.repo / 'home/agents/skills', content='Replacement')
        definitions = self.repo / 'home/agents/agent-definitions'
        definitions.mkdir()
        (definitions / 'bad.md').write_text('Invalid contract')
        self.run_sync('pull', 1)
        self.assertIn('Original', (cx / 'SKILL.md').read_text())
        self.assertFalse((self.home / '.agents-sync-backup').exists())

    def test_restore_replaces_whole_skill_and_preserves_local_files_in_backup(self):
        cx, cl, _ = self.twins()
        for root in (cx, cl):
            (root / 'local-notes.txt').write_text('Local addition')
        self.skill(self.repo / 'home/agents/skills', content='Replacement')
        self.run_sync('pull')
        self.assertFalse((cx / 'local-notes.txt').exists())
        saved = list((self.home / '.agents-sync-backup').glob('restore-*/.codex/skills/demo/local-notes.txt'))
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0].read_text(), 'Local addition')

    def test_failed_restore_reports_backup_and_never_exposes_partial_skill(self):
        cx, cl, _ = self.twins()
        self.skill(self.repo / 'home/agents/skills', content='Replacement')
        runner = '''import importlib.util, os
from pathlib import Path
spec = importlib.util.spec_from_file_location('sync', %r)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
original = os.replace
def fail_second_skill(source, target):
    if Path(target) == m.HOME / '.claude/skills/demo':
        raise OSError('injected rename failure')
    return original(source, target)
os.replace = fail_second_skill
m.pull()
''' % str(self.repo / 'scripts/sync.py')
        result = subprocess.run([sys.executable, '-c', runner], env={**os.environ, 'HOME': str(self.home)}, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('injected rename failure', result.stderr)
        self.assertIn('Restore backup/recovery location:', result.stdout)
        backup = Path(result.stdout.strip().split('location: ')[1])
        self.assertIn('Original', (backup / '.codex/skills/demo/SKILL.md').read_text())
        self.assertIn('Original', (backup / '.claude/skills/demo/SKILL.md').read_text())
        self.assertIn('Replacement', (cx / 'SKILL.md').read_text())
        self.assertFalse(cl.exists())
        self.assertEqual(list(cl.parent.glob('.orchestrator-stage-*')), [])

    def test_nested_repo_link_refuses_restore_before_backups(self):
        cx, _, _ = self.twins()
        incoming = self.skill(self.repo / 'home/agents/skills', content='Replacement')
        (incoming / 'linked').symlink_to(cx / 'SKILL.md')
        result = self.run_sync('pull', 1)
        self.assertIn('Nested symlink', result.stderr)
        self.assertIn('Original', (cx / 'SKILL.md').read_text())
        self.assertFalse((self.home / '.agents-sync-backup').exists())

    def test_standalone_render_backs_up_existing_adapter(self):
        contracts = self.home / '.agents/agent-definitions'
        contracts.mkdir()
        (contracts / 'demo.md').write_text('---\nname: demo\ndescription: Demo\n---\nRendered')
        target = self.home / '.claude/agents/demo.md'
        target.parent.mkdir(parents=True)
        target.write_text('Custom original')
        self.run_sync('render')
        self.assertIn('Rendered', target.read_text())
        saved = list((self.home / '.agents-sync-backup').glob('render-*/.claude/agents/demo.md'))
        self.assertEqual(saved[0].read_text(), 'Custom original')
