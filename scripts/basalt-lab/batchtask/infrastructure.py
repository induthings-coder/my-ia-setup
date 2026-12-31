"""Batchtask window policy. No host adapter or entry point. All readings injected."""
from dataclasses import dataclass
import math
import secrets


@dataclass(frozen=True)
class Engine:
    name: str
    image_id: str
    config_sha: str
    ports: tuple
    mounts: tuple  # canonical source, container path, read-only
    key_path: str
    tag: str = 'basalt:0.12.0'
    model: str = '/models/Mistral-5-Nano-Preview-MXFP4.basalt'
    alias: str = 'mistral5-nano'
    context: int = 262144
    reserve: int = 2048
    fit: bool = True
    readonly_root: bool = True


def expected(image_id, config_sha, owner=None):
    models = ('~/strata-poc/models/basalt-mistral5', '/models', True)
    if owner is None:
        return Engine('mistral', image_id, config_sha,
                      ('127.0.0.1:8080:8080', '172.17.0.1:8080:8080'),
                      (models, ('~/strata-poc/basalt/data-prod', '/data', False),
                       ('~/strata-poc/basalt/secrets', '/run/secrets', True)),
                      '/run/secrets/api_key')
    root = '~/basalt-batchtask-runs/'+owner
    return Engine('basalt-batchtask-lab', image_id, config_sha, ('127.0.0.1:18080:8080',),
                  (models, (root+'/data', '/data', False), (root+'/key', '/run/labkey', True)),
                  '/run/labkey')


@dataclass(frozen=True)
class State:
    container_id: str
    engine: Engine
    running: bool
    authenticated_health: bool
    enabled: bool = True


class Abort(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Abort(reason)


def memory(value):
    require(type(value) is int and value >= 0, 'invalid_memory')
    return value


def window(host, limit=2700):
    """Call under an exclusive lease. Host methods must be bounded and owner-scoped."""
    require(type(limit) is int and 0 < limit <= 2700, 'limit')
    before = host.production()
    image = host.image_id()
    digest = before.engine.config_sha
    require(before.container_id and image and digest and before == State(
        before.container_id, expected(image, digest), True, True), 'production')
    owner = secrets.token_hex(16)
    spec = expected(image, digest, owner)
    require(host.vacant() and host.idle() and host.production() == before, 'busy')
    deadline = host.now()+limit

    def budget():
        remaining = deadline-host.now()
        require(math.isfinite(remaining) and remaining > 0, 'deadline')
        return remaining

    budget()
    failures = []
    attempted = False
    try:
        host.stop(before.container_id)
        require(host.production() == State(before.container_id, before.engine, False, False)
                and host.vacant(), 'offline')
        require(memory(host.available()) > 50000, 'low_ram')
        attempted = True
        cid = host.create(owner, spec, budget())
        require(cid and cid != before.container_id and
                host.inspect(owner) == State(cid, spec, False, False, False), 'created')
        host.start(owner, cid, budget())
        require(host.inspect(owner) == State(cid, spec, True, True, False), 'ready')
        host.launch(owner, budget())
        pressure = 0
        while True:
            # One reading per second, including the final child status.
            ram, vram, rc = host.poll(owner, min(1, budget()))
            budget()
            require(host.inspect(owner) == State(cid, spec, True, True, False), 'engine')
            ram, vram = memory(ram), memory(vram)
            pressure = pressure+1 if ram < 1200 or vram < 700 else 0
            require(pressure < 5, 'pressure')
            if rc is not None:
                require(type(rc) is int and rc == 0 and host.closed(owner), 'child')
                break
    finally:
        # Even a partially completed stop/create must be reversible. Never remove by name.
        if attempted:
            for action in (host.cancel, host.remove):
                try:
                    action(owner)
                except (Exception, KeyboardInterrupt):
                    failures.append(action.__name__)
        try:
            host.restore(before.container_id)
        except (Exception, KeyboardInterrupt):
            failures.append('restore')
        try:
            require(host.production() == before and host.image_id() == image
                    and host.vacant(), 'restoration')
        except (Exception, KeyboardInterrupt):
            failures.append('verification')
        if failures:
            raise Abort('recovery '+','.join(failures))
