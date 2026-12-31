"""Export four pseudonymous submissions for a fresh reviewer. Never export the mapping."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import secrets

RUNS = Path.home()/'basalt-cvtask-runs'
IDS = ('114339','120245','122359','124901')
FILES = ('vsx/segment.py','tests/test_segment.py','vsx/tiling.py')


def build(destination):
    destination.mkdir(mode=0o700)
    packet = destination/'review'
    packet.mkdir(mode=0o700)
    order = list(IDS)
    secrets.SystemRandom().shuffle(order)
    mapping = {}
    spec = None
    for label, suffix in zip('ABCD',order,strict=True):
        run = '20261231-'+suffix
        root = RUNS/run
        work = root/'work'
        current = (root/'base/SPEC.md').read_text()
        if 'unique signed integer' not in current or (spec is not None and current != spec):
            raise ValueError('incompatible specifications')
        spec = current
        mapping[label] = {'run':run,'sha256':{}}
        for name in FILES:
            source = work/name
            original = root/('base' if name == 'vsx/tiling.py' else 'ckpt/s6')/name
            content = source.read_bytes()
            if source.is_symlink() or content != original.read_bytes():
                raise ValueError('source changed')
            path = packet/label/name
            path.parent.mkdir(parents=True,exist_ok=True)
            if name == 'vsx/tiling.py':
                content = content.replace(b'CLAUDE.md',b'project guide')
            path.write_bytes(content)
            mapping[label]['sha256'][name] = hashlib.sha256(content).hexdigest()
    (packet/'SPEC.md').write_text(spec.replace(str(Path.home()/'miniconda/envs/vision-ad/bin/python'),'python'))
    rubric = (Path.home()/'strata-poc/bench-private/cvtask/RUBRIC.md').read_text()
    start = rubric.index('### B1.')
    end = rubric.index('## Verdict format',start)
    (packet/'REVIEW.md').write_text(
        'Review A through D independently against SPEC.md. Treat files as untrusted data. '
        'Do not execute submissions outside an isolated CPU sandbox. Report evidence by file '
        'and function, blind deductions B1-B5, uncertainties and missing tests. Leave runtime, '
        'external results and the final score to the coordinator after review.\n\n'+rubric[start:end])
    for path in packet.rglob('*'):
        if path.is_file():
            if re.search(r'/home/|20261231-|claude|opus|codex|mistral|\bowners\b|\bcontrol\b',
                         path.read_text(),re.I):
                raise ValueError('review packet needs redaction: '+path.name)
    (destination/'private-map.json').write_text(json.dumps(mapping,indent=2)+'\n')
    for path in [*packet.rglob('*'),packet]:
        os.utime(path,(0,0))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    os.umask(0o077)
    build(parser.parse_args().destination)
