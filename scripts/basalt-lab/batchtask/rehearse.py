"""Generate an aggregate CPU rehearsal with only simulated HTTP services."""
import argparse
import json
from pathlib import Path
import tempfile

from freeze import verify_lock
from launch import fingerprint
from supervise import supervise


def rehearse():
    verify_lock(check_private=False)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        clean = supervise(base/'clean')
        stopped = supervise(base/'recovery',seconds=3,stall='sweep')
        resumed = supervise(base/'recovery',resume=True)
        windows = [clean,stopped,resumed]
        if [w['reason'] for w in windows] != ['finished','deadline','finished']:
            raise RuntimeError('unexpected outcome')
        if not all(w['restored'] and w['offline'] for w in windows):
            raise RuntimeError('failed simulated restore')
        report = dict(phase='4G',protocol=fingerprint(),mode='simulated only',windows=windows)
        for label in ('clean','recovery'):
            root = base/label/'run'
            rows = [json.loads(line) for line in (root/'attempts.ndjson').read_text().splitlines()]
            accepted = [r for r in rows if r['result']=='accepted']
            if [r['step'] for r in accepted] != ['sql','sweep','summary','report']:
                raise RuntimeError('unexpected stage sequence')
            if label == 'recovery' and [r['step'] for r in rows if r['result']=='interrupted'] != ['sweep']:
                raise RuntimeError('interrupted at wrong stage')
            report[label] = rows
        return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    args = parser.parse_args()
    data = rehearse()
    with args.destination.open('x') as out:
        json.dump(data,out,indent=2)
        out.write('\n')
