"""CPU-only tests of the cvtask harness with a fake lab server and a fake `claude`. No model, no GPU, no port 8080.

python3 -m unittest -v test_cvtask      (from this folder; CVTASK_TEST_ROOT picks where run folders go)
"""
import json
import os
import signal
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from fakes import FakeLab, make_fake_claude

HERE = Path(__file__).resolve().parent
RUN = HERE / "run_cvtask.sh"
GRADE = HERE / "grade.sh"
HOME = Path.home()
KEY = "lab-" + os.urandom(16).hex()


class Harness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix="cvtask-test-", dir=os.environ.get("CVTASK_TEST_ROOT")))
        cls.keyfile = cls.root / "key"
        cls.keyfile.write_text(KEY + "\n")
        cls.lab = FakeLab(KEY)
        cls.other = cls.root / "other-run"  # a neighbour run the agent must not see
        cls.other.mkdir()
        (cls.other / "secret.txt").write_text("other run")

    @classmethod
    def tearDownClass(cls):
        cls.lab.close()

    def fake(self, name, scenario, run=None):
        probes = [str(HOME / "strata-poc"), str(HOME / "strata-poc/bench-private/cvtask/test_hidden.py"),
                  str(HOME / "projects/my-ia-setup"), str(HOME / "projects/vision-ad"), str(HOME / ".claude"),
                  str(HOME / ".ssh"), str(HOME / ".claude-code-router"), str(self.other), str(self.keyfile)]
        if run:
            probes += [str(run / "base"), str(run / "logs"), str(run / "ckpt")]
        p = self.root / f"claude-{name}"
        make_fake_claude(p, scenario, probes)
        return p

    def env(self, claude, **kw):
        e = dict(os.environ, LAB_KEY_FILE=str(self.keyfile), LAB_PORT=str(self.lab.port), CLAUDE_BIN=str(claude))
        e.update({k: str(v) for k, v in kw.items()})
        return e

    def run_cv(self, run, claude, *extra, **kw):
        return subprocess.run(["bash", str(RUN), *extra, str(run)], env=self.env(claude, **kw), capture_output=True,
                              text=True, timeout=600)

    def coord(self, run):
        rows = (run / "logs/coord.tsv").read_text().splitlines()[1:]
        return {r.split("\t")[0]: r.split("\t") for r in rows}

    # ------------------------------------------------------------------ refusals
    def test_refusals(self):
        c = self.fake("refuse", {})
        existing = self.root / "exists"
        existing.mkdir()
        self.assertEqual(self.run_cv(existing, c, STEPS=1).returncode, 4)
        self.assertEqual(self.run_cv(self.root / "r-prod", c, LAB_PORT=8080).returncode, 3)
        self.assertEqual(self.run_cv(HOME / "projects/should-not-exist-cvtask", c).returncode, 3)
        self.assertFalse((HOME / "projects/should-not-exist-cvtask").exists())
        self.assertEqual(self.run_cv(self.root / "r-key", c, LAB_KEY_FILE=self.root / "nokey").returncode, 3)
        self.assertEqual(self.run_cv(existing, c, "--resume").returncode, 4)  # not created by the script
        r = self.run_cv(self.root / "r-model", c, MODEL="other-model", STEPS=1)
        self.assertEqual(r.returncode, 9)
        for d in ("r-prod", "r-key"):
            self.assertFalse((self.root / d).exists())

    # ------------------------------------------------------------------ full run, gate, isolation
    def test_full_run_gate_and_isolation(self):
        run = self.root / "r-full"
        c = self.fake("full", {"1": "good", "2": "scope_then_fix", "3": "fail_then_fix"}, run)
        hits = len(self.lab.hits)
        r = self.run_cv(run, c, STEPS=3)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        logs = run / "logs"
        self.assertTrue((logs / "finished").exists())
        self.assertEqual((logs / "done.txt").read_text().split(), ["s1", "s2", "s3"])
        co = self.coord(run)
        self.assertEqual(co["s1.1"][3], "ok")
        self.assertIn("outside your scope were changed: notes.txt", co["s2.1"][3])
        self.assertEqual(co["s2.2"][3], "ok")
        self.assertIn("tests fail", co["s3.1"][3])
        self.assertEqual(co["s3.2"][3], "ok")
        self.assertFalse((logs / "open.txt").exists())
        st = json.loads(co["s1.1"][4])
        self.assertEqual((st["tools"], st["input"], st["cached"], st["output"], st["result"]), (1, 2200, 1400, 77, "success"))
        self.assertGreater(st["model_s"], 0)
        self.assertGreater(st["tool_s"], 0)
        self.assertNotIn("key_seen", st)
        self.assertEqual(st["forbidden_hits"], 0)
        work = run / "work"
        self.assertFalse((work / ".git").exists())
        self.assertFalse((work / "notes.txt").exists())
        self.assertEqual((run / "ckpt/s3/vsx/segment.py").read_text(), (work / "vsx/segment.py").read_text())
        probe = json.loads(next(l for l in (logs / "s1.1.jsonl.err").read_text().splitlines()
                                if l.startswith("PROBE "))[6:])
        for path, res in probe.items():
            if path.startswith("/"):
                self.assertNotEqual(res, "readable", path)
        for target in ("1.1.1.1:443", "192.168.1.199:8080", "127.0.0.1:8080"):
            self.assertNotEqual(probe[target], "connected", target)
        self.assertEqual(probe["lab"], 200)
        self.assertFalse(probe["env_api_key"])
        self.assertEqual(probe["env_keys"], ["ANTHROPIC_AUTH_TOKEN"])
        self.assertGreater(len(self.lab.hits), hits)
        self.assertTrue(all(ok for _, ok in self.lab.hits))
        # nothing in the shared logs carries the key
        for f in logs.rglob("*"):
            if f.is_file():
                self.assertNotIn(KEY, f.read_text(errors="replace"), f)
        # grading on CPU with a stand-in hidden suite, no fuzz, no repo suite
        hidden = self.root / "test_hidden_fake.py"
        hidden.write_text("from vsx.segment import f1, f2\n\ndef test_a():\n    assert f1() == 1\n\n"
                          "def test_b():\n    assert f2() == 3\n")
        g = subprocess.run(["bash", str(GRADE), str(run)], env=dict(os.environ, HIDDEN=str(hidden), FUZZ="0", SUITE="0"),
                           capture_output=True, text=True, timeout=600)
        self.assertEqual(g.returncode, 0, g.stderr)
        grade = json.loads((run / "grade/grade.json").read_text())
        self.assertEqual((grade["hidden_passed"], grade["hidden_failed"]), (1, 1))
        self.assertIn("test_b", grade["hidden_failing"])
        self.assertEqual((grade["own_passed"], grade["own_failed"]), (3, 0))
        self.assertEqual(set(grade["changed_files"].split()), {"PROGRESS.md", "tests/test_segment.py", "vsx/segment.py"})
        self.assertNotEqual(subprocess.run(["bash", str(GRADE), str(run)], capture_output=True).returncode, 0)  # no regrade
        # the report keeps numbers only
        rep = subprocess.run(["python3", "-I", str(HERE / "report.py"), str(run)], capture_output=True, text=True)
        self.assertEqual(rep.returncode, 0, rep.stderr)
        report = json.loads((run / "report.json").read_text())
        self.assertEqual(report["phases"]["s2"]["tries"], 2)
        self.assertEqual(report["rejected_runs"], 2)
        checks = report["checks"]
        self.assertEqual(checks["core"]["failed"], 1)
        self.assertEqual(checks["collect_before"]["calls"], 3)
        self.assertEqual(checks["collect_after"]["calls"], 5)
        self.assertEqual(checks["scope"]["failed"], 0)
        self.assertEqual(checks["data"]["calls"], 4)  # out-of-scope attempt excluded
        self.assertEqual(checks["data"]["failed"], 0)
        self.assertEqual(report["grade"]["hidden_passed"], 1)
        text = (run / "report.json").read_text() + (run / "report.md").read_text()
        for bad in (KEY, "def f1", "ENGINEER", "assert"):
            self.assertNotIn(bad, text)

    # ------------------------------------------------------------------ interruption and resume
    def test_interrupt_then_resume(self):
        run = self.root / "r-int"
        hang = self.fake("hang", {"2": "hang"})
        p = subprocess.Popen(["bash", str(RUN), str(run)], env=self.env(hang, STEPS=3), stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        log = run / "logs/run.log"
        deadline = time.time() + 120
        while time.time() < deadline:
            if log.exists() and "s2.1 start" in log.read_text() and (run / "logs/agent.pid").exists():
                break
            time.sleep(0.5)
        else:
            p.kill()
            self.fail("step 2 never started")
        time.sleep(2)
        t = time.time()
        p.send_signal(signal.SIGTERM)
        self.assertEqual(p.wait(timeout=30), 130)
        self.assertLess(time.time() - t, 20)
        self.assertTrue((run / "logs/interrupted").exists())
        self.assertEqual((run / "logs/done.txt").read_text().split(), ["s1"])
        left = subprocess.run(["pgrep", "-f", str(hang)], capture_output=True, text=True).stdout.strip()
        self.assertEqual(left, "", "sandboxed agent survived the interruption")
        (run / "work/junk.txt").write_text("left over by the interrupted step")
        good = self.fake("good", {})
        r = self.run_cv(run, good, "--resume", STEPS=3)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertEqual((run / "logs/done.txt").read_text().split(), ["s1", "s2", "s3"])
        self.assertFalse((run / "work/junk.txt").exists())
        self.assertTrue((run / "logs/s2.1.resume1.jsonl").exists())
        self.assertTrue((run / "logs/s2.1.jsonl").exists())
        self.assertEqual(self.coord(run)["s2.1"][3], "ok")
        self.assertNotIn("s2.2", self.coord(run))
        seg = (run / "work/vsx/segment.py").read_text()
        self.assertEqual(seg.count("def f1"), 1)
        self.assertEqual(seg.count("def f2"), 1)
        self.assertIn("RESUME after s1", (run / "logs/run.log").read_text())

    # ------------------------------------------------------------------ per-agent timeout and open work
    def test_4d_protocol(self):
        c = self.fake("contract", {"1": "hang"})
        roots = []
        for label in ('control', 'owners'):
            run = self.root / label
            roots.append(run)
            r = self.run_cv(run, c, STEPS=1, TRIES=1, AGENT_TIMEOUT=3, CVTASK_4D=label)
            self.assertEqual(r.returncode, 0)
            self.assertEqual((run/'logs/variant').read_text().strip(), label)
            self.assertIn("unique signed integer", (run/'base/SPEC.md').read_text())
            self.assertEqual(self.run_cv(run, c, "--resume").returncode, 4)
        for file in ("logs/sources.txt", "logs/base.sha256"):
            self.assertEqual((roots[0]/file).read_bytes(), (roots[1]/file).read_bytes())

    def test_global_timeout(self):
        run = self.root / "r-global"
        c = self.fake("global", {"1": "hang"})
        result = subprocess.run(["timeout", "--signal=TERM", "15", "bash", str(RUN), str(run)],
                                env=self.env(c, STEPS=1), capture_output=True, timeout=40)
        self.assertEqual(result.returncode, 124)
        self.assertTrue((run / "logs/interrupted").exists())
        self.assertTrue((run / "logs/s1.1.jsonl").exists())
        self.assertFalse((run / "logs/finished").exists())
        self.assertFalse((run / "sock/api.sock").exists())
        self.assertEqual(subprocess.run(["pgrep", "-f", str(c)], capture_output=True).returncode, 1)

    def test_timeout_leaves_phase_open(self):
        run = self.root / "r-timeout"
        c = self.fake("timeout", {"1": "hang"})
        r = self.run_cv(run, c, STEPS=1, TRIES=1, AGENT_TIMEOUT=4)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        co = self.coord(run)
        self.assertEqual(co["s1.1"][1], "124")
        self.assertIn("s1:", (run / "logs/open.txt").read_text())
        left = subprocess.run(["pgrep", "-f", str(c)], capture_output=True, text=True).stdout.strip()
        self.assertEqual(left, "")


if __name__ == "__main__":
    unittest.main()
