"""One-step sensitivity analysis on v2 traces. No simulated trajectory or GPU."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'v2'))
import reconcile


def requests(folder):
    proof = reconcile.crosscheck(folder)
    if not all(r['aligned_after_first'] for r in proof['requests']):
        raise ValueError('Desalineación entre draft.log y verify.txt')
    windows = [tuple(map(int, row.split())) for row in (folder/'verify.txt').read_text().splitlines()]
    batches = []
    for line in (folder/'draft.log').read_text().splitlines():
        fields = line.split()
        if fields[0] == 'R':
            if fields[1:] != ['temp=0', 'S=4']:
                raise ValueError('Solo se admite el diagnóstico greedy con spec 4')
            batches.append([])
        elif fields[0] == 'W':
            clock = tuple(map(float, fields[5:7]))
            if len(clock) != 2 or not all(math.isfinite(x) and x >= 0 for x in clock):
                raise ValueError('Tiempos de ventana inválidos')
            batches[-1].append(clock)
    pos = 0
    calls = [json.loads(row) for row in (folder/'runs.jsonl').read_text().splitlines()]
    for req, batch in zip(calls, batches, strict=True):
        n = len(batch)-1
        yield req, windows[pos:pos+n], batch[1:]
        pos += n


def summarize_request(rows, clocks):
    # v2 did not record all the v3 eligibility flags (e.g. active grammar).
    # Eligibility is approximate and uses only information in the previous row.
    if len(clocks) != len(rows):
        raise ValueError('Relojes y ventanas desalineados')
    counts = Counter()
    verify = {2:[], 3:[], 4:[]}
    post = {2:[], 3:[]}
    for prev, current, elapsed in zip(rows[:-1], rows[1:], clocks[:-1], strict=True):
        width, _, _, _, _, copy, grammar, neural, available = prev
        t, raw, counted, _, _, suffix, guard, next_neural, actual = current
        if copy or grammar or width not in verify or neural != width-1:
            continue
        if actual == min(width, 3):
            verify[width].append(elapsed[0])
            if width in (2,3):
                post[actual].append(elapsed[1])
        if width != 3 or actual != 3:
            continue
        counts['plain_t3'] += 1
        if available != 3:
            continue
        counts['candidate'] += 1
        if suffix or guard:
            counts['other_next'] += 1
        elif t == 4 and next_neural == 3:
            counts['offered'] += 1
            counts['reached'] += int(raw >= 2)
            counts['accepted'] += int(counted >= 3)
    return counts, verify, post


def summarize(folder):
    counts = Counter()
    v = {2:[], 3:[], 4:[]}
    p = {2:[], 3:[]}
    tokens = 0
    decode_ms = 0
    per_request = {}
    for req, rows, clocks in requests(folder):
        c, verify, post = summarize_request(rows, clocks)
        counts.update(c)
        per_request[req['name']] = dict(c)
        tokens += req['timings']['predicted_n']
        decode_ms += req['timings']['predicted_ms']
        for k in v:
            v[k].extend(verify[k])
        for k in p:
            p[k].extend(post[k])
    n = counts['candidate']
    if not n:
        raise ValueError('Sin ventanas candidatas')
    if tokens <= 0 or not math.isfinite(decode_ms) or decode_ms <= 0:
        raise ValueError('Tiempo o número de tokens inválido')
    if not all((*v.values(), *p.values())):
        raise ValueError('Faltan muestras para comparar los anchos 2, 3 y 4')
    ms_token = decode_ms/tokens
    post_gap = median(p[3])-median(p[2])
    verify_gap = median(v[4])-median(v[3])
    # A sensitivity calculation, not a measured cost per draft.
    cost = counts['accepted']*ms_token/n
    scenarios = []
    for credit in (0, 0.5, 1):
        need = cost - credit*verify_gap*counts['offered']/n
        scenarios.append(dict(verification_credit=credit, break_even_ms=round(need,4)))
    return dict(observed=dict(counts), per_request=per_request,
                median_verify_ms={k:median(s) for k,s in v.items()},
                median_post_ms={k:median(s) for k,s in p.items()},
                ms_per_token=round(ms_token,4), post_gap_ms=round(post_gap,4),
                verify_gap_ms=round(verify_gap,4), sensitivity=scenarios)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('lab', type=Path)
    args = parser.parse_args()
    print(json.dumps({name:summarize(args.lab/name) for name in ('diag17','diag26')}, indent=2))
