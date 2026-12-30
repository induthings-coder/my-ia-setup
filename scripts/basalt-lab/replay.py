"""Reproduce the candidate from aggregate synthetic training counts alone."""
from pathlib import Path
import hashlib
import json
import profile_lab as lab


def verify(folder):
    hist = json.loads((folder/'hist.json').read_text())
    report = json.loads((folder/'report.json').read_text())
    base = lab.read(lab.FACTORY)
    counts = hist['kept']
    if (lab.digest(lab.FACTORY) != report['base'] or len(counts) != 28
            or any(len(row)!=512 or any(type(n)!=int or n<0 for n in row) for row in counts)):
        raise ValueError('Invalid factory profile or histogram')
    candidate = lab.encode(lab.rank(base,lambda l,e: counts[l][e] if l<28 else 0))
    if (candidate != (folder/'coder.prof').read_bytes() or
            hashlib.sha256(candidate).hexdigest()!=report['profile']):
        raise ValueError('Different binary')
    print(report['profile'], 'OK')


if __name__ == '__main__':
    verify(Path(__file__).parent/'results/2026-12-30')
