"""CPU tests of the whole 4E window with doubles for docker, systemctl, sudo, ss and curl. No model, no GPU, no production.

python3 -B -m unittest -v test_spec4e      (from this folder; port 18080 must be free)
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

HERE = Path(__file__).resolve().parent
GAPS = '''def gaps(intervals, lo, hi):
    out = []
    for a, b in sorted((a, b) for a, b in intervals if a < b):
        if lo >= hi:
            break
        if a > lo:
            out.append((lo, min(a, hi)))
        lo = max(lo, b)
    if lo < hi:
        out.append((lo, hi))
    return out
'''


class Window(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='spec4e-'))
        self.addCleanup(shutil.rmtree, self.root)
        (self.root/'bin').mkdir()
        for name in ('docker', 'systemctl', 'sudo', 'ss', 'curl', 'awk'):
            shutil.copy(HERE/'fake_docker.py', self.root/'bin'/name)
            (self.root/'bin'/name).chmod(0o700)
        (self.root/'prod').write_text('start')
        (self.root/'gaps.py').write_text(GAPS)
        self.env = dict(os.environ, PATH=f"{self.root}/bin:{os.environ['PATH']}", FAKE_STATE=str(self.root),
                        FAKE_GAPS=str(self.root/'gaps.py'), FAKE_RAM='60000', RUNS=str(self.root/'runs'))

    def window(self, **kw):
        return subprocess.run(['bash', str(HERE/'window_4e.sh'), '--authorised-gpu-window'], env=dict(self.env, **kw),
                              capture_output=True, text=True, timeout=120)

    def result(self):
        win = next((self.root/'runs').glob('*.window'))
        return win, json.loads((win/'window.json').read_text())

    def restored(self, d):
        for k in ('prod_answers', 'prod_same_container', 'prod_same_image', 'prod_same_config', 'prod_rejects_no_key',
                  'prod_context_262144', 'lab_removed', 'lab_port_closed', 'service_enabled'):
            self.assertEqual(d[k], 1, k)
        self.assertEqual((self.root/'prod').read_text(), 'start')
        self.assertFalse((self.root/'lab.json').exists())

    def test_full_window(self):
        r = self.window()
        win, d = self.result()
        self.assertEqual((d['stop_reason'], d['starts']), ('finished', 8), r.stdout+r.stderr)
        self.restored(d)
        s = json.loads((win/'summary.json').read_text())
        self.assertEqual([x['arm'] for x in s['starts']], ['auto', 's3', 's3', 'auto', 's3', 'auto', 'auto', 's3'])
        self.assertLess(s['change_ms_per_token_pct'], -20)   # the double makes s3 twice as fast
        self.assertTrue(s['adopt_17_3'])
        self.assertEqual(s['arms']['s3']['functional'], [True]*4)
        cfg = json.loads((win/'2-s3/data/basalt_config.json').read_text())
        self.assertEqual((cfg['models'][0]['spec'], cfg['engine']['vram-reserve-mib']), (3, 2048))
        self.assertEqual((win/'key').read_text(), '')

    def test_failures_restore(self):
        r = self.window(FAKE_FAIL='1')
        _, d = self.result()
        self.assertEqual((d['stop_reason'], d['starts']), ('bench_error', 1), r.stdout+r.stderr)
        self.restored(d)

    def test_interrupt_restores(self):
        p = subprocess.Popen(['bash', str(HERE/'window_4e.sh'), '--authorised-gpu-window'], env=self.env,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            if list((self.root/'runs').glob('*.window/2-s3/runs.jsonl')):
                break
            time.sleep(.1)
        p.send_signal(signal.SIGTERM)
        self.assertEqual(p.wait(timeout=60), 130)
        self.restored(self.result()[1])

    def test_low_ram_restores(self):
        self.assertEqual(self.window(FAKE_RAM='40000').returncode, 5)
        d = self.result()[1]
        self.assertEqual(d['stop_reason'], 'low_ram')
        self.restored(d)
        self.assertNotIn('docker run -d --name', (self.root/'calls').read_text())

    def test_busy_or_unauthorised(self):
        self.assertEqual(subprocess.run(['bash', str(HERE/'window_4e.sh')], env=self.env, capture_output=True).returncode, 2)
        (self.root/'prod').write_text('stop')
        self.assertEqual(self.window().returncode, 4)
        self.assertFalse(any('stop' in l for l in (self.root/'calls').read_text().splitlines()))


if __name__ == '__main__':
    unittest.main()
