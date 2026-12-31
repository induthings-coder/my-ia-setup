"""Compare a relay tree with its original sha256sum manifest, independent of locale."""
import hashlib
import re
from pathlib import Path
import stat
import sys

NOTES = r'PROGRESS\.md|REVIEW\.md'
ALLOWED = {'cvtask': re.compile(r'vsx/segment\.py|tests/test_segment\.py|' + NOTES),
           'long24': re.compile(r'(vsx|tests)/insight/.*\.py|' + NOTES)}


def changes(work, manifest):
    expected = {}
    for line in manifest.read_bytes().splitlines():
        if line[64:68] != b'  ./':
            raise ValueError('Invalid baseline manifest')
        expected[line[68:].decode()] = line[:64].decode('ascii')
    if not expected:
        raise ValueError('Empty baseline manifest')
    observed = {}
    for path in work.rglob('*'):
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            continue
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError('Unsafe workspace entry')
        name = path.relative_to(work)
        if path.name == '.owed' or '__pycache__' in name.parts or name.parts[0] == '.pytest_cache':
            continue
        if any(c in str(name) for c in '\t\n\r'):
            raise ValueError('Invalid filename')
        with path.open('rb') as f:
            observed[str(name)] = hashlib.file_digest(f, 'sha256').hexdigest()
    return {k for k in expected.keys() | observed.keys() if expected.get(k) != observed.get(k)}


if __name__ == '__main__':
    delta = changes(Path(sys.argv[1]), Path(sys.argv[2]))
    if sys.argv[3] == 'gate':
        allowed = ALLOWED[sys.argv[4] if len(sys.argv) > 4 else 'cvtask']
        delta = {name for name in delta if not allowed.fullmatch(name)}
    print(' '.join(sorted(delta)))
