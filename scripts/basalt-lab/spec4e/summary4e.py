"""Paired result of phase 4E, numbers only. summary4e.py <window folder>  ->  summary.json + stdout

Decision rule, fixed before measuring: change production to 17/3 only if time per token drops by at least 3 % on average,
the 95 % interval excludes zero, at least 3 of the 4 blocks agree, first-token time is no more than 5 % worse, every
functional check passes and there was no memory pressure. Otherwise the automatic settings stay.
"""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
from statistics import mean, median

ORDER = ('auto', 's3', 's3', 'auto', 's3', 'auto', 'auto', 's3')
DRAFTS = {'auto': 3, 's3': 2}


def start(folder, arm):
    rows = [json.loads(l) for l in (folder/'runs.jsonl').read_text().splitlines()]
    log = next((folder/'data').rglob('engine.log')).read_text(errors='replace')
    drafts = int(re.findall(r'MTP drafts (\d+)', log)[-1])
    if drafts != DRAFTS[arm]:
        raise ValueError(f'{folder.name}: the engine used {drafts} drafts')
    active = re.findall(r'expert pool: (\d+) active workers', log)
    pool = int(re.findall(r'CPU pool (\d+) workers', log)[-1])
    if arm == 's3' and pool != 17:
        raise ValueError(f'{folder.name}: pool of {pool} workers')
    mem = list(csv.DictReader((folder/'samples.csv').open()))
    return dict(name=folder.name, arm=arm, rows=rows, pool=pool, active=int(active[-1]) if active else pool,
                slots=int(re.findall(r'VRAM expert tier [\d.]+ GiB, (\d+) of 512', log)[-1]),
                pressure=(folder/'pressure').exists(), gpu_free_min_mib=min((int(r['gpu_free']) for r in mem), default=None),
                host_available_min_mib=min((int(r['host_available_mib']) for r in mem), default=None))


def summarize(starts):
    ref = [(r['name'], r['request_sha'], r['input']) for r in starts[0]['rows']]
    for s in starts:
        if [(r['name'], r['request_sha'], r['input']) for r in s['rows']] != ref:
            raise ValueError(s['name']+': different requests')
    blocks = []
    for a, b in zip(starts[::2], starts[1::2], strict=True):
        auto, s3 = (a, b) if a['arm'] == 'auto' else (b, a)
        pairs = [(x, y) for x, y in zip(auto['rows'], s3['rows'], strict=True) if x['measured']]
        blocks.append([math.log(y['ms_per_token']/x['ms_per_token']) for x, y in pairs])
    # Resample blocks, then prompts inside each block: starts differ in cached experts, prompts in text.
    rng = random.Random(527)
    boot = sorted(mean(v for b in rng.choices(blocks, k=len(blocks)) for v in rng.choices(b, k=len(b))) for _ in range(5000))
    pct = lambda v: round(100*(math.exp(v)-1), 2)
    arms = {}
    for arm in DRAFTS:
        rows = [r for s in starts if s['arm'] == arm for r in s['rows']]
        used = [r for r in rows if r['measured']]
        arms[arm] = dict(tps=round(sum(r['out']-1 for r in used)/sum(r['ms_per_token']*(r['out']-1) for r in used)*1000, 2),
                         ttft_short_median_s=median(r['ttft'] for r in used if r['name'].startswith('cut')),
                         ttft_document_median_s=median(r['ttft'] for r in used if r['name'] == 'ctx0'),
                         accept_pct=round(100*sum(r['accepted'] or 0 for r in used)/max(1, sum(r['draft_n'] or 0 for r in used)), 1),
                         functional=[r['ok'] for r in rows if r['name'] == 'gaps'])
    change = pct(mean(v for b in blocks for v in b))
    ttft = max(arms['s3'][k]/arms['auto'][k]-1 for k in ('ttft_short_median_s', 'ttft_document_median_s'))
    res = dict(arms=arms, change_ms_per_token_pct=change, interval95_pct=[pct(boot[125]), pct(boot[4874])],
               blocks_pct=[pct(mean(b)) for b in blocks], ttft_worst_change_pct=round(100*ttft, 1),
               starts=[{k: v for k, v in s.items() if k != 'rows'} for s in starts])
    res['adopt_17_3'] = bool(change <= -3 and res['interval95_pct'][1] < 0 and sum(b < 0 for b in res['blocks_pct']) >= 3
                             and ttft <= .05 and all(arms['s3']['functional']) and not any(s['pressure'] for s in starts))
    return res


if __name__ == '__main__':
    win = Path(sys.argv[1])
    res = summarize([start(win/f'{i+1}-{arm}', arm) for i, arm in enumerate(ORDER)])
    (win/'summary.json').write_text(json.dumps(res, indent=1)+'\n')
    print(json.dumps({k: v for k, v in res.items() if k != 'starts'}, indent=1))
