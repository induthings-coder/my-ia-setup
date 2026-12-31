"""CPU tests of the concurrent gate and of TASK=long24, with a fake `claude`. No model, no GPU, no port 8080.

python3 -B -m unittest -v test_long24      (CVTASK_TEST_ROOT picks where run folders go)
"""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

from fakes import FakeLab

HERE = Path(__file__).resolve().parent
HOME = Path.home()
KEY = 'lab-' + os.urandom(16).hex()
AGENT = r'''#!/usr/bin/env python3
import json, os, re, sys, time
from pathlib import Path
MODE = __MODE__
prompt = sys.argv[sys.argv.index("-p") + 1]
def emit(d): print(json.dumps(d), flush=True)
emit({"type": "system", "subtype": "init"})
if "You are the REVIEWER" in prompt:
    a, b = map(int, re.search(r"steps (\d+) to (\d+)", prompt).groups())
    assert not Path("REVIEW.md").exists(), "stale review"
    Path("vsx/insight/m1.py").write_text("broken by the reviewer")
    Path("tests/insight/test_reviewer.py").write_text("def test_x(): assert 0\n")
    if not (MODE == "lazy" and a == 1):
        Path("REVIEW.md").write_text("1. m1.f1 lacks a check\n" if a == 1 else "NO DEFECTS\n")
elif "You are the FIXER" in prompt:
    r = re.search(r"## Review (\w+)", prompt)[1]
    assert "lacks a check" in Path("REVIEW.md").read_text()
    Path("vsx/insight/m1.py").write_text("def f1():\n    return 1  # fixed\n")
    with open("PROGRESS.md", "a") as f: f.write(f"\n## Review {r}\nfixed\n")
else:
    n = int(re.search(r"ENGINEER (\d+)", prompt)[1])
    if MODE == "segment":
        Path("vsx/segment.py").write_text("X = 1\n")
        t = Path("tests/test_segment.py")
        t.write_text(t.read_text() + f"\ndef test_step_{n}():\n    pass\n")
    else:
        Path(f"vsx/insight/m{n}.py").write_text(f"def f{n}():\n    return {n}\n")
        body = "    import time; time.sleep(300)\n" if MODE == "slow" else ""
        Path(f"tests/insight/test_m{n}.py").write_text(f"from vsx.insight.m{n} import f{n}\n\ndef test_step_{n}():\n{body}    assert f{n}() == {n}\n")
        if MODE == "scope" and n == 1 and "rejected by the automatic gate" not in prompt:
            Path("vsx/other.py").write_text("")
        elif Path("vsx/other.py").exists():
            Path("vsx/other.py").unlink()
    with open("PROGRESS.md", "a") as f: f.write(f"\n## Step {n}\nDone: `test_step_{n}`.\n")
emit({"type": "result", "subtype": "success", "num_turns": 1, "usage": {"input_tokens": 10, "output_tokens": 5}})
'''


