"""4I CPU experiment. No production adapter, credentials, or configurable endpoint."""
from contextlib import contextmanager
from dataclasses import replace
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import errno
import subprocess
import sys
import tempfile
import threading
import time
from unittest.mock import patch

from client_rehearsal import Synthetic, MARKER
from freeze import verify_lock
from infrastructure import window, Abort, require
from observations import lease
import launch
import telemetry
from test_infrastructure import Double


class ProbeAPI(Synthetic):
    def do_POST(self):
        api = self.server
        api.deny = api.mode == 'persistent' or (api.mode == 'transient' and api.calls == 0)
        super().do_POST()
        api.report()

    def reply(self, body, status=200, stream=False):
        api = self.server
        if status == 401:
            api.denials += 1
        if stream and api.mode in ('signal', 'deadline', 'loss'):
            for event in body:
                block = event.get('content_block', {})
                if block.get('name') == 'Write':
                    block['name'] = 'Bash'
                delta = event.get('delta', {})
                if delta.get('type') == 'input_json_delta':
                    delta['partial_json'] = json.dumps(dict(command='sleep 30'))
        super().reply(body, status, stream)


def publish(path, fields):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(fields))
    tmp.replace(path)


class Watch:
    """Observe the same stream read by the frozen client. Never save raw events."""
    def __init__(self, path):
        self.path = path
        self.streak = self.total = self.peak = 0

    def observe(self, event):
        if not isinstance(event, dict):
            return
        if event.get('subtype') == 'api_retry':
            self.streak += 1
            self.total += 1
            self.peak = max(self.peak, self.streak)
        elif event.get('type') == 'assistant' and not event.get('error'):
            self.streak = 0
        else:
            return
        publish(self.path, dict(streak=self.streak, retries=self.total, peak=self.peak))

    def wrap(self, pipe):
        class Tee:
            partial = False

            def readline(inner, size):
                data = pipe.readline(size)
                if data and not inner.partial and len(data) <= telemetry.MAX_LINE:
                    try:
                        self.observe(json.loads(data))
                    except (ValueError, RecursionError):
                        pass
                inner.partial = bool(data and not data.endswith(b'\n'))
                return data
        return Tee()


class Interrupted(BaseException):
    pass


def worker(mode, resume):
    # This subprocess runs only in the parent's private temporary directory.
    def interrupt(*_):
        raise Interrupted

    signal.signal(signal.SIGTERM, interrupt)
    watch = Watch(Path('watch'))
    consume = telemetry.Client.consume
    original = launch.agent
    relays = []

    def track(cmd, *args):
        path = Path(cmd[cmd.index('/relay')-1])/'api.sock'
        require(path.is_socket(), 'relay missing')
        relays.append(path)
        return telemetry.execute(cmd, *args)

    @contextmanager
    def endpoint(keyfile):
        require(keyfile is None, 'fixture only')
        with ThreadingHTTPServer(('127.0.0.1', 0), ProbeAPI) as api:
            api.key = secrets.token_hex(32)
            api.mode = mode
            api.sent = api.confirmed = False
            api.calls = api.streams = api.denials = 0
            api.report = lambda: publish(Path('api'), dict(port=api.server_port, calls=api.calls,
                                                           denied=api.denials, confirmed=api.confirmed))
            api.report()
            thread = threading.Thread(target=api.serve_forever, args=(.05,), daemon=True)
            thread.start()
            try:
                yield api.server_port, api.key
            finally:
                api.shutdown()
                thread.join()

    def exercise(work, step, key, port, simulated, fault, timeout, counters):
        if step == 'sweep':
            with patch.object(telemetry.Client, 'consume',
                              lambda client, pipe: consume(client, watch.wrap(pipe))):
                original(work, step, key, port, False, '', 40, counters)
            require((work/'tests/probe.py').read_text() == MARKER, 'marker')
            require(json.loads(Path('api').read_text())['confirmed'], 'tool')
            counters = {}
        original(work, step, key, port, True, fault, timeout, counters)

    with (patch.object(launch, 'endpoint', endpoint), patch.object(launch, 'agent', exercise),
          patch.object(launch, 'execute', track)):
        try:
            return launch.launch(Path('run'), resume=resume, tries=1, timeout=15)
        finally:
            require(relays and all(not path.parent.exists() for path in relays), 'relay cleanup')
            publish(Path('cleanup'), dict(relays_removed=len(relays)))


def tree(pid):
    pending = [pid]
    seen = set()
    while pending:
        p = pending.pop()
        if p in seen:
            continue
        seen.add(p)
        for file in Path(f'/proc/{p}/task').glob('*/children'):
            try:
                pending.extend(map(int, file.read_text().split()))
            except OSError:
                pass
    return seen


def living(pid):
    try:
        return Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()[0] != 'Z'
    except OSError:
        return False


