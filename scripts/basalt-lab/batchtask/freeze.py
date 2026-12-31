"""Version the Batchtask protocol without publishing private fixtures or binary paths."""
import argparse
import hashlib
import json
from pathlib import Path

from grade import HERE, NODE, PRIVATE, PUBLIC

LOCK = HERE/'protocol-4g.json'
BASELINE = HERE.parent/'results/2026-12-31/batchtask-4e.json'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def describe(check_private=True):
    from launch import fingerprint
    calibration = json.loads(BASELINE.read_text())
    for directory,key in ((PUBLIC,'public_sha256'),(PRIVATE,'private_sha256')):
        if directory == PRIVATE and not check_private:
            continue
        for name,value in calibration[key].items():
            if sha(directory/name) != value:
                raise ValueError('calibration material has changed')
    tools = {'node':NODE, 'python':Path('/usr/bin/python3'), 'g++':Path('/usr/bin/g++'),
             'bwrap':Path('/usr/bin/bwrap'), 'client':Path.home()/'.local/bin/claude'}
    return dict(protocol=fingerprint(),calibration=sha(BASELINE),
                tools={k:sha(path) for k,path in tools.items()})


def verify_lock(check_private=True):
    if describe(check_private) != json.loads(LOCK.read_text()):
        raise ValueError('different Batchtask protocol or binaries')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--create',action='store_true')
    if parser.parse_args().create:
        state = describe()
        with LOCK.open('x') as out:
            json.dump(state,out,indent=2)
            out.write('\n')
    verify_lock()
    print('4G protocol verified')