class Long24(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='long24-test-', dir=os.environ.get('CVTASK_TEST_ROOT')))
        self.addCleanup(self.clean)
        (self.root/'key').write_text(KEY)
        self.lab = FakeLab(KEY)
        self.addCleanup(self.lab.close)

    def clean(self):
        subprocess.run(['chmod', '-R', 'u+w', str(self.root)])
        shutil.rmtree(self.root)

    def command(self, mode, run, *extra, **kw):
        fake = self.root/('claude-'+mode)
        fake.write_text(AGENT.replace('__MODE__', repr(mode)))
        fake.chmod(0o700)
        env = dict(os.environ, LAB_KEY_FILE=str(self.root/'key'), LAB_PORT=str(self.lab.port), CLAUDE_BIN=str(fake),
                   TASK='long24')
        env.update({k: str(v) for k, v in kw.items()})
        return dict(args=['bash', str(HERE/'run_cvtask.sh'), *extra, str(run)], env=env)

    def go(self, *a, **kw):
        return subprocess.run(**self.command(*a, **kw), capture_output=True, text=True, timeout=300)

    def coord(self, run):
        return {r.split('\t')[0]: r.split('\t')[3] for r in (run/'logs/coord.tsv').read_text().splitlines()[1:]}

    def test_reviews_fix_and_resume(self):
        run = self.root/'run'
        r = self.go('scope', run, STEPS=4, REV=2)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        self.assertEqual((run/'logs/done.txt').read_text().split(), ['s1', 's2', 'r1', 'f1', 's3', 's4', 'r2'])
        gates = self.coord(run)
        self.assertIn('outside your scope were changed: vsx/other.py', gates.pop('s1.1'))
        self.assertEqual(set(gates.values()), {'ok'})
        self.assertFalse((run/'logs/open.txt').exists())
        work = run/'work'
        self.assertIn('# fixed', (work/'vsx/insight/m1.py').read_text())       # the reviewer's edit is gone, the fix stays
        self.assertFalse((work/'tests/insight/test_reviewer.py').exists())
        self.assertEqual((work/'REVIEW.md').read_text(), 'NO DEFECTS\n')
        self.assertIn('lacks a check', (run/'logs/r1.REVIEW.md').read_text())
        self.assertEqual(self.go('ok', run, '--resume', TASK='cvtask').returncode, 4)
        r = self.go('ok', run, '--resume', STEPS=5, REV=2)                      # continues after r2
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        self.assertEqual((run/'logs/done.txt').read_text().split()[-1], 's5')
        self.assertIn('# fixed', (work/'vsx/insight/m1.py').read_text())
        rep = subprocess.run(['python3', '-I', str(HERE/'report.py'), str(run)], capture_output=True, text=True)
        self.assertEqual(rep.returncode, 0, rep.stderr)

    def test_missing_review_stays_open(self):
        run = self.root/'run'
        self.assertEqual(self.go('lazy', run, STEPS=2, REV=2).returncode, 0)
        gates = self.coord(run)
        self.assertEqual({gates['r1.1'], gates['r1.2']}, {'REVIEW.md was not written. '})
        self.assertIn('r1:', (run/'logs/open.txt').read_text())
        self.assertEqual((run/'logs/done.txt').read_text().split(), ['s1', 's2', 'r1'])

    def test_grade_reference(self):
        run = self.root/'run'
        self.assertEqual(self.go('ok', run, STEPS=1).returncode, 0)
        private = HOME/'strata-poc/bench-private/long24/ref/insight'
        shutil.copytree(private, run/'work/vsx/insight', dirs_exist_ok=True)
        r = subprocess.run(['bash', str(HERE/'grade.sh'), str(run)], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        g = json.loads((run/'grade/grade.json').read_text())
        self.assertEqual((g['hidden_passed'], g['hidden_failed'], g['own_passed'], g['suite_rc']), (65, 0, 1, 0))

    def test_interrupted_gate_leaves_nothing(self):
        run = self.root/'run'
        p = subprocess.Popen(**self.command('slow', run, STEPS=1), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        out = run/'logs/gate.core.out'
        for _ in range(400):
            if out.exists():
                break
            time.sleep(.1)
        time.sleep(4)
        t = time.time()
        p.send_signal(signal.SIGTERM)
        self.assertEqual(p.wait(timeout=30), 130)
        self.assertLess(time.time()-t, 10)
        time.sleep(.5)
        self.assertEqual(subprocess.run(['pgrep', '-f', str(run)], capture_output=True, text=True).stdout, '')

    def test_simulated_window(self):
        """window_cvtask.sh end to end: stop, lab engine, relay, restore, grade. Needs port 18080 free."""
        binary = self.root/'bin'
        binary.mkdir()
        for name in ('docker', 'systemctl', 'sudo', 'ss', 'curl', 'awk'):
            shutil.copy(HERE.parent/'spec4e/fake_docker.py', binary/name)
            (binary/name).chmod(0o700)
        (self.root/'prod').write_text('start')
        cmd = self.command('ok', 'unused', STEPS=1, RUNS=self.root/'runs', FAKE_STATE=self.root, FAKE_RAM=60000,
                           PATH=f"{binary}:{os.environ['PATH']}")
        r = subprocess.run(['bash', str(HERE/'window_cvtask.sh'), '--authorised-gpu-window'], env=cmd['env'],
                           capture_output=True, text=True, timeout=200)
        win = next((self.root/'runs').glob('*.window'))
        d = json.loads((win/'window.json').read_text())
        self.assertEqual((d['task'], d['stop_reason'], d['relay_rc']), ('long24', 'finished', 0), r.stdout[-2000:])
        self.assertIn('PRODUCTION RESTORED AND VERIFIED', r.stdout)
        self.assertEqual((self.root/'prod').read_text(), 'start')
        report = json.loads((win.with_suffix('')/'report.json').read_text())
        self.assertEqual((report['finished'], report['grade']['own_passed'], report['grade']['suite_rc']), (True, 1, 0))
        self.assertGreater(report['grade']['hidden_failed'], 0)

    def test_failing_data_group_is_reported(self):
        repo = self.root/'repo'
        subprocess.run(['git', 'clone', '-q', str(HOME/'projects/vision-ad'), str(repo)], check=True)
        (repo/'tests/test_mvtec_io.py').write_text('def test_bad():\n    assert 0\n')
        subprocess.run(['git', '-C', str(repo), '-c', 'user.name=t', '-c', 'user.email=t@localhost', 'commit', '-qam', 't'], check=True)
        run = self.root/'run'
        r = self.go('segment', run, TASK='cvtask', STEPS=1, TRIES=1, VISION_AD=repo)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        self.assertEqual(self.coord(run)['s1.1'], 'tests fail (data, rc=1). ')
        checks = [l.split('\t') for l in (run/'logs/checks.tsv').read_text().splitlines()]
        span = {c[1]: (float(c[2]), float(c[3]), c[4]) for c in checks if c[1] in ('core', 'data')}
        self.assertEqual((span['core'][2], span['data'][2]), ('0', '1'))
        self.assertLess(max(s[0] for s in span.values()), min(s[1] for s in span.values()))  # they overlapped


if __name__ == '__main__':
    unittest.main()
