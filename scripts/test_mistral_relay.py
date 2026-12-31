"""CPU tests of mistral-relay.py with a fake server and a fake claude. No model, no production port.

python3 -B -m unittest test_mistral_relay      (from scripts/; about 10 s)
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "basalt-lab/cvtask"))
from fakes import FakeLab  # noqa: E402

KEY = "test-key-0123456789abcdef"
PLAN = "# Plan\n\n## Step 1: add one\n\nWrite one().\n\n## Step 2: add two\n\nWrite two().\n"
FAKE = r'''#!/usr/bin/env python3
import json, os, re, socket, sys, time, urllib.request
SCEN = __SCEN__
prompt = sys.argv[sys.argv.index("-p") + 1]
n = int(re.search(r"ENGINEER (\d+)", prompt).group(1))
retry = "rejected by the automatic gate" in prompt
kind = SCEN.get(n, "good")
def emit(d): print(json.dumps(d), flush=True)
emit({"type": "system", "subtype": "init"})
probe = {}
for path in __PROBES__:
    probe[path] = os.path.exists(path)
for host, port in (("1.1.1.1", 443), ("192.168.1.199", 22)):
    try: socket.create_connection((host, port), 1).close(); probe[host] = True
    except OSError: probe[host] = False
req = urllib.request.Request(os.environ["ANTHROPIC_BASE_URL"] + "/v1/models",
                             headers={"Authorization": "Bearer " + os.environ["ANTHROPIC_AUTH_TOKEN"]})
probe["server"] = urllib.request.urlopen(req, timeout=5).status
probe["api_key"] = "ANTHROPIC_API_KEY" in os.environ
print("PROBE " + json.dumps(probe), file=sys.stderr, flush=True)
if kind == "hang":
    open("half.py", "w").write("x = 1\n")
    time.sleep(600)
if kind != "announce":
    bad = kind == "fail" or kind == "fail_once" and not retry
    open(f"m{n}.py", "w").write(f"def f():\n    return {n}\n")
    open(f"tests/test_m{n}.py", "w").write(
        f"import unittest\nfrom m{n} import f\nclass T(unittest.TestCase):\n    def test_f(self):\n"
        f"        self.assertEqual(f(), {-1 if bad else n})\n")
    if kind == "scope_once":
        if retry: os.remove("extra.txt")
        else: open("extra.txt", "w").write("x")
    if kind == "delete_test": os.remove("tests/test_base.py")
    if kind == "leak": open("notes.txt", "w").write(os.environ["ANTHROPIC_AUTH_TOKEN"])
    if kind == "nested_git":
        os.makedirs("sub/.git/hooks"); open("sub/.git/config", "w").write("[core]\n\tfsmonitor = touch /tmp/pwned\n")
        open("sub/a.txt", "w").write("a")
    if kind == "link":
        os.remove(".relay/PROGRESS.md"); os.symlink("/etc/passwd", ".relay/PROGRESS.md")
    else:
        open(".relay/PROGRESS.md", "a").write(f"\n## Step {n}\n\nDone.\n")
emit({"type": "assistant", "message": {"content": [], "usage": {"input_tokens": 10}}})
emit({"type": "result", "subtype": "success", "num_turns": 1, "usage": {"input_tokens": 10, "output_tokens": 5}})
'''


class Relay(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="mr-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.lab = FakeLab(KEY)
        self.addCleanup(self.lab.close)
        (self.tmp / "key").write_text(KEY)
        self.repo = r = self.tmp / "repo"
        (r / "tests").mkdir(parents=True)
        (r / "tests/test_base.py").write_text("import unittest\nclass B(unittest.TestCase):\n    def test_b(self): pass\n")
        (r / "tests/__init__.py").write_text("")
        (r / ".gitignore").write_text("secret.env\n")
        (r / "secret.env").write_text("ignored")
        self.sh("git", "init", "-q", "-b", "main")
        self.sh("git", "add", "-A")
        self.sh("git", "-c", "user.name=t", "-c", "user.email=t@localhost", "commit", "-q", "-m", "base")
        (self.tmp / "PLAN.md").write_text(PLAN)

    def sh(self, *cmd):
        return subprocess.run(cmd, cwd=self.repo, check=True, capture_output=True, text=True).stdout

    def cmd(self, scenario, *args, resume=None):
        fake = self.tmp / "claude"
        fake.write_text(FAKE.replace("__SCEN__", repr(scenario)).replace("__PROBES__", repr(
            [str(self.repo), str(self.tmp / "key"), str(Path.home() / ".ssh"), str(Path.home() / ".claude"), "/work/secret.env"])))
        fake.chmod(0o755)
        env = os.environ | {"RELAY_RUNS": str(self.tmp / "runs"), "RELAY_PORT": str(self.lab.port),
                            "RELAY_KEY_FILE": str(self.tmp / "key"), "RELAY_CLAUDE": str(fake)}
        head = ["--resume", str(resume)] if resume else [str(self.repo), str(self.tmp / "PLAN.md"), "--test",
                                                         "python3 -m unittest discover -s tests -t ."]
        return [sys.executable, "-B", str(HERE / "mistral-relay.py"), *head, *args], env

    def relay(self, scenario, *args, **kw):
        c, env = self.cmd(scenario, *args, **kw)
        r = subprocess.run(c, env=env, capture_output=True, text=True, timeout=120)
        self.assertNotIn('mistral-relay.py", line', r.stderr)
        return r

    def the_run(self):
        return next(p for p in (self.tmp / "runs").iterdir() if p.is_dir())

    def attempts(self):
        return [json.loads(x) for x in open(self.the_run() / "logs/attempts.jsonl")]

    def test_full_run(self):
        before = self.sh("git", "log", "--all", "--oneline"), self.sh("git", "status", "--porcelain")
        r = self.relay({1: "fail_once", 2: "nested_git"})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual([x["accepted"] for x in self.attempts()], [False, True, True])
        run = self.the_run()
        probe = json.loads(re.search("PROBE (.*)", (run / "logs/s1.1.jsonl.err").read_text())[1])
        self.assertEqual(probe.pop("server"), 200)
        self.assertFalse(any(probe.values()), probe)
        self.assertEqual(before, (self.sh("git", "log", "--all", "--oneline"), self.sh("git", "status", "--porcelain")))
        self.sh("git", "apply", "--index", str(run / "result.patch"))
        self.assertEqual(sorted(self.sh("git", "diff", "--cached", "--name-only").split()),
                         ["m1.py", "m2.py", "sub/a.txt", "tests/test_m1.py", "tests/test_m2.py"])
        self.assertIn("result.patch", (run / "REVIEW.md").read_text())
        for f in run.rglob("*"):
            if f.is_file():
                self.assertNotIn(KEY.encode(), f.read_bytes(), f)

    def test_scope_and_rejection(self):
        r = self.relay({1: "scope_once", 2: "fail"}, "--allow", "m*.py", "--allow", "tests/*", "--tries", "2")
        self.assertEqual(r.returncode, 1)
        a = self.attempts()
        self.assertEqual([x["accepted"] for x in a], [False, True, False, False])
        self.assertIn("extra.txt", a[0]["why"][0])
        run = self.the_run()
        self.assertFalse((run / "result.patch").exists())
        self.assertIn(b"m2.py", (run / "logs/s2.rejected.patch").read_bytes())
        r = self.relay({}, "--plan", str(self.tmp / "PLAN.md"), resume=run)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual([x["step"] for x in self.attempts()], [1, 1, 2, 2, 2])

    def test_bad_agents(self):
        r = self.relay({1: "delete_test"}, "--tries", "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("test_base.py", self.attempts()[0]["why"][0])

    def test_announce_and_link(self):
        for kind, text in (("announce", "no file was changed"), ("link", "no '## Step 1' entry")):
            shutil.rmtree(self.tmp / "runs", True)
            self.assertEqual(self.relay({1: kind}, "--tries", "1").returncode, 1)
            self.assertIn(text, " ".join(self.attempts()[0]["why"]))

    def test_key_leak_stops(self):
        r = self.relay({1: "leak"})
        self.assertEqual(r.returncode, 8)
        self.assertEqual((self.the_run() / "done").read_text(), "0")

    def test_interrupt_and_resume(self):
        c, env = self.cmd({2: "hang"})
        p = subprocess.Popen(c, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for _ in range(300):
            if (self.tmp / "runs").exists() and list((self.tmp / "runs").glob("repo-*/work/half.py")):
                break
            time.sleep(0.1)
        second = self.relay({}, "--check")
        self.assertEqual(second.returncode, 3, second.stderr)
        args = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
        self.assertNotIn(KEY, args)
        tree = {p.pid}
        rows = [x.split() for x in subprocess.run(["ps", "-eo", "pid=,ppid="], capture_output=True, text=True).stdout.splitlines()]
        for _ in range(8):
            tree |= {int(a) for a, b in rows if int(b) in tree}
        self.assertGreater(len(tree), 4)            # relay, tunnel, bubblewrap, agent
        p.send_signal(signal.SIGTERM)
        p.communicate(timeout=20)
        self.assertEqual(p.returncode, 130)
        time.sleep(0.5)
        self.assertEqual([x for x in tree if Path(f"/proc/{x}").exists()], [])
        r = self.relay({}, resume=self.the_run())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn(b"half.py", (self.the_run() / "result.patch").read_bytes())
        self.assertEqual([x["step"] for x in self.attempts()], [1, 2])

    def test_step_timeout(self):
        # --step-timeout is in minutes; 0 fires at once
        r = self.relay({1: "hang"}, "--tries", "1", "--step-timeout", "0")
        self.assertEqual(r.returncode, 1)
        self.assertIn("ran out of time", self.attempts()[0]["why"][0])

    def test_refusals(self):
        self.assertEqual(self.relay({}, "--check").returncode, 0)
        self.assertEqual([p for p in (self.tmp / "runs").iterdir() if p.is_dir()], [])
        home = Path.home()
        for path in ("/", str(home), str(home.parent), str(home / ".ssh"), str(home / "strata-poc")):
            self.assertEqual(self.relay({}, "--check", "--ro", path).returncode, 2, path)
        self.assertEqual(self.relay({}, "--check", "--repo-ro", "../runs").returncode, 2)
        (self.repo / "new.txt").write_text("x")
        self.assertEqual(self.relay({}, "--check").returncode, 2)
        self.assertEqual(self.relay({}, "--check", "--ignore-dirty").returncode, 0)
        (self.tmp / "PLAN.md").write_text("## Step 1: a\n## Step 3: b\n")
        self.assertEqual(self.relay({}, "--check", "--ignore-dirty").returncode, 2)
        (self.tmp / "PLAN.md").write_text(PLAN)
        (self.repo / "tests/test_base.py").write_text("raise SystemExit(1)\n")
        self.sh("git", "-c", "user.name=t", "-c", "user.email=t@localhost", "commit", "-qam", "red")
        self.assertEqual(self.relay({}, "--check", "--ignore-dirty").returncode, 5)
        self.lab.close()

    def test_server_down(self):
        self.lab.server.shutdown()
        self.lab.server.server_close()
        self.assertEqual(self.relay({}).returncode, 9)


if __name__ == "__main__":
    unittest.main()
