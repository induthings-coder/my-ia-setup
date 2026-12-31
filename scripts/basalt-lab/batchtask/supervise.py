"""CPU rehearsal only. No Docker, systemd, GPU, real client or production endpoints."""
import argparse
import json
import os
from pathlib import Path
import resource
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
from http.server import ThreadingHTTPServer

from launch import Fixture, HERE, STEPS, checked_snapshot, fingerprint
from telemetry import verify


class StandIn:
    """Stop and rebind an authenticated disposable HTTP listener on loopback."""
    def __init__(self):
        self.port = 0
        self.key = secrets.token_hex(32)
        self.server = None

    def start(self):
        self.server = ThreadingHTTPServer(('127.0.0.1',self.port),Fixture)
        self.port = self.server.server_port
        self.server.key = self.key
        self.thread = threading.Thread(target=self.server.serve_forever,args=(.05,),daemon=True)
        self.thread.start()
        verify(self.port,self.key)

    def stop(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.thread.join()
            self.server = None

    def offline(self):
        with socket.socket() as sock:
            sock.settimeout(.5)
            return sock.connect_ex(('127.0.0.1',self.port)) != 0


def sample(pid):
    """Linux process tree, including children started from worker threads."""
    seen, pending, rss = set(), [pid], 0
    while pending:
        p = pending.pop()
        if p in seen:
            continue
        seen.add(p)
        root = Path('/proc')/str(p)
        try:
            for line in (root/'status').read_text().splitlines():
                if line.startswith('VmRSS:'):
                    rss += int(line.split()[1])
            for children in (root/'task').glob('*/children'):
                pending.extend(int(x) for x in children.read_text().split())
        except (FileNotFoundError,ProcessLookupError,PermissionError):
            continue
    return rss,len(seen)


def stop_child(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL)
            proc.wait()


def supervise(root, seconds=60, resume=False, stall=None, service=None):
    if seconds < 1 or stall not in (*STEPS,None):
        raise ValueError('invalid scenario')
    root = root.resolve()
    if not resume:
        root.mkdir(mode=0o700)
    elif not (root/'run/state.json').is_file():
        raise ValueError('missing simulation')
    if root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077:
        raise ValueError('a private simulation directory is required')
    if resume:
        state = json.loads((root/'run/state.json').read_text())
        if not state['simulated'] or state['closed'] or state['protocol'] != fingerprint():
            raise ValueError('cannot resume this simulation')
        checked_snapshot(root/'run',state)
    service = service or StandIn()
    report = dict(protocol=fingerprint(), simulated=True, resume=resume, deadline_s=seconds,
                  reason='error', offline=False, restored=False, samples=0,
                  peak_tree_rss_kib=0, peak_processes=0)
    cmd = [sys.executable,'-B',str(HERE/'launch.py'),'--simulate',str(root/'run'),
           '--global-seconds',str(seconds)]
    if resume:
        cmd.append('--resume')
    if stall:
        cmd.extend(['--stall',stall])
    cancelled = threading.Event()
    signals = (signal.SIGINT,signal.SIGTERM)
    handlers = {sig:signal.signal(sig,lambda *_:cancelled.set()) for sig in signals}
    proc = None
    try:
        service.start()
        service.stop()
        start = time.monotonic()
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        try:
            report['offline'] = service.offline()
            if not report['offline']:
                raise RuntimeError('stand-in still active')
            proc = subprocess.Popen(cmd, start_new_session=True, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            while proc.poll() is None:
                rss,count = sample(proc.pid)
                report['samples'] += 1
                report['peak_tree_rss_kib'] = max(rss,report['peak_tree_rss_kib'])
                report['peak_processes'] = max(count,report['peak_processes'])
                if cancelled.is_set() or time.monotonic()-start >= seconds:
                    report['reason'] = 'cancelled' if cancelled.is_set() else 'deadline'
                    break
                cancelled.wait(.05)
            else:
                report['reason'] = {0:'finished',124:'deadline'}.get(proc.returncode,'failed')
        finally:
            try:
                if proc is not None:
                    stop_child(proc)
                    report['returncode'] = proc.returncode
            finally:
                report['elapsed_s'] = round(time.monotonic()-start,3)
                after = resource.getrusage(resource.RUSAGE_CHILDREN)
                report['child_cpu_s'] = round((after.ru_utime+after.ru_stime) -
                                              (before.ru_utime+before.ru_stime),3)
                try:
                    service.start()
                    report['restored'] = True
                except Exception:
                    report['reason'] = 'restore_failed'
                report['until_verified_s'] = round(time.monotonic()-start,3)
    finally:
        try:
            service.stop()
        finally:
            for sig, previous in handlers.items():
                signal.signal(sig,previous)
            with (root/'windows.ndjson').open('a') as log:
                print(json.dumps(report),file=log)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--seconds',type=int,default=60)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--stall',choices=STEPS)
    args = parser.parse_args()
    os.umask(0o077)
    result = supervise(args.directory,args.seconds,args.resume,args.stall)
    print(json.dumps(result))
    sys.exit({'finished':0,'deadline':124,'cancelled':130}.get(result['reason'],1))
