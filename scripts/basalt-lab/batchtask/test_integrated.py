import io
import json
import multiprocessing
import os
from pathlib import Path
import tempfile
import unittest

from infrastructure import Abort, State, expected, window
from integrated import Watch
from observations import lease, normalize
from supervise import StandIn
from telemetry import MAX_LINE, verify
from test_infrastructure import Double


def fixture(owner):
    spec = expected('image', 'config', owner)
    mounts = [dict(Source=source.replace('~','/home/test'), Destination=dest,
                   RW=not ro, Type='bind') for source, dest, ro in reversed(spec.mounts)]
    bindings = {'8080/tcp':[]}
    listeners = {}
    for value in spec.ports:
        ip, port, _ = value.split(':')
        bindings['8080/tcp'].append(dict(HostIp=ip, HostPort=port))
        listeners[ip,port] = ['id']
    raw = dict(Id='id', Name='/'+spec.name, Image='image', Mounts=mounts,
               Config=dict(Image=spec.tag, Cmd=['--api-key-file',spec.key_path]),
               HostConfig=dict(ReadonlyRootfs=True, PortBindings=bindings),
               NetworkSettings=dict(Ports=bindings), State=dict(Running=True))
    config = json.dumps({'models':[{'model':spec.model,'alias':spec.alias,'gpu':0,
                                    'max-context':262144,'fit-max-tokens':True}],
                         'engine':{'vram-reserve-mib':2048}, 'server':{'port':8080}})
    return dict(raw=raw, config=config, digest='config', home='/home/test',
                enabled=owner is None, healthy=True, listeners=listeners)


def crash_controller(pipe, lock):
    try:
        with lease(lock):
            return
    except BlockingIOError:
        pass
    host = Double()

    def request_stop():
        pipe.send('stop')
        if pipe.recv() != 'offline':
            raise RuntimeError

    host.faults['stop'] = request_stop
    host.faults['start'] = lambda: os._exit(73)
    window(host)


class Integration(unittest.TestCase):
    def test_roundtrip(self):
        for owner in (None, 'trial'):
            self.assertEqual(normalize(**fixture(owner)),
                             State('id', expected('image','config',owner), True, True, owner is None))

    def test_listener_owner(self):
        for ids in ([], ['another'], ['id','other']):
            sample = fixture('trial')
            sample['listeners']['127.0.0.1','18080'] = ids
            with self.assertRaises(Abort):
                normalize(**sample)
        sample = fixture('trial')
        sample['listeners']['::','18080'] = ['id']
        with self.assertRaises(Abort):
            normalize(**sample)

    def test_bindings(self):
        sample = fixture(None)
        sample['raw']['NetworkSettings']['Ports'] = {}
        with self.assertRaises(Abort):
            normalize(**sample)

    def test_mounts(self):
        for source in ('/home/test/../other','/root/private'):
            sample = fixture(None)
            sample['raw']['Mounts'][0]['Source'] = source
            with self.assertRaises(Abort):
                normalize(**sample)
        sample = fixture('trial')
        sample['raw']['Mounts'][-1]['RW'] = True
        self.assertNotEqual(normalize(**sample).engine, expected('image','config','trial'))

    def test_streak(self):
        with tempfile.TemporaryDirectory() as tmp:
            watch = Watch(Path(tmp)/'stats')
            retry = dict(type='system', subtype='api_retry')
            watch.observe(retry)
            watch.observe(dict(type='assistant', error='api_error'))
            watch.observe(dict(type='system'))
            watch.observe(retry)
            self.assertEqual(watch.streak, 2)
            watch.observe(dict(type='assistant'))
            watch.observe(retry)
            self.assertEqual((watch.streak, watch.peak, watch.total), (1,2,3))
            self.assertNotIn('api_error', watch.path.read_text())

    def test_oversized(self):
        with tempfile.TemporaryDirectory() as tmp:
            watch = Watch(Path(tmp)/'stats')
            pipe = watch.wrap(io.BytesIO(b'x'*(MAX_LINE+1)+b'{"subtype":"api_retry"}\n'))
            while pipe.readline(MAX_LINE+1):
                pass
            self.assertEqual(watch.total, 0)

    def test_guardian(self):
        # The parent owns both the lease and the real, disposable HTTP fixture.
        ctx = multiprocessing.get_context('spawn')
        parent, child = ctx.Pipe()
        service = StandIn()
        self.addCleanup(service.stop)
        with tempfile.TemporaryDirectory() as tmp, parent, child:
            lock = Path(tmp)/'lease'
            with lease(lock):
                service.start()
                port = service.port
                proc = ctx.Process(target=crash_controller, args=(child,lock))
                proc.start()
                try:
                    self.assertTrue(parent.poll(5))
                    self.assertEqual(parent.recv(), 'stop')
                    service.stop()
                    self.assertTrue(service.offline())
                    parent.send('offline')
                    proc.join(5)
                    self.assertEqual(proc.exitcode, 73)
                finally:
                    if proc.is_alive():
                        proc.kill()
                        proc.join()
                    if service.server is None:
                        service.start()
                self.assertEqual(service.port, port)
                verify(port, service.key)
            with lease(lock):
                self.assertFalse(service.offline())
