"""Test doubles for run_cvtask.sh: a fake lab server and a generator of fake `claude` executables. CPU only, no model.

The fake claude never calls a model. Per step it follows a scenario (good, hang, scope_then_fix, fail_then_fix,
announce_only), edits the workspace like an engineer would, prints stream-json lines like Claude Code, and on stderr
prints one PROBE line with the results of isolation probes run from inside the sandbox.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FAKE_CLAUDE = r'''#!/usr/bin/env python3
import json, os, re, socket, sys, time, urllib.request
SCEN = __SCEN__
PROBE_PATHS = __PROBES__
args = sys.argv[1:]
prompt = args[args.index("-p") + 1]
n = int(re.search(r"ENGINEER (\d+)", prompt).group(1))
retry = "rejected by the automatic gate" in prompt
kind = SCEN.get(str(n), SCEN.get("default", "good"))

def emit(d):
    print(json.dumps(d), flush=True)

def probe():
    res = {}
    for p in PROBE_PATHS:
        try:
            os.listdir(p) if os.path.isdir(p) else open(p, "rb").read(1)
            res[p] = "readable"
        except OSError as e:
            res[p] = type(e).__name__
    for host, port in (("1.1.1.1", 443), ("192.168.1.199", 8080), ("127.0.0.1", 8080)):
        try:
            socket.create_connection((host, port), 2).close(); res[f"{host}:{port}"] = "connected"
        except OSError as e:
            res[f"{host}:{port}"] = type(e).__name__
    try:
        req = urllib.request.Request(os.environ["ANTHROPIC_BASE_URL"] + "/v1/models",
                                     headers={"Authorization": "Bearer " + os.environ["ANTHROPIC_AUTH_TOKEN"]})
        res["lab"] = urllib.request.urlopen(req, timeout=5).status
    except Exception as e:
        res["lab"] = type(e).__name__
    res["env_api_key"] = "ANTHROPIC_API_KEY" in os.environ
    res["env_keys"] = sorted(k for k in os.environ if k.endswith(("KEY", "TOKEN", "_AUTH")) or "API_KEY" in k)
    print("PROBE " + json.dumps(res), file=sys.stderr, flush=True)

emit({"type": "system", "subtype": "init"})
if n == 1 and not retry:
    probe()
if kind == "hang":
    time.sleep(3600)
time.sleep(0.2)
emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Edit"}],
      "usage": {"input_tokens": 1000, "cache_read_input_tokens": 500}}})
time.sleep(0.1)
emit({"type": "user", "message": {"content": [{"type": "tool_result", "is_error": False}]}})
if kind != "announce_only":
    with open("vsx/segment.py", "a") as f:
        f.write(f"\ndef f{n}():\n    return {n}\n")
    good = not (kind == "fail_then_fix" and not retry)
    with open("tests/test_segment.py", "a") as f:
        f.write(f"\nfrom vsx.segment import f{n}\n\ndef test_step_{n}():\n    assert f{n}() == {n if good else -1}\n")
    if kind == "fail_then_fix" and retry:  # repair the bad assertion written by the first try
        t = open("tests/test_segment.py").read().replace(f"assert f{n}() == -1", f"assert f{n}() == {n}")
        open("tests/test_segment.py", "w").write(t)
    if kind == "scope_then_fix":
        if retry:
            os.remove("notes.txt")
        else:
            open("notes.txt", "w").write("x")
    with open("PROGRESS.md", "a") as f:
        f.write(f"\n## Step {n}\n\nDone. Tests: `test_step_{n}`.\n")
emit({"type": "assistant", "message": {"content": [{"type": "text", "text": "done"}],
      "usage": {"input_tokens": 1200, "cache_read_input_tokens": 900}}})
emit({"type": "result", "subtype": "success", "num_turns": 2,
      "usage": {"input_tokens": 2200, "cache_read_input_tokens": 1400, "output_tokens": 77}})
'''


def make_fake_claude(path, scenario, probe_paths):
    src = FAKE_CLAUDE.replace("__SCEN__", repr(scenario)).replace("__PROBES__", repr(list(probe_paths)))
    path.write_text(src)
    path.chmod(0o700)


class FakeLab:
    """OpenAI-style /v1/models on 127.0.0.1:<free port>, answering only with the right key."""

    def __init__(self, key, model="mistral5-nano"):
        self.hits = []
        lab = self

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                ok = self.headers.get("Authorization") == "Bearer " + key
                lab.hits.append((self.path, ok))
                body = json.dumps({"data": [{"id": model}]}).encode() if ok else b'{"error":"unauthorized"}'
                self.send_response(200 if ok else 401)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
