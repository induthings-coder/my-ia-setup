#!/usr/bin/env python3
"""Run a written plan on a real repository with the local Mistral: one fresh Claude Code session per step, gated by tests.

  mistral-relay.py <repo> <PLAN.md> --test "python -m pytest -q" --env-dir ~/miniconda/envs/vision-ad [--check]
  mistral-relay.py --resume <run folder> [--plan <corrected PLAN.md>]

The repository is only read: the work happens on a copy of its HEAD in ~/mistral-relay/<name>-<stamp>/work, and the
result is <run>/result.patch plus <run>/REVIEW.md, the prompt for the final review by Opus. Uses production on :8080.
Guide and plan format: MISTRAL-RELAY.md.
"""
import argparse
import fcntl
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from datetime import datetime
from fnmatch import fnmatchcase
from pathlib import Path

HOME = Path.home()
LAB = Path(__file__).resolve().parent / "basalt-lab/cvtask"
FWD, RUNSTATS = LAB / "fwd.py", LAB / "runstats.py"
RUNS = Path(os.environ.get("RELAY_RUNS", HOME / "mistral-relay"))
PORT = int(os.environ.get("RELAY_PORT", 8080))
KEY_FILE = Path(os.environ.get("RELAY_KEY_FILE", HOME / "strata-poc/basalt/secrets/api_key"))
CLAUDE = Path(os.environ.get("RELAY_CLAUDE", HOME / ".local/bin/claude")).resolve()
MODEL = "mistral5-nano"
PRIVATE = [HOME / p for p in (".ssh", ".gnupg", ".claude", ".claude-mistral", ".claude-code-router", ".config",
                              "strata-poc/basalt/secrets", "strata-poc/strata.env", "backups")] + [KEY_FILE]
STEP = re.compile(r"^#{2,3} +(?:Step|Paso) +(\d+)\b[ :.\-]*(.*)$", re.M | re.I)
TESTFILE = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]*$|[._]test\.[^/]+$|\.spec\.[^/]+$")

COMMON = """You are one engineer in a relay; nobody will answer questions, so finish the work in this session.
.relay/PLAN.md is the approved plan (one '## Step N' per engineer) and .relay/PROGRESS.md the hand-off from earlier engineers.
Run the project's tests with .relay/test (extra arguments are passed on). There is no network and no Git here.
Follow the project's own style and CLAUDE.md if it has one. Do not edit files the step does not need, and never weaken or
delete an existing test to make it pass: if a test contradicts the plan, say so in PROGRESS.md."""
WORK = """You are ENGINEER {n}. Do ONLY Step {n}. Read .relay/PROGRESS.md, then your step in .relay/PLAN.md and what it depends on, then
the code you build on. Implement it with tests. Work out expected values by hand from the plan, never by calling the code under
test. For every limit in the step, test the last accepted value and the first rejected one; test invalid input too.
Run .relay/test until everything passes. Then append '## Step {n}' to .relay/PROGRESS.md: what exists now, decisions, known gaps."""


class Stop(Exception):
    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


def parse_plan(text):
    steps = [(int(m[1]), m[2].strip()) for m in STEP.finditer(text)]
    if not steps or [n for n, _ in steps] != list(range(1, len(steps) + 1)):
        raise Stop("the plan needs '## Step 1', '## Step 2', ... headings, consecutive and in order", 2)
    return steps


def check_mount(path):
    path = Path(path).expanduser().resolve()
    if not path.is_dir():
        raise Stop(f"not a folder: {path}", 2)
    for p in [HOME, *PRIVATE]:
        p = p.resolve()
        if p == path or path in p.parents or (p != HOME and p in path.parents):
            raise Stop(f"refusing to show {path} to the agent: it holds or is inside {p}", 2)
    return str(path)


