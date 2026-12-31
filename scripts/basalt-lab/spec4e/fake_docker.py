#!/usr/bin/env python3
"""Test double for docker, systemctl, sudo, ss, curl and awk (chosen by its own name). Never reaches the real programs.
State lives in $FAKE_STATE. `docker run` starts a small HTTP server on 127.0.0.1:18080 that imitates the lab engine."""
import json, os, signal, subprocess, sys, time
from pathlib import Path
S = Path(os.environ['FAKE_STATE']); me = Path(sys.argv[0]).name; a = sys.argv[1:]
with (S/'calls').open('a') as f:
    print(me, *a[:3], file=f)
PROD, LAB = S/'prod', S/'lab.json'

def serve(folder, keyfile):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    key = Path(keyfile).read_text().strip(); cfg = json.loads((folder/'basalt_config.json').read_text())['models'][0]
    s3 = cfg.get('spec') == 3
    log = folder/'.cache/basalt/x/engine.log'; log.parent.mkdir(parents=True)
    log.write_text(f"VRAM expert tier 7.0 GiB, 78 of 512 experts per layer (15%); CPU pool {cfg.get('pool-workers', 26)} workers\n"
                   f"context 262144, fp8 KV, MTP drafts {2 if s3 else 3}\n" + ('' if s3 else 'expert pool: 17 active workers (measured)\n'))
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            self.send_response(200); self.end_headers()
            self.wfile.write(json.dumps(dict(loaded=True, api_key=True, max_context=262144, data=[dict(id='mistral5-nano')])).encode())
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            if self.headers['Authorization'] != 'Bearer '+key or os.environ.get('FAKE_FAIL'):
                self.send_response(500); self.end_headers(); return
            self.send_response(200); self.end_headers()
            def ev(d): self.wfile.write(b'data: '+json.dumps(d).encode()+b'\n'); self.wfile.flush()
            code = Path(os.environ['FAKE_GAPS']).read_text() if body['max_tokens'] == 8192 else 'x'
            ev(dict(choices=[dict(delta=dict(content='#\n'))])); time.sleep(.01 if s3 else .02)
            ev(dict(choices=[dict(delta=dict(content=code), finish_reason='stop')]))
            ev(dict(choices=[], usage=dict(prompt_tokens=len(str(body['messages'])), completion_tokens=11), timings=dict(draft_n=10, draft_n_accepted=6)))
    ThreadingHTTPServer(('127.0.0.1', 18080), H).serve_forever()

if me == 'sudo':
    a = a[1:] if a[0] == '-n' else a
    if a == ['true']: sys.exit(0)
    me, a = a[0], a[1:]
if me in ('awk', 'curl') and not any(x in ' '.join(a) for x in ('MemAvailable', ':8080')):
    os.execv('/usr/bin/'+me, [me, *a])   # everything but the free-RAM reading and production
if me == 'awk':
    print(os.environ['FAKE_RAM'])
elif me == 'systemctl':
    if a[0] in ('stop', 'start'):
        PROD.write_text(a[0]); sys.exit(0)
    print('enabled' if a[0] == 'is-enabled' else 'active' if PROD.read_text() == 'start' else 'inactive')
elif me == 'curl':
    up = PROD.read_text() == 'start'; line = ' '.join(a)
    if 'http_code' in line: print(401 if up else 0, end='')
    elif 'health' in line: print(json.dumps(dict(max_context=262144, api_key=True)) if up else '')
    elif up: print(json.dumps(dict(choices=[dict(message=dict(content='391'))])))
elif me == 'docker':
    if a[0] == 'serve': serve(Path(a[1]), a[2])
    elif a[0] == 'inspect': print({'{{.Id}}': 'p'*64, '{{.Config.Image}}': 'basalt:0.12.0', '{{.Image}}': 'img'}[a[2]])
    elif a[0] == 'container': sys.exit(0 if LAB.exists() else 1)
    elif a[0] == 'run':
        assert PROD.read_text() == 'stop' and not LAB.exists(), 'two engines at once'
        vol = [a[i+1].split(':') for i, x in enumerate(a) if x == '-v']
        data = next(v[0] for v in vol if v[1] == '/data'); key = next(v[0] for v in vol if v[1] == '/run/labkey')
        Path(a[a.index('--cidfile')+1]).write_text('f'*64)
        p = subprocess.Popen([sys.argv[0], 'serve', data, key], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        LAB.write_text(json.dumps(p.pid))
    elif a[0] == 'stop': os.kill(json.loads(LAB.read_text()), signal.SIGKILL); time.sleep(.2)
    elif a[0] == 'rm': LAB.unlink()
