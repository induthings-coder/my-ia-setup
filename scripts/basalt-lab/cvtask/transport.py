"""Aggregate host relay closures and align VRAM samples with estimated request intervals."""
from collections import Counter
import csv
from datetime import datetime
import json
import re


def summarize(path):
    events = [json.loads(line) for line in path.read_text().splitlines()]
    if not events:
        raise ValueError('No relay events')
    closes = Counter()
    errors = Counter()
    first, gaps = [], []
    for e in events:
        if e['reader'] not in ('lab', 'client') or e['operation'] not in ('connect', 'send', 'recv', 'eof'):
            raise ValueError('Unexpected relay event')
        if type(e['errno']) is not int:
            raise ValueError('Unexpected errno')
        closes[e['reader'] + '_' + e['operation']] += 1
        if e['operation'] != 'eof':
            errors[e['errno']] += 1
        for key, values in [('first_ms', first), ('gap_ms', gaps)]:
            if key == 'first_ms' and e[key] is None:
                continue
            if type(e[key]) is not int or e[key] < 0:
                raise ValueError('Invalid duration')
            values.append(e[key])
    return dict(connections_closed=len(events), first_observed=dict(closes), errno_counts=dict(errors),
                without_reply=len(events)-len(first), max_first_ms=max(first, default=None),
                max_gap_ms=max(gaps), first_over_10s=sum(x > 10000 for x in first),
                gap_over_10s=sum(x > 10000 for x in gaps))


def low_memory(win):
    # The server logs the finish timestamp, prompt time and rounded decode rate.
    windows = []
    for line in (win/'server.log').read_text().splitlines():
        m = re.search(r'done\s+pp=\d+/\d+c\s+([\d.]+)s.*?tg=(\d+)\s+([\d.]+)t/s', line)
        if m and float(m[3]):
            end = datetime.fromisoformat(line.split()[0]).timestamp()
            boundary = end - int(m[2])/float(m[3])
            windows.append((boundary - float(m[1]), boundary, end))
    locations = Counter()
    with (win/'samples.csv').open() as f:
        for row in csv.DictReader(f):
            if int(row['gpu_free']) >= 2048:
                continue
            t = float(row['ts'])
            active = [b for a, b, c in windows if a <= t <= c]
            if len(active) != 1:
                locations['unassigned'] += 1
            else:
                locations['prefill' if t < active[0] else 'decode'] += 1
    return dict(locations)


def milestones(root):
    """First saved phase containing each public definition, not a correctness claim."""
    found = {}
    for step in range(1, 7):
        path = root/'ckpt'/f's{step}'/'vsx/segment.py'
        if path.is_file():
            for name in re.findall(r'^def (upsample_map|fuse_tiles|segment_view)\(', path.read_text(), re.M):
                found.setdefault(name, step)
    return found