class Relay:
    def __init__(self, run, cfg):
        self.run, self.cfg = run, cfg
        self.work, self.notes, self.logs = run / "work", run / "relay", run / "logs"
        self.key = KEY_FILE.read_text().strip()
        self.sock = self.fwd = self.child = None

    # ---------------------------------------------------------------- basics
    def log(self, text):
        line = f"{datetime.now():%F %T} {text}"
        print(line, flush=True)
        with open(self.logs / "run.log", "a") as f:
            f.write(line + "\n")

    def git(self, *args, **kw):
        """Git on the private repository. It lives outside the workspace, so no hook or config of the agent can run."""
        env = {"PATH": "/usr/bin:/bin", "HOME": "/nonexistent", "LANG": "C.UTF-8", "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_AUTHOR_NAME": "mistral-relay", "GIT_AUTHOR_EMAIL": "relay@localhost",
               "GIT_COMMITTER_NAME": "mistral-relay", "GIT_COMMITTER_EMAIL": "relay@localhost"}
        r = subprocess.run(["git", f"--git-dir={self.run / 'git'}", f"--work-tree={self.work}", "-c", "core.hooksPath=/dev/null",
                            "-c", "core.quotePath=false", *args], cwd=self.work, env=env, capture_output=True, **kw)
        if r.returncode:
            raise Stop(f"git {args[0]} failed: {r.stderr.decode(errors='replace')[-300:]}", 7)
        return r.stdout

    def server_ok(self):
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}/v1/models", headers={"Authorization": f"Bearer {self.key}"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(3):
            try:
                if json.load(opener.open(req, timeout=15))["data"][0]["id"] == MODEL:
                    return
            except (OSError, ValueError, KeyError, IndexError):
                pass
            time.sleep(2)
        raise Stop(f"{MODEL} does not answer on 127.0.0.1:{PORT}. Run: ai-mode mistral. Then use --resume.", 9)

    # ---------------------------------------------------------------- sandbox
    def box(self, agent_cfg=None):
        """bubblewrap command line. The gate gets no key, no relay and a throw-away overlay of the workspace."""
        c = self.cfg
        a = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", "--ro-bind", "/usr", "/usr",
             "--ro-bind", "/etc", "/etc", "--symlink", "usr/bin", "/bin", "--symlink", "usr/sbin", "/sbin",
             "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64", "--proc", "/proc", "--dev", "/dev",
             "--tmpfs", "/tmp", "--tmpfs", "/run", "--tmpfs", "/home", "--dir", str(HOME)]
        for p in c["ro"] + c["env_dirs"]:
            a += ["--ro-bind", p, p]
        a += ["--bind", str(self.work), "/work"] if agent_cfg else ["--overlay-src", str(self.work), "--tmp-overlay", "/work"]
        for name in c["repo_ro"]:
            a += ["--ro-bind", f"{c['repo']}/{name}", f"/work/{name}"]
        a += ["--bind" if agent_cfg else "--ro-bind", str(self.notes), "/work/.relay"]
        for f in ("PLAN.md", "test"):
            a += ["--ro-bind", str(self.notes / f), f"/work/.relay/{f}"]
        path = ":".join([f"{p}/bin" for p in c["env_dirs"]] + ["/usr/local/bin", "/usr/bin", "/bin"])
        env = {"HOME": str(HOME), "LANG": "C.UTF-8", "TMPDIR": "/tmp", "PYTHONDONTWRITEBYTECODE": "1", **c["env"]}
        if agent_cfg:
            a += ["--ro-bind", str(CLAUDE), "/opt/claude/claude", "--ro-bind", str(FWD), "/opt/relay/fwd.py",
                  "--bind", str(self.sock), "/opt/relay/sock", "--bind", str(agent_cfg), "/opt/cfg"]
            path = "/opt/claude:" + path
            env |= {"CLAUDE_CONFIG_DIR": "/opt/cfg", "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{PORT}",
                    "ANTHROPIC_AUTH_TOKEN": self.key, "ANTHROPIC_MODEL": "claude-sonnet-4-6",
                    "ANTHROPIC_SMALL_FAST_MODEL": "claude-sonnet-4-6", "CLAUDE_CODE_SUBAGENT_MODEL": "claude-sonnet-4-6",
                    "CLAUDE_CODE_ATTRIBUTION_HEADER": "0", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
                    "DISABLE_NON_ESSENTIAL_MODEL_CALLS": "1", "DISABLE_AUTOUPDATER": "1", "DISABLE_TELEMETRY": "1",
                    "API_TIMEOUT_MS": "1200000", "CLAUDE_CODE_AUTO_COMPACT_WINDOW": "150000",
                    "CLAUDE_CODE_MAX_OUTPUT_TOKENS": "32000"}
        for k, v in (env | {"PATH": path}).items():
            a += ["--setenv", k, v]
        return a + ["--chdir", "/work"]

    def spawn(self, cmd, timeout, out, err):
        """Run cmd; each stdout line goes to `out` with its arrival time in `out`.ts. Returns (exit code, timed out)."""
        # The key travels in bwrap's arguments otherwise, where any local user can read it: pass them through a pipe.
        r, w = os.pipe()
        i = next(k for k, x in enumerate(cmd) if x == "--chdir") + 2
        late = threading.Event()
        with open(out, "xb") as fo, open(f"{out}.ts", "x") as ft, open(err, "xb") as fe:
            self.child = p = subprocess.Popen([cmd[0], "--args", str(r), *cmd[i:]], stdin=subprocess.DEVNULL,
                                              stdout=subprocess.PIPE, stderr=fe, pass_fds=[r], start_new_session=True)
            os.close(r)
            with os.fdopen(w, "wb") as f:
                f.write(b"".join(x.encode() + b"\0" for x in cmd[1:i]))
            timer = threading.Timer(timeout, lambda: (late.set(), p.kill()))
            timer.start()
            try:
                for line in p.stdout:
                    fo.write(line)
                    fo.flush()
                    ft.write(f"{time.time():.3f}\n")
                    ft.flush()
                return p.wait(), late.is_set()
            finally:
                timer.cancel()
                if p.poll() is None:
                    p.kill()
                    p.wait()
                self.child = None

    def tests(self, label):
        out = self.logs / f"{label}.tests"
        t = time.time()
        rc, late = self.spawn(self.box() + ["/bin/sh", "-c", f"exec 2>&1\n{self.cfg['test']}"], self.cfg["test_timeout"], out,
                              f"{out}.err")
        tail = "\n".join(x[:200] for x in out.read_text(errors="replace").splitlines()[-40:])
        return rc, late, tail or Path(f"{out}.err").read_text(errors="replace")[-600:], time.time() - t

    def relay_up(self):
        self.sock = Path(tempfile.mkdtemp(prefix="mrelay-"))
        self.fwd = subprocess.Popen([sys.executable, "-I", str(FWD), "unix-to-tcp", str(self.sock / "api.sock"), str(PORT)],
                                    start_new_session=True)
        for _ in range(50):
            if (self.sock / "api.sock").exists():
                return
            time.sleep(0.1)
        raise Stop("the local relay did not start", 6)

    def close(self):
        for p in (self.child, self.fwd):
            if p and p.poll() is None:
                p.kill()
                p.wait()
        if self.sock:
            shutil.rmtree(self.sock, ignore_errors=True)

    def agent(self, label, prompt):
        cfg = self.logs / "cfg" / label
        cfg.mkdir(parents=True, mode=0o700)
        out, t0 = self.logs / f"{label}.jsonl", time.time()
        start = ('python3 -I /opt/relay/fwd.py tcp-to-unix "$0" /opt/relay/sock/api.sock & i=0; '
                 'while ! python3 -I -c "import socket,sys;socket.create_connection((\'127.0.0.1\',int(sys.argv[1])),1)" "$0" '
                 '2>/dev/null; do i=$((i+1)); [ $i -gt 50 ] && exit 97; sleep 0.1; done; exec "$@"')
        # Any shell command is allowed: the sandbox, not the command filter, is what protects the host.
        rc, late = self.spawn(self.box(cfg) + ["/bin/sh", "-c", start, str(PORT), "claude", "-p", prompt, "--output-format",
                              "stream-json", "--verbose", "--permission-mode", "acceptEdits", "--max-turns", "150",
                              "--strict-mcp-config", "--allowedTools", "Edit(./**)", "Write(./**)", "Bash",
                              "--disallowedTools", "Agent", "WebFetch", "WebSearch"], self.cfg["step_timeout"], out, f"{out}.err")
        r = subprocess.run([sys.executable, "-I", str(RUNSTATS), str(out), "--started", str(t0)], capture_output=True, text=True)
        stats = json.loads(r.stdout) if r.returncode == 0 else {}
        return rc, late, round(time.time() - t0, 1), stats

    # ---------------------------------------------------------------- gate
    def progress(self):
        """The hand-off, without following a link the agent could have left there."""
        try:
            fd = os.open(self.notes / "PROGRESS.md", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except OSError:
            return ""
        with os.fdopen(fd, "rb") as f:
            return f.read(1 << 20).decode(errors="replace") if stat.S_ISREG(os.fstat(fd).st_mode) else ""

    def stage(self):
        """Stage everything the agent left and list (status, path) against the last accepted step."""
        for root, dirs, files in os.walk(self.work):
            for name in [n for n in dirs + files if n == ".git"]:   # a nested repository could carry its own config
                p = Path(root, name)
                shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
            dirs[:] = [d for d in dirs if d != ".git"]
        self.git("add", "-A")
        return self.changes("--cached", "HEAD")

    def changes(self, *revs):
        x = self.git("diff", "--name-status", "--no-renames", "-z", *revs).decode(errors="surrogateescape").split("\0")
        return list(zip(x[0::2], x[1::2]))

    def gate(self, label, n, title, rc, late):
        why, tail = [], ""
        if rc or late:
            why.append("the agent ran out of time" if late else f"the agent failed (exit {rc})")
        changed = self.stage()
        base_files = set(self.git("ls-tree", "-r", "--name-only", "-z", self.cfg["base"]).decode(errors="surrogateescape").split("\0"))
        outside = [p for _, p in changed if self.cfg["allow"] and not any(fnmatchcase(p, g) for g in self.cfg["allow"])]
        gone = [p for s, p in changed if s == "D" and p in base_files and TESTFILE.search(p)]
        if not changed:
            why.append("no file was changed")
        if outside:
            why.append("files outside the allowed scope were changed: " + ", ".join(outside[:20]))
        if gone:
            why.append("existing test files were deleted: " + ", ".join(gone[:20]))
        if changed and "(no tests)" not in title.lower() and not any(TESTFILE.search(p) for s, p in changed if s != "D"):
            why.append("no test was added or changed")
        if not re.search(rf"^#+ *(Step|Paso) +{n}\b", self.progress(), re.M | re.I):
            why.append(f".relay/PROGRESS.md has no '## Step {n}' entry")
        if self.key.encode() in self.git("diff", "--cached", "--binary", "HEAD") or self.key in self.progress():
            raise Stop("the server key appeared in the agent's files; nothing was accepted. Look at it before going on", 8)
        trc, tlate, detail, secs = self.tests(label)
        if trc:
            why.append("the tests ran out of time" if tlate else f"the tests fail (exit {trc})")
            tail = detail
        return why, tail, changed, secs

    # ---------------------------------------------------------------- run
    def go(self):
        steps = parse_plan((self.notes / "PLAN.md").read_text())
        done = int((self.run / "done").read_text())
        if done > len(steps):
            raise Stop("the plan has fewer steps than the ones already accepted", 2)
        self.server_ok()
        self.relay_up()
        for n, title in steps[done:]:
            why, tail = [], ""
            for attempt in range(1, self.cfg["tries"] + 1):
                k = sum(1 for _ in self.logs.glob(f"s{n}.*.jsonl")) + 1
                label = f"s{n}.{k}"
                prompt = f"{COMMON}\n\n{WORK.format(n=n)}"
                if why:
                    prompt += ("\n\nA previous attempt was rejected by the automatic gate; its work is still in the files. Fix exactly "
                               "this: " + "; ".join(why) + ".\n" + tail)
                self.server_ok()
                self.log(f"step {n}/{len(steps)} attempt {attempt}: {title}")
                rc, late, secs, stats = self.agent(label, prompt)
                why, tail, changed, tsecs = self.gate(label, n, title, rc, late)
                row = dict(step=n, title=title, attempt=label, accepted=not why, why=why, agent_s=secs, tests_s=round(tsecs, 1),
                           output=stats.get("output"), tools=stats.get("tools"), peak_context=stats.get("peak_context"))
                with open(self.logs / "attempts.jsonl", "a") as f:
                    f.write(json.dumps(row) + "\n")
                self.log(f"step {n} {'ACCEPTED' if not why else 'rejected: ' + '; '.join(why)} "
                         f"(agent {secs:.0f} s, tests {tsecs:.0f} s, {len(changed)} files)")
                if not why:
                    break
            if why:
                (self.logs / f"s{n}.rejected.patch").write_bytes(self.git("diff", "--cached", "--binary", "HEAD"))
                raise Stop(f"step {n} was rejected {self.cfg['tries']} times; the last try is in {self.logs}/s{n}.rejected.patch. "
                           f"Correct the plan, then: mistral-relay.py --resume {self.run} --plan <PLAN.md>", 1)
            self.git("commit", "-q", "--no-verify", "--no-gpg-sign", "-m", f"Step {n}: {title}")
            (self.run / "PROGRESS.accepted.md").write_text(self.progress())
            (self.run / "done").write_text(str(n))
        self.finish(steps)

    def finish(self, steps):
        base = self.cfg["base"]
        (self.run / "result.patch").write_bytes(self.git("diff", "--binary", base, "HEAD"))
        changed = self.changes(base, "HEAD")
        old_tests = [p for s, p in changed if s == "M" and TESTFILE.search(p)]
        rows = [json.loads(x) for x in open(self.logs / "attempts.jsonl")]
        files = "\n".join(f"- {s} {p}" for s, p in changed)
        (self.run / "REVIEW.md").write_text(f"""# Final review

Review the change in `{self.run}/result.patch` against `{self.notes}/PLAN.md`. Repository: `{self.cfg['repo']}`, base commit `{base}`.
A local model wrote it step by step; its notes are in `{self.run}/PROGRESS.accepted.md`. The project's tests pass after every step,
so look for what they do not catch:

1. Read the code against the plan, requirement by requirement. The author's notes are claims, not evidence.
2. Check limits and extremes: the last accepted and first rejected value, empty input, very large values, wrong types.
3. Check the new tests: introduce a few faults in a scratch copy, one at a time, and see whether a test fails.
4. Existing test files that were edited: {', '.join(old_tests) or 'none'}. Make sure none was weakened.
5. Duplicated or dead code, and anything the plan did not ask for.

Do not change the repository. Report defects with file, line and evidence, most serious first, then say if the patch can be applied.

Changed files:
{files}
""")
        self.log(f"DONE: {len(steps)} steps, {sum(not r['accepted'] for r in rows)} rejected attempts, "
                 f"{sum(r['agent_s'] for r in rows) / 60:.1f} min of agent, {len(changed)} files changed")
        if old_tests:
            self.log("existing test files edited, check them: " + ", ".join(old_tests))
        print(f"\nReview it in a normal Claude Code session (Opus):  Follow {self.run}/REVIEW.md\n"
              f"Then apply it:  git -C {self.cfg['repo']} apply --index {self.run}/result.patch")


def create(a):
    repo = Path(a.repo).expanduser().resolve()
    r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--show-toplevel", "HEAD"], capture_output=True, text=True)
    if r.returncode or Path(r.stdout.splitlines()[0]) != repo:
        raise Stop(f"{repo} is not the top folder of a Git repository with commits", 2)
    base = r.stdout.splitlines()[1]
    plan = Path(a.plan_file).expanduser().read_text()
    steps = parse_plan(plan)
    if (repo / ".relay").exists():
        raise Stop("the repository already has a .relay entry; the relay needs that name", 2)
    dirty = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout
    if dirty and not a.ignore_dirty:
        raise Stop("the repository has uncommitted changes, and the relay only sees the last commit. Commit them, or pass "
                   "--ignore-dirty", 2)
    for name in a.repo_ro:
        p = repo / name
        if Path(name).is_absolute() or p.is_symlink() or not p.is_dir() or repo not in p.resolve().parents or ".git" in p.parts:
            raise Stop(f"--repo-ro {name}: must be a real folder inside the repository", 2)
    env = dict(x.partition("=")[::2] for x in a.env)
    cfg = dict(repo=str(repo), base=base, test=a.test, allow=a.allow, repo_ro=a.repo_ro, env=env, tries=a.tries,
               ro=[check_mount(p) for p in a.ro], env_dirs=[check_mount(p) for p in a.env_dir],
               step_timeout=a.step_timeout * 60, test_timeout=a.test_timeout * 60)
    RUNS.mkdir(mode=0o700, exist_ok=True)
    run = RUNS / f"{repo.name}-{datetime.now():%Y%m%d-%H%M%S}"
    run.mkdir(mode=0o700)
    for d in ("work", "relay", "logs"):
        (run / d).mkdir()
    (run / "config.json").write_text(json.dumps(cfg, indent=1))
    (run / "done").write_text("0")
    (run / "relay/PLAN.md").write_text(plan)
    (run / "relay/PROGRESS.md").write_text("# Progress\n\n(No step done yet.)\n")
    (run / "PROGRESS.accepted.md").write_text("# Progress\n\n(No step done yet.)\n")
    (run / "relay/test").write_text(f"#!/bin/sh\n# the project's tests; extra arguments are passed on\ncd /work && {a.test} \"$@\"\n")
    (run / "relay/test").chmod(0o755)
    subprocess.run(["git", "clone", "-q", "--bare", "--no-hardlinks", str(repo), str(run / "git")], check=True)
    rel = Relay(run, cfg)
    rel.git("config", "core.bare", "false")
    rel.git("checkout", "-q", "-f", "--detach", base)
    print(f"Run folder: {run}\nPlan: {len(steps)} steps\n" + "\n".join(f"  {n}. {t}" for n, t in steps), flush=True)
    rc, late, tail, secs = rel.tests("base")
    if rc:
        shutil.rmtree(run)
        raise Stop(f"the tests must pass before the first step, and they {'ran out of time' if late else f'fail (exit {rc})'} in the "
                   f"sandbox. It has no network, GPU or ignored files: see --env-dir, --ro and --repo-ro.\n{tail}", 5)
    rel.log(f"the project's tests pass before the first step ({secs:.0f} s)")
    return rel


def reopen(a):
    run = Path(a.resume).expanduser().resolve()
    if run.parent != RUNS.resolve() or not (run / "config.json").is_file():
        raise Stop(f"not a run folder of this tool: {run}", 2)
    rel = Relay(run, json.loads((run / "config.json").read_text()))
    if a.plan:
        text = Path(a.plan).expanduser().read_text()
        parse_plan(text)
        (run / "relay/PLAN.md").write_text(text)
    rel.stage()                                  # drop what the unfinished step left; accepted steps are commits
    rel.git("reset", "-q", "--hard", "HEAD")
    p = run / "relay/PROGRESS.md"
    p.unlink(missing_ok=True)
    p.write_text((run / "PROGRESS.accepted.md").read_text())
    rel.log(f"RESUME after step {(run / 'done').read_text()}")
    return rel


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("repo", nargs="?")
    p.add_argument("plan_file", nargs="?", metavar="PLAN.md")
    p.add_argument("--test", help="command that runs the project's tests from its top folder")
    p.add_argument("--env-dir", action="append", default=[], help="environment to show read-only, its bin/ goes in PATH")
    p.add_argument("--ro", action="append", default=[], help="other folder to show read-only, such as a dataset")
    p.add_argument("--repo-ro", action="append", default=[], help="ignored folder of the repository to show, such as node_modules")
    p.add_argument("--env", action="append", default=[], metavar="K=V")
    p.add_argument("--allow", action="append", default=[], metavar="GLOB", help="only these files may change (* also matches /)")
    p.add_argument("--tries", type=int, default=3)
    p.add_argument("--step-timeout", type=int, default=45, metavar="MIN")
    p.add_argument("--test-timeout", type=int, default=15, metavar="MIN")
    p.add_argument("--ignore-dirty", action="store_true")
    p.add_argument("--check", action="store_true", help="check plan, sandbox and tests without calling the model")
    p.add_argument("--resume", metavar="RUN")
    p.add_argument("--plan", help="with --resume: replace the plan")
    a = p.parse_args()
    if not a.resume and not (a.repo and a.plan_file and a.test):
        p.error("repo, PLAN.md and --test are needed")
    if a.resume and (a.check or a.repo):
        p.error("--resume only takes --plan")
    if a.plan and not a.resume:
        p.error("--plan goes with --resume")
    os.umask(0o077)
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    rel = None
    try:
        RUNS.mkdir(mode=0o700, exist_ok=True)
        lock = open(RUNS / ".lock", "w")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop("another relay is running; the server takes one request at a time", 3)
        rel = reopen(a) if a.resume else create(a)
        if a.check:
            shutil.rmtree(rel.run)
            print("CHECK OK: nothing was sent to the model")
            return 0
        rel.go()
        return 0
    except Stop as e:
        print(f"mistral-relay: {e}", file=sys.stderr)
        return e.code
    except KeyboardInterrupt:
        print("\nmistral-relay: interrupted" + (f"; accepted steps are kept. Go on with --resume {rel.run}" if rel else ""),
              file=sys.stderr)
        return 130
    finally:
        if rel:
            rel.close()


if __name__ == "__main__":
    sys.exit(main())