class Integrated(Double):
    def __init__(self, root, mode, resume):
        super().__init__()
        self.root, self.mode, self.resume = root, mode, resume
        self.seen = set()
        self.sleeping = False
        self.proc = None
        self.now = time.monotonic

    def read(self, name):
        path = self.root/name
        return json.loads(path.read_text()) if path.exists() else {}

    def launch(self, owner, seconds):
        super().launch(owner, seconds)
        for name in ('api', 'watch', 'cleanup'):
            (self.root/name).unlink(missing_ok=True)
        self.proc = subprocess.Popen([sys.executable, '-B', str(Path(__file__).resolve()),
                                      '--worker', self.mode, str(int(self.resume))], cwd=self.root,
                                     start_new_session=True, stdin=subprocess.DEVNULL)

    def poll(self, owner, seconds):
        end = self.now()+seconds
        while self.now() < end and self.proc.poll() is None:
            current = tree(self.proc.pid)
            self.seen.update(current)
            for pid in current:
                try:
                    if Path(f'/proc/{pid}/comm').read_text().strip() == 'sleep':
                        # Exclude short relay startup sleeps.
                        if Path(f'/proc/{pid}/cmdline').read_bytes() == b'sleep\x0030\x00':
                            self.sleeping = True
                except OSError:
                    pass
            if self.read('watch').get('peak', 0) >= 3:
                raise Abort('retry_limit')
            if self.sleeping and self.mode == 'signal':
                self.proc.terminate()
                self.proc.wait(timeout=5)
                raise Abort('signal')
            if self.sleeping and self.mode == 'loss':
                self.lab = replace(self.lab, authenticated_health=False)
                break
            time.sleep(.04)
        return 8000, 2048, self.proc.poll()

    def closed(self, owner):
        state = self.read('run/state.json')
        launch.checked_snapshot(self.root/'run', state)
        return state['closed'] and state['simulated']

    def cancel(self, owner):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid, signal.SIGKILL)
                self.proc.wait()
                raise Abort('forced')
        super().cancel(owner)


def run(root, mode, resume=False):
    host = Integrated(root, mode, resume)
    start = time.monotonic()
    reason = 'closed'
    try:
        window(host, 5 if mode == 'deadline' else 25)
    except Abort as exc:
        reason = str(exc)
    elapsed = round(time.monotonic()-start, 3)
    api = host.read('api')
    port = api.pop('port')
    with socket.socket() as sock:
        sock.settimeout(.5)
        require(sock.connect_ex(('127.0.0.1', port)) == errno.ECONNREFUSED, 'listener')
    require(host.seen and not any(map(living, host.seen)), 'remaining processes')
    require(host.prod == Double().prod and host.vacant() and not host.child, 'restore')
    state = host.read('run/state.json')
    launch.checked_snapshot(root/'run', state)
    require(state['simulated'] and state['protocol'] == launch.fingerprint(), 'protocol')
    expected = dict(persistent='retry_limit', transient='closed', loss='engine',
                    deadline='deadline', signal='signal')[mode]
    watch = host.read('watch')
    cleanup = host.read('cleanup')
    require(cleanup.get('relays_removed') == (4 if resume else 2), 'relay count')
    require(host.proc.returncode == (0 if resume else 143), 'child exit')
    result = dict(mode=mode, reason=reason, seconds=elapsed, accepted=state['accepted'],
                  resumed=resume, observed_processes=len(host.seen), sleep_seen=host.sleeping,
                  restored=True, listener_closed=True, live_remaining=0, **api, **watch, **cleanup)
    require(reason == expected and state['closed'] == (expected == 'closed'), 'outcome')
    if mode == 'transient':
        require(api['denied'] == 1 and api['confirmed'] and watch['peak'] == 1
                and watch['streak'] == 0, 'transient')
    else:
        require(state['accepted'] == ['sql'] and 'tests/probe.py' not in state['hashes'], 'rollback')
        if mode == 'persistent':
            require(api['denied'] >= 3 and watch['peak'] >= 3, 'persistent')
        else:
            require(host.sleeping, 'missing tool')
    print(json.dumps(result), flush=True)
    return state


def main():
    verify_lock(check_private=False)
    for mode in ('persistent', 'signal', 'loss', 'deadline'):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with lease(root/"lease"):
                state = run(root, mode)
            if mode == 'persistent':
                with lease(root/"lease"):
                    final = run(root, 'transient', True)
                require(final['hashes']['winners.sql'] == state['hashes']['winners.sql'], 'sql')
                attempts = (root/'run/attempts.ndjson').read_text().splitlines()
                require([json.loads(x)['step'] for x in attempts] ==
                        ['sql','sweep','sweep','summary','report'], 'resume')


if __name__ == '__main__':
    if len(sys.argv) == 1:
        main()
    else:
        require(len(sys.argv) == 4 and sys.argv[1] == '--worker' and
                sys.argv[2] in ('persistent', 'transient', 'signal', 'loss', 'deadline') and
                sys.argv[3] in ('0', '1'), 'internal arguments')
        root = Path.cwd()
        require(root.parent == Path(tempfile.gettempdir()).resolve() and
                root.stat().st_uid == os.getuid() and not root.stat().st_mode & 0o077 and
                (root/'lease').is_file(), 'private temporary directory')
        verify_lock(check_private=False)
        try:
            raise SystemExit(0 if worker(sys.argv[2], bool(int(sys.argv[3]))) else 1)
        except Interrupted:
            raise SystemExit(143)
