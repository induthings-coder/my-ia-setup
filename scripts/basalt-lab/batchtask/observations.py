"""Pure 4I policy inputs and a local advisory lease. No host inspection or commands."""
from contextlib import contextmanager
import fcntl
import json
from pathlib import PurePosixPath

from infrastructure import Engine, State, require


@contextmanager
def lease(path):
    """Use one stable path in a private directory shared by all cooperating controllers."""
    with path.open('a') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def boolean(value):
    require(type(value) is bool, 'boolean')
    return value


def normalize(raw, config, digest, home, *, enabled, healthy, listeners):
    """Normalize a running Docker-shaped fixture. Listener ownership is an independent input.

    listeners maps host (IP, port) to all observed container IDs, including wildcards.
    Caller supplies canonical sources, verified config digest and health for this ID.
    """
    cid = raw['Id']
    require(cid and digest and raw['State']['Running'] is True, 'running')
    host = raw['HostConfig']
    bindings = raw['NetworkSettings']['Ports']
    require(bindings == host['PortBindings'] and set(bindings) == {'8080/tcp'}, 'bindings')
    ports = []
    for item in bindings['8080/tcp']:
        ip, port = item['HostIp'], item['HostPort']
        require(ip in ('127.0.0.1', '172.17.0.1') and port in ('8080','18080'), 'exposure')
        require(listeners.get((ip, port)) == [cid], 'listener')
        ports.append(f'{ip}:{port}:8080')
    require(ports and len(ports) == len(set(ports)), 'port')
    require(all(ip in ('127.0.0.1', '172.17.0.1') and f'{ip}:{port}:8080' in ports
                for ip, port in listeners if port in {p.split(':')[1] for p in ports}), 'extra listener')
    mounts = []
    for item in raw['Mounts']:
        if item['Type'] == 'tmpfs' and item['Destination'] == '/tmp':
            continue
        path = PurePosixPath(item['Source'])
        require(item['Type'] == 'bind' and path.is_absolute() and '..' not in path.parts
                and path.is_relative_to(home), 'mount')
        mounts.append(('~/'+str(path.relative_to(home)), item['Destination'], not boolean(item['RW'])))
    require(len(mounts) == 3 and {m[1] for m in mounts} in (
        {'/models','/data','/run/secrets'}, {'/models','/data','/run/labkey'}), 'destinations')
    mounts.sort(key=lambda m: (m[1] != '/models', m[1]))
    cfg = json.loads(config)
    model, = cfg['models']
    require(cfg['server']['port'] == 8080 and model['gpu'] == 0, 'config')
    flag, key = raw['Config']['Cmd']
    require(flag == '--api-key-file', 'key')
    engine = Engine(raw['Name'].removeprefix('/'), raw['Image'], digest,
                    tuple(sorted(ports)), tuple(mounts), key, raw['Config']['Image'],
                    model['model'], model['alias'], model['max-context'],
                    cfg['engine']['vram-reserve-mib'], boolean(model['fit-max-tokens']),
                    boolean(host['ReadonlyRootfs']))
    return State(cid, engine, True, boolean(healthy), boolean(enabled))
