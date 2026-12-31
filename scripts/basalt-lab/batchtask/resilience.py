"""4J CPU-only calibration and abrupt controller exit during a live sandbox tool."""
import errno
import json
import multiprocessing
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

import integrated as i
from infrastructure import require, window, Abort
from observations import lease
from supervise import StandIn


class Faults(i.ProbeAPI):
    def do_POST(self):
        api = self.server
        api.deny = api.calls < {'two':2, 'three':3, 'control':3}.get(api.mode, 0)
        if api.mode == 'slow' and not api.calls:
            time.sleep(4)
        i.Synthetic.do_POST(self)
        api.report()


class Calibration(i.Integrated):
    def launch(self, owner, seconds):
        self.child = True
        self.proc = subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),self.mode],
                                     cwd=self.root, start_new_session=True, stdin=subprocess.DEVNULL)

    def read(self, name):
        record = super().read(name)
        if name == 'watch' and self.mode == 'control':
            return {}
        return record


def check(host, expected):
    info = host.read('api')
    port = info.pop('port')
    with socket.socket() as sock:
        sock.settimeout(.5)
        require(sock.connect_ex(('127.0.0.1',port)) == errno.ECONNREFUSED, 'listener')
    state = host.read('run/state.json')
    i.launch.checked_snapshot(host.root/'run',state)
    require(state['simulated'] and state['accepted'] == expected, 'snapshot')
    require(host.seen and not any(map(i.living, host.seen)), 'descendant')
    require(host.proc.returncode == (0 if state['closed'] else 143), 'exit')
    require(host.read('cleanup')['relays_removed'] == (5 if state['closed'] else 2), 'relay')
    return dict(**info, **i.Integrated.read(host,'watch'), closed=state['closed'])


def calibrate(root, mode):
    host = Calibration(root,mode,False)
    start = time.monotonic()
    try:
        window(host, 35)
        require(mode != 'three', 'unexpected success')
    except Abort as error:
        if mode != 'three' or str(error) != 'retry_limit':
            raise
    info = check(host, ['sql'] if mode == 'three' else list(i.launch.STEPS))
    require(info['denied'] == info.get('peak',0) == dict(two=2,three=3,control=3,slow=0)[mode],
            'retry count')
    require(host.prod == i.Double().prod and host.vacant(), 'restore')
    return dict(mode=mode, seconds=round(time.monotonic()-start,3), **info)


def controller(pipe, path):
    try:
        with lease(path):
            return
    except BlockingIOError:
        pass
    host = i.Double()
    def request(action):
        pipe.send(action)
        require(pipe.recv() == 'ok', 'guardian')
    def crash():
        request('tool')
        os._exit(73)
    host.faults.update(stop=lambda: request('stop'), launch=crash)
    window(host)


def guardian(root):
    ctx = multiprocessing.get_context('spawn')
    parent, child = ctx.Pipe()
    fixture = StandIn()
    host = i.Integrated(root,'deadline',False)
    proc = ctx.Process(target=controller,args=(child,root/'lease'))
    with parent, child:
        fixture.start()
        port = fixture.port
        try:
            proc.start()
            try:
                require(parent.poll(5) and parent.recv() == 'stop','contention')
                fixture.stop()
                require(fixture.offline(),'offline')
                parent.send('ok')
                require(parent.poll(5) and parent.recv() == 'tool','launch')
                host.launch('test',20)
                end = time.monotonic()+15
                while not host.sleeping and time.monotonic() < end:
                    require(host.poll('test',.1)[2] is None,'early exit')
                require(host.sleeping,'tool')
                parent.send('ok')
                proc.join(3)
                require(proc.exitcode == 73 and host.proc.poll() is None,'crash')
            finally:
                if proc.is_alive():
                    proc.kill()
                    proc.join()
                try:
                    host.cancel('test')
                finally:
                    if fixture.server is None:
                        fixture.start()
            require(fixture.port == port, 'port')
            i.telemetry.verify(port, fixture.key)
            check(host,['sql'])
            return dict(mode='crash',controller_exit=73,lock_contended=True,tool_active=True,
                        restored=True,accepted=['sql'],live_observed_remaining=0)
        finally:
            fixture.stop()


if __name__ == '__main__':
    i.verify_lock(check_private=False)
    if len(sys.argv) > 1:
        root = Path.cwd()
        require(root.parent == Path(tempfile.gettempdir()).resolve() and
                root.stat().st_uid == os.getuid() and not root.stat().st_mode & 0o077 and
                (root/'lease').is_file() and sys.argv[1] in ('two','three','control','slow'), 'worker')
        with patch.object(i,'ProbeAPI',Faults):
            try:
                raise SystemExit(0 if i.worker(sys.argv[1],False) else 1)
            except i.Interrupted:
                raise SystemExit(143)
    for scenario in ('crash','two','three','control','slow'):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with lease(root/'lease'):
                result = guardian(root) if scenario == 'crash' else calibrate(root,scenario)
                print(json.dumps(result), flush=True)
