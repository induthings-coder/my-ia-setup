"""One-way grading of a closed real run. Never feed these results to an agent."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import tempfile
import shutil

from grade import grade, cases
from launch import fingerprint, checked_snapshot


def finish(root):
    root = root.resolve()
    with (root/'lock').open('r') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = json.loads((root/'state.json').read_text())
        if state['simulated'] is not False or state['closed'] is not True:
            raise ValueError('only completed non-simulated runs qualify')
        if state['protocol'] != fingerprint():
            raise ValueError('protocol mismatch')
        from freeze import verify_lock
        verify_lock()
        candidate = checked_snapshot(root,state)
        out = root/'evaluation.json'
        if out.exists():
            raise FileExistsError(out)
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)/state['snapshot']
            shutil.copytree(candidate,copy,symlinks=True)
            checked_snapshot(Path(tmp),state)
            result = grade(copy,cases(False))
        with out.open('x') as stream:
            json.dump(result,stream,indent=2)
            stream.write('\n')
        return not result.get('build_failed') and all(
            item['passed'] == item['total'] for item in result.values())


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('run', type=Path)
    os.umask(0o077)
    raise SystemExit(0 if finish(parser.parse_args().run) else 1)
