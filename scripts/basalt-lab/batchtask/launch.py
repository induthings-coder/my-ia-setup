"""Batchtask public relay. Does not start an engine, change services or call the private judge."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time

from grade import HERE, PUBLIC, NODE, FILES, isolated, evaluate, cases
from package import START, prepare
from telemetry import CONTEXT, MODEL, IdentityError, execute, verify

RELAY = HERE.parent/'cvtask/fwd.py'
STEPS = dict(sql='winners.sql', sweep='sweep.cpp', summary='summary.ts', report='report.py')
FIXED = set(START)-set(FILES)
PROMPT = """Lee SPEC.md y schema.sql. Implementa únicamente {name} y añade pruebas en tests/.
Conserva las etapas anteriores. El agente de integración puede corregir los auxiliares
si demuestra el defecto. Usa /tmp para artefactos, elimina sweep antes de terminar.
Las pruebas finales se ejecutarán con python3 tests/run.py desde la raíz con ./sweep
ya compilado, árbol de solo lectura y /tmp escribible. Incluye tests/README.md al
terminar la integración. Los ejemplos son ilustrativos, resuelve el contrato general.
No uses red, credenciales ni servicios externos. No hagas commits."""


class Rejection(Exception):
    pass


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        status = 200
        body = {}
        if self.path == '/health':
            body = dict(service='basalt',status='ok',loaded=True,model=MODEL,
                        api_key=True,max_context=CONTEXT)
        elif self.path == '/v1/models':
            if self.headers.get('Authorization') != 'Bearer '+self.server.key:
                status = 401
            else:
                body = dict(data=[dict(id=MODEL,owned_by='basalt',status=dict(value='loaded'),
                                       meta=dict(n_ctx=CONTEXT))])
        else:
            status = 404
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *_):
        pass


@contextmanager
def endpoint(keyfile):
    if keyfile is not None:
        if (keyfile.name != 'key' or not keyfile.parent.name.endswith('.window')
                or keyfile.is_symlink() or not keyfile.is_file()
                or keyfile.stat().st_mode & 0o077 or keyfile.stat().st_uid != os.getuid()):
            raise ValueError('expected a private temporary window key')
        key = keyfile.read_text().strip()
        if len(key) < 32 or not key.isascii() or not key.isalnum():
            raise ValueError('invalid ephemeral lab key')
        yield 18080, key
        return
    with ThreadingHTTPServer(('127.0.0.1',0),Fixture) as server:
        server.key = secrets.token_hex(32)
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield server.server_port, server.key
        finally:
            server.shutdown()
            thread.join()


def manifest(work, key=''):
    entries = {}
    if set(os.listdir(work)) != set(START)|{'tests'}:
        raise Rejection('scope')
    if not stat.S_ISDIR((work/'tests').lstat().st_mode):
        raise Rejection('unsafe')
    total = 0
    for i, path in enumerate(work.rglob('*')):
        info = path.lstat()
        if i >= 200:
            raise Rejection('size')
        rel = path.relative_to(work).as_posix()
        if key and key in rel:
            raise Rejection('credential')
        if stat.S_ISDIR(info.st_mode) and rel.split('/')[0] == 'tests':
            continue
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise Rejection('unsafe')
        total += info.st_size
        if info.st_size > 1_000_000 or total > 5_000_000:
            raise Rejection('size')
        data = path.read_bytes()
        if key and key.encode() in data:
            raise Rejection('credential')
        if rel in FIXED and data != (PUBLIC/rel).read_bytes():
            raise Rejection('scope')
        entries[rel] = hashlib.sha256(data).hexdigest()
    return entries


def public_checks(work, step):
    inputs, expected = zip(*cases(True)['report'])
    events = inputs[0]['events']
    fields = 'tenant job attempt start end status tokens'.split()
    winners = [[events[i][k] for k in fields] for i in [3,1,2]]
    rows = [{k:v for k,v in row.items() if k != 'rate'} for row in reversed(expected[0])]
    checks = {
        'sql': [(inputs[0],winners),(inputs[1],[])],
        'sweep': [([(7,12)],[5,1]), ([(4,9),(2,5)],[7,2]), ([],[0,0])],
        'summary': [(rows,expected[0]),([],[])],
        'report': list(zip(inputs,expected)),
    }
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)/'copy'
        shutil.copytree(work,root)
        shutil.copyfile(HERE/'sql_driver.py',root/'sql_driver.py')
        for stage, tests in checks.items():
            try:
                if stage == 'sweep':
                    build = Path(tmp)/'build'
                    build.mkdir()
                    isolated(root,['g++','-std=c++20','-O2','sweep.cpp','-o','/build/sweep'],build=build)
                    binary = build/'sweep'
                    if not stat.S_ISREG(binary.lstat().st_mode):
                        raise Rejection('build')
                    shutil.copyfile(binary,root/'sweep')
                    (root/'sweep').chmod(0o700)
                if evaluate(root,stage,tests) != len(tests):
                    raise Rejection(stage)
            except (RuntimeError, ValueError, RecursionError, OSError):
                raise Rejection(stage) from None
            if stage == step:
                break
        if step == 'report':
            for name in ('README.md','run.py'):
                path = root/'tests'/name
                if not path.is_file() or not path.read_bytes().strip():
                    raise Rejection('tests')
            (root/'sql_driver.py').unlink()
            try:
                isolated(root,['python3','tests/run.py'])
            except (RuntimeError, ValueError):
                raise Rejection('tests') from None


def agent(work, step, key, port, simulated, fault, timeout, counters):
    verify(port,key)
    with tempfile.TemporaryDirectory() as tmp:
        sock = Path(tmp)/'api.sock'
        relay = subprocess.Popen(['python3','-I',str(RELAY),'unix-to-tcp',str(sock),str(port)],
                                 stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if sock.is_socket():
                    break
                time.sleep(.02)
            else:
                raise Rejection('relay')
            binary = HERE/'simulator.py' if simulated else (Path.home()/'.local/bin/claude').resolve()
            cmd = ['bwrap','--unshare-all','--die-with-parent','--new-session','--clearenv',
                   '--ro-bind','/usr','/usr','--symlink','usr/bin','/bin','--symlink','usr/lib','/lib',
                   '--symlink','usr/lib64','/lib64','--dev','/dev','--proc','/proc','--tmpfs','/tmp',
                   '--ro-bind',str(NODE),'/opt/bin/node','--ro-bind',str(binary),'/opt/bin/agent',
                   '--ro-bind',str(RELAY),'/opt/fwd.py','--ro-bind',tmp,'/relay',
                   '--bind',str(work),'/g','--chdir','/g']
            env = dict(PATH='/opt/bin:/usr/bin:/bin',HOME='/tmp',LANG='C.UTF-8',
                       ANTHROPIC_BASE_URL='http://127.0.0.1:18080',CLAUDE_CONFIG_DIR='/tmp/cfg',
                       ANTHROPIC_MODEL='claude-sonnet-4-6',DISABLE_AUTOUPDATER='1',DISABLE_TELEMETRY='1',
                       CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1',API_TIMEOUT_MS='1200000',
                       CLAUDE_CODE_AUTO_COMPACT_WINDOW='150000',CLAUDE_CODE_MAX_OUTPUT_TOKENS='32000',
                       PYTHONDONTWRITEBYTECODE='1')
            for k,v in env.items():
                cmd.extend(['--setenv',k,v])
            cmd.extend(['/bin/sh','-ec','''
                read -r ANTHROPIC_AUTH_TOKEN
                export ANTHROPIC_AUTH_TOKEN
                python3 -I /opt/fwd.py tcp-to-unix 18080 /relay/api.sock &
                i=0
                until python3 -I -c 'import socket;socket.create_connection(("127.0.0.1",18080),1).close()' 2>/dev/null; do
                    i=$((i+1)); [ "$i" -lt 50 ] || exit 97; sleep .05
                done
                exec "$@"
            ''','agent'])
            if simulated:
                cmd.extend(['python3','-I','/opt/bin/agent',step,fault])
            else:
                cmd.extend(['agent','-p',PROMPT.format(name=STEPS[step]),'--permission-mode','acceptEdits',
                            '--output-format','stream-json','--verbose','--max-turns','120','--strict-mcp-config','--allowedTools','Read','Edit(./**)',
                            'Write(./**)','Bash','--disallowedTools','Agent','WebFetch','WebSearch'])
            try:
                rc = execute(cmd,key,timeout,counters)
            except subprocess.TimeoutExpired:
                raise Rejection('timeout') from None
            if rc:
                raise Rejection('agent')
            if counters['results'] != 1 or not counters['success']:
                raise Rejection('client_result')
        finally:
            relay.terminate()
            relay.wait(timeout=5)


def fingerprint():
    digest = hashlib.sha256()
    for path in [Path(__file__), HERE/'grade.py', HERE/'package.py', HERE/'simulator.py',
                 HERE/'sql_driver.py', HERE/'RUBRIC.md', HERE/'telemetry.py', HERE/'supervise.py',
                 HERE/'finish.py', HERE/'freeze.py', RELAY, *(PUBLIC/name for name in START)]:
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def write_state(root, state):
    temp = root/'state.tmp'
    temp.write_text(json.dumps(state,indent=2)+'\n')
    temp.replace(root/'state.json')


def record(root, **fields):
    with (root/'attempts.ndjson').open('a') as log:
        print(json.dumps(fields),file=log)


def checked_snapshot(root, state):
    steps = state['accepted']
    if steps != list(STEPS)[:len(steps)] or state['closed'] != (steps == list(STEPS)):
        raise ValueError('bad step sequence')
    name = state['snapshot']
    if not (re.fullmatch(steps[-1]+r'-[0-9a-f]{10}',name) if steps else name == 'base'):
        raise ValueError('bad checkpoint name')
    path = root/name
    if path.is_symlink() or manifest(path) != state['hashes']:
        raise ValueError('checkpoint mismatch')
    return path


def launch(root, resume=False, keyfile=None, faults=None, timeout=900, tries=2):
    root = root.resolve()
    if root.is_relative_to(HERE.parents[2]) or root.is_relative_to(Path.home()/'strata-poc'):
        raise ValueError('keep runs outside the project, weights and private material')
    simulated = keyfile is None
    if keyfile and (faults or not (Path.home()/'.local/bin/claude').is_file()):
        raise ValueError('invalid lab agent configuration')
    if not simulated and not resume:
        from freeze import verify_lock
        verify_lock(check_private=False)
    if not resume:
        root.mkdir(mode=0o700)
    if root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077:
        raise ValueError('a private run directory is required')
    with (root/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not resume:
            prepare(root/'base')
            state = dict(simulated=simulated, protocol=fingerprint(), accepted=[],
                         snapshot='base', hashes=manifest(root/'base'), closed=False)
            write_state(root,state)
        state = json.loads((root/'state.json').read_text())
        if state['closed'] or state['simulated'] != simulated or state['protocol'] != fingerprint():
            raise ValueError('closed run or changed protocol')
        checked_snapshot(root,state)
        if not simulated and resume:
            from freeze import verify_lock
            verify_lock(check_private=False)
        with endpoint(keyfile) as (port,key):
            for step,name in list(STEPS.items())[len(state['accepted']):]:
                for attempt in range(tries):
                    fault = (faults or {}).get((step,attempt),'none')
                    start = time.monotonic()
                    result = 'interrupted'
                    elapsed = None
                    counters = {}
                    checks = None
                    try:
                        with tempfile.TemporaryDirectory(dir=root) as scratch:
                            work = Path(scratch)/'work'
                            shutil.copytree(root/state['snapshot'],work)
                            agent_start = time.monotonic()
                            try:
                                agent(work,step,key,port,simulated,fault,timeout,counters)
                            finally:
                                elapsed = round(time.monotonic()-agent_start,3)
                            hashes = manifest(work,key)
                            if step != 'report' and any(hashes[f] != state['hashes'][f]
                                                       for f in FILES if f != name):
                                raise Rejection('ownership')
                            checking = time.monotonic()
                            try:
                                public_checks(work,step)
                            finally:
                                checks = round(time.monotonic()-checking,3)
                            if manifest(work,key) != hashes:
                                raise Rejection('changed')
                            dest = step+'-'+secrets.token_hex(5)
                            work.rename(root/dest)
                            state.update(snapshot=dest,hashes=hashes,closed=step=='report')
                            state['accepted'].append(step)
                            write_state(root,state)
                            result = 'accepted'
                    except IdentityError:
                        result = 'identity'
                        return False
                    except Rejection as error:
                        result = str(error)
                    finally:
                        record(root,step=step,result=result,agent_s=elapsed,checks_s=checks,client=counters,
                               wall_s=round(time.monotonic()-start,3))
                    if result == 'accepted':
                        break
                else:
                    return False
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run', type=Path)
    parser.add_argument('--resume',action='store_true')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--simulate',action='store_true')
    mode.add_argument('--authorised-lab-key',type=Path)
    parser.add_argument('--stall',choices=STEPS,help='simulate a stalled stage')
    parser.add_argument('--global-seconds',type=int,default=2700)
    args = parser.parse_args()
    if args.global_seconds < 1 or (args.stall and not args.simulate):
        parser.error('invalid deadline or simulation option')
    os.umask(0o077)
    signal.signal(signal.SIGTERM,lambda *_: sys.exit(143))
    signal.signal(signal.SIGALRM,lambda *_: sys.exit(124))
    signal.alarm(args.global_seconds)
    try:
        faults = {(args.stall,0):'timeout'} if args.stall else None
        ok = launch(args.run,args.resume,args.authorised_lab_key,faults)
    finally:
        signal.alarm(0)
    print('closed' if ok else 'incomplete')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
