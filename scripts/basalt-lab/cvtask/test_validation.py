"""Phase 4A isolation and failure checks. No external server or model required."""
from pathlib import Path
import hashlib
import os
import subprocess
import tempfile
import unittest

from scope import changes

HERE = Path(__file__).resolve().parent


class Validation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.work = self.root / 'work'
        self.work.mkdir()
        (self.work / 't').write_text('#!/bin/sh\nexit 91\n')
        (self.work / 't').chmod(0o700)
        (self.root / 'private').touch()

    def sandbox(self, cmd, **env):
        return subprocess.run(['bash', '-uc', '''
            source ./validation.sh
            PYENV=$HOME/miniconda/envs/vision-ad
            PY=$PYENV/bin/python
            W=$1
            ''' + cmd, 'test', str(self.work)], cwd=HERE, capture_output=True,
            text=True, timeout=40, env=dict(os.environ, CANARY_4A='private', **env))

    def test_collection_and_execution(self):
        (self.work / 'test_probe.py').write_text(f'''
import os
import socket
from pathlib import Path
assert Path.cwd() == Path("/g")
assert os.statvfs("/g").f_flag & os.ST_RDONLY
assert not Path("{self.root}/private").exists()
assert not Path("/data/vis-sandbox").exists()
assert not Path("/opt/relay").exists()
assert not Path("/dev/nvidia0").exists()
assert not set(os.environ).intersection({{"CANARY_4A","LAB_KEY_FILE","ANTHROPIC_AUTH_TOKEN"}})
assert all(name == "lo" for _, name in socket.if_nameindex())
def test_pass():
    assert Path.home() == Path("/tmp")
''')
        for cmd in ('gate_pytest private --collect-only', 'gate_pytest private'):
            result = self.sandbox(cmd)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_data_mounts_only(self):
        (self.work / 'test_data.py').write_text('''
import os
from pathlib import Path
def test_data():
    base = Path('/data/vis-sandbox/datasets')
    assert {p.name for p in base.iterdir()} == {'mvtec_ad','mvtec_ad2'}
    assert all(os.statvfs(p).f_flag & os.ST_RDONLY for p in base.iterdir())
    assert not (base.parent / 'runs').exists()
    assert 'CANARY_4A' not in os.environ
''')
        r = self.sandbox('gate_pytest data test_data.py')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_missing_data_and_timeout(self):
        r = self.sandbox('DATA_ROOT="$W/missing"; gate_pytest data')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('Missing MVTec', r.stderr)
        r = self.sandbox('validation_box "$W" private --ro-bind /bin/sleep 10', GRADE_TIMEOUT='1')
        self.assertEqual(r.returncode, 124)

    def test_manifest(self):
        manifest = self.root / 'manifest'
        (self.work / 'a').touch()
        manifest.write_text(''.join(hashlib.sha256((self.work/n).read_bytes()).hexdigest() +
                                    '  ./' + n + '\n' for n in ('t','a')))
        self.assertFalse(changes(self.work, manifest))
        (self.work / 't').write_text('changed')
        self.assertEqual(changes(self.work, manifest), {'t'})
        (self.work / 'link').symlink_to(self.root / 'private')
        with self.assertRaises(ValueError):
            changes(self.work, manifest)
