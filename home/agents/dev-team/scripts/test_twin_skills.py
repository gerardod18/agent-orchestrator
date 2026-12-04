import importlib.util
from pathlib import Path
import tempfile
import unittest
spec = importlib.util.spec_from_file_location('twins', str(Path(__file__).with_name('twin_skills.py')))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class TwinsTest(unittest.TestCase):
    def test_migration_updates_conflicts_and_managed_exclusions(self):
        with tempfile.TemporaryDirectory() as td:
            h=Path(td)
            shared=h/'.agents/skills/demo';shared.mkdir(parents=True)
            (shared/'SKILL.md').write_text('---\nname: demo\ndescription: Example\n---\nOriginal')
            (shared/'run.sh').write_text('#!/bin/sh\nexit 0\n');(shared/'run.sh').chmod(0o755)
            cl=h/'.claude/skills';cl.mkdir(parents=True);(cl/'demo').symlink_to(shared)
            sys=h/'.codex/skills/.system/managed';sys.mkdir(parents=True);(sys/'SKILL.md').write_text('Managed')
            result,rc=m.reconcile(h,True);self.assertEqual(rc,0)
            cx=h/'.codex/skills/demo';rep=cl/'demo'
            self.assertFalse(cx.is_symlink());self.assertFalse(rep.is_symlink())
            self.assertEqual(shared.resolve(),cx.resolve())
            self.assertEqual((rep/'run.sh').stat().st_mode & 0o111,0o111)
            self.assertTrue((Path(result['backup'])/'.agents/skills/demo/SKILL.md').exists())
            self.assertEqual(m.reconcile(h)[1],0)
            (rep/'SKILL.md').write_text('Claude edited')
            self.assertEqual(m.reconcile(h,True)[1],0)
            self.assertEqual((cx/'SKILL.md').read_text(),'Claude edited')
            (cx/'SKILL.md').write_text('Codex edited')
            self.assertEqual(m.reconcile(h,True)[1],0)
            self.assertEqual((rep/'SKILL.md').read_text(),'Codex edited')
            (cx/'SKILL.md').write_text('conflict A');(rep/'SKILL.md').write_text('conflict B')
            self.assertEqual(m.reconcile(h,True)[1],2)
            self.assertEqual((rep/'SKILL.md').read_text(),'conflict B')
            self.assertEqual((sys/'SKILL.md').read_text(),'Managed')

if __name__=='__main__':unittest.main()
