from dataclasses import replace
import unittest

from infrastructure import Abort, State, expected, window


class Double:
    def __init__(self):
        self.prod = State('original', expected('image', 'config'), True, True)
        self.lab = self.owner = None
        self.events = []
        self.free = self.quiet = self.complete = True
        self.t = 0
        self.samples = [(1200, 700, 0)]
        self.ram = 50001
        self.faults = {}
        self.child = False

    def event(self, name):
        self.events.append(name)
        if name in self.faults:
            self.faults[name]()

    def production(self):
        return self.prod

    def image_id(self):
        return 'image'

    def vacant(self):
        return self.free and self.lab is None

    def idle(self):
        return self.quiet

    def now(self):
        return self.t

    def available(self):
        return self.ram

    def stop(self, cid):
        assert self.prod.container_id == cid
        self.prod = replace(self.prod, running=False, authenticated_health=False)
        self.event('stop')

    def create(self, owner, spec, seconds):
        self.owner = owner
        self.lab = State('experimental', spec, False, False, False)
        self.event('create')
        return self.lab.container_id

    def inspect(self, owner):
        return self.lab if owner == self.owner else None

    def start(self, owner, cid, seconds):
        assert self.inspect(owner).container_id == cid
        self.lab = replace(self.lab, running=True, authenticated_health=True)
        self.event('start')

    def launch(self, owner, seconds):
        self.child = True
        self.event('launch')

    def poll(self, owner, seconds):
        self.t += seconds
        self.event('poll')
        return self.samples.pop(0)

    def closed(self, owner):
        return self.complete

    def cancel(self, owner):
        self.child = False
        self.event('cancel')

    def remove(self, owner):
        self.event('remove')
        if self.owner == owner:
            self.lab = None

    def restore(self, cid):
        assert self.prod.container_id == cid
        self.prod = replace(self.prod, running=True, authenticated_health=True)
        self.event('restore')


def fail():
    raise RuntimeError('injected')


class Policy(unittest.TestCase):
    def recovered(self, h):
        self.assertEqual(h.prod, Double().prod)
        self.assertTrue(h.vacant())
        self.assertFalse(h.child)
        self.assertEqual(h.events[-1], 'restore')

    def test_boundaries_and_reset(self):
        h = Double()
        h.samples = [(1199, 700, None)]*4 + [(1200, 700, None)] + [(1200, 699, None)]*4 + h.samples
        window(h)
        self.recovered(h)
        self.assertEqual(h.events, ['stop','create','start','launch']+['poll']*10+
                         ['cancel','remove','restore'])

    def test_preflight(self):
        h = Double()
        for change in (dict(image_id='other'), dict(tag='latest'), dict(reserve=512),
                       dict(context=8192), dict(ports=()), dict(mounts=()), dict(fit=False),
                       dict(config_sha=''), dict(name='other'), dict(model='other')):
            h.prod = replace(h.prod, engine=replace(Double().prod.engine, **change))
            with self.assertRaisesRegex(Abort, 'production'):
                window(h)
        self.assertFalse(h.events)

    def test_busy_or_unhealthy(self):
        for attr in ('free', 'quiet', 'enabled', 'authenticated_health', 'running'):
            h = Double()
            if hasattr(h, attr):
                setattr(h, attr, False)
            else:
                h.prod = replace(h.prod, **{attr:False})
            with self.assertRaises(Abort):
                window(h)
            self.assertFalse(h.events)

    def test_partial_failures(self):
        for stage in ('stop', 'create', 'start', 'launch', 'poll'):
            h = Double()
            h.faults[stage] = fail
            with self.assertRaises(RuntimeError):
                window(h)
            self.recovered(h)

    def test_interrupt(self):
        def interrupt():
            raise KeyboardInterrupt
        h = Double()
        h.faults['poll'] = interrupt
        with self.assertRaises(KeyboardInterrupt):
            window(h)
        self.recovered(h)

    def test_memory(self):
        for value in (50000, None, float('nan')):
            h = Double()
            h.ram = value
            with self.assertRaises(Abort):
                window(h)
            self.assertNotIn('create', h.events)
            self.recovered(h)
        for sample in ((1200, 699, None), (1199, 700, None), (None, 700, None)):
            h = Double()
            h.samples = [sample]*5
            with self.assertRaisesRegex(Abort, 'pressure|invalid_memory'):
                window(h)
            self.recovered(h)

    def test_invalid_lab_before_start(self):
        for change in (dict(ports=('0.0.0.0:18080:8080',)), dict(mounts=Double().prod.engine.mounts),
                       dict(image_id='other'), dict(config_sha='other'), dict(readonly_root=False)):
            h = Double()
            def mutate():
                h.lab = replace(h.lab, engine=replace(h.lab.engine, **change))
            h.faults['create'] = mutate
            with self.assertRaisesRegex(Abort, 'created'):
                window(h)
            self.assertNotIn('start', h.events)
            self.recovered(h)

    def test_identity(self):
        for stage in ('start', 'poll'):
            h = Double()
            def mutate():
                h.lab = replace(h.lab, container_id='different')
            h.faults[stage] = mutate
            with self.assertRaisesRegex(Abort, 'ready|engine'):
                window(h)
            self.recovered(h)

    def test_foreign_lab_preserved(self):
        h = Double()
        h.faults['poll'] = lambda: setattr(h, 'owner', 'foreign')
        with self.assertRaisesRegex(Abort, 'recovery verification'):
            window(h)
        self.assertIsNotNone(h.lab)
        self.assertEqual(h.prod, Double().prod)

    def test_child(self):
        for code, closed in ((0, False), (1, True), (-15, False)):
            h = Double()
            h.samples = [(1200, 700, code)]
            h.complete = closed
            with self.assertRaisesRegex(Abort, 'child'):
                window(h)
            self.recovered(h)

    def test_deadline(self):
        h = Double()
        with self.assertRaisesRegex(Abort, 'deadline'):
            window(h, 1)
        self.recovered(h)

    def test_recovery_failure(self):
        for stage in ('cancel','remove','restore'):
            h = Double()
            h.faults[stage] = fail
            with self.assertRaisesRegex(Abort, 'recovery '+stage):
                window(h)
            self.assertIn('restore', h.events)

    def test_restoration_identity(self):
        for change in (dict(container_id='replacement'), dict(authenticated_health=False),
                       dict(engine=replace(Double().prod.engine, config_sha='drift'))):
            h = Double()
            h.faults['restore'] = lambda: setattr(h, 'prod', replace(h.prod, **change))
            with self.assertRaisesRegex(Abort, 'recovery verification'):
                window(h)

    def test_interrupted_cleanup(self):
        def interrupt():
            raise KeyboardInterrupt
        h = Double()
        h.faults['cancel'] = interrupt
        with self.assertRaisesRegex(Abort, 'recovery cancel'):
            window(h)
        self.recovered(h)
