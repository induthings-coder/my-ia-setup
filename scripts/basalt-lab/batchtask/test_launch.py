"""CPU-only public fixtures. The model CLI and private cases are never invoked."""
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from launch import launch, checked_snapshot, STEPS, endpoint, fingerprint, manifest, write_state, HERE
from finish import finish


class Relay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/'run'

    def state(self):
        return json.loads((self.root/'state.json').read_text())

    def results(self):
        return [json.loads(line)['result'] for line in (self.root/'attempts.ndjson').read_text().splitlines()]

    @patch.dict(os.environ,BATCH_CANARY='not-for-sandbox')
    def test_public_only(self):
        with patch('grade.importlib.util.spec_from_file_location', side_effect=AssertionError):
            self.assertTrue(launch(self.root))
        state = self.state()
        self.assertTrue(state['closed'])
        self.assertTrue(state['simulated'])
        self.assertEqual(state['accepted'],list(STEPS))
        checked_snapshot(self.root,state)
        with patch('finish.cases',side_effect=AssertionError), self.assertRaises(ValueError):
            finish(self.root)
        self.assertFalse((self.root/'evaluation.json').exists())
        raw = subprocess.run([sys.executable,'-IB',str(HERE/'grade.py'),str(self.root/state['snapshot'])],
                             capture_output=True,timeout=10)
        self.assertEqual(raw.returncode,2)
        self.assertIn(b'use finish.py',raw.stderr)
        with self.assertRaises(ValueError):
            launch(self.root,resume=True)
        with self.assertRaises(FileExistsError):
            launch(self.root)

    def test_refusals(self):
        for fault,category in [('scope','scope'),('link','unsafe'),('hardlink','unsafe'),
                               ('special','unsafe'),('secret','credential'),('wrong_step','ownership'),
                               ('exit','agent'),('timeout','timeout')]:
            with self.subTest(fault=fault):
                root = self.root.parent/fault
                self.assertFalse(launch(root,tries=1,timeout=2,faults={('sql',0):fault}))
                row = json.loads((root/'attempts.ndjson').read_text())
                self.assertEqual(row['result'], category)
                self.assertEqual(json.loads((root/'state.json').read_text())['accepted'],[])

    def test_rollback_and_repair(self):
        self.assertFalse(launch(self.root,tries=1,faults={('sweep',0):'compile'}))
        self.assertEqual(self.state()['accepted'],['sql'])
        with self.assertRaises(ValueError):
            launch(self.root,resume=True,keyfile=self.root/'missing')
        with patch('finish.cases',side_effect=AssertionError), self.assertRaises(ValueError):
            finish(self.root)
        self.assertTrue(launch(self.root,resume=True,tries=3,
                               faults={('report',0):'invalid',('report',1):'tests'}))
        self.assertEqual(self.results(),['accepted','sweep','accepted','accepted',
                                         'report','tests','accepted'])

    def test_checkpoint_integrity(self):
        self.assertFalse(launch(self.root,tries=1,faults={('sweep',0):'exit'}))
        (self.root/self.state()['snapshot']/'winners.sql').write_text('tamper')
        with self.assertRaisesRegex(ValueError,'checkpoint mismatch'):
            launch(self.root,resume=True)

    def test_interrupt_and_resume(self):
        code = ("from launch import launch; import sys,signal; from pathlib import Path; "
                "signal.signal(signal.SIGTERM,lambda *_:sys.exit(143)); "
                "launch(Path(sys.argv[1]),faults={('sweep',0):'timeout'})")
        with subprocess.Popen([sys.executable,'-B','-c',code,str(self.root)],
                              cwd=Path(__file__).parent,start_new_session=True) as proc:
            try:
                for _ in range(150):
                    if (self.root/'state.json').exists() and self.state()['accepted'] == ['sql']:
                        break
                    time.sleep(.1)
                else:
                    self.fail('checkpoint not reached')
                time.sleep(.7)
                with self.assertRaises(BlockingIOError):
                    launch(self.root,resume=True)
                proc.terminate()
                self.assertEqual(proc.wait(timeout=10),143)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGKILL)
        self.assertEqual(self.results(),['accepted','interrupted'])
        self.assertTrue(launch(self.root,resume=True))
        self.assertEqual(self.results().count('accepted'),4)

    def test_key_guard(self):
        for name in ['production','bad.window/key']:
            path = self.root/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text('a'*64)
            path.chmod(0o644)
            with self.assertRaises(ValueError), endpoint(path):
                self.fail('unexpected lab access')

    @patch('freeze.verify_lock')
    def test_finalization_fixture(self, verify_lock):
        # Synthetic state with both the private case loader and the grade function mocked.
        self.root.mkdir(mode=0o700)
        (self.root/'lock').touch()
        name = 'report-0123456789'
        work = self.root/name
        shutil.copytree(HERE/'public',work)
        (work/'tests').mkdir()
        state = dict(simulated=False,closed=False,protocol=fingerprint(),accepted=list(STEPS),
                     snapshot=name,hashes=manifest(work))
        write_state(self.root,state)
        with patch('finish.cases',side_effect=AssertionError), self.assertRaises(ValueError):
            finish(self.root)
        state['closed'] = True
        write_state(self.root,state)
        with patch('finish.cases',return_value={'sample':[]}) as loader, patch(
                'finish.grade',return_value={'sample':dict(total=1,passed=1)}) as judge:
            self.assertTrue(finish(self.root))
            self.assertNotEqual(judge.call_args.args[0],work)
            with self.assertRaises(FileExistsError):
                finish(self.root)
            loader.assert_called_once_with(False)
            judge.assert_called_once()
            verify_lock.assert_called()
