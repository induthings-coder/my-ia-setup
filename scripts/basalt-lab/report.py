"""Generate numeric, content-free results and paired summaries for the isolated runs."""
import argparse
import ast
import hashlib
import csv
from datetime import datetime
from zoneinfo import ZoneInfo
import json
from pathlib import Path
import re
from statistics import median


def bus_samples(path):
    if not path.exists():
        return []
    by_second = {}
    for line in path.read_text().splitlines():
        fields = line.split()
        if len(fields)!=5 or not fields[0].isdigit() or not all(v.isdigit() for v in fields[-2:]):
            continue
        dt = datetime.strptime(' '.join(fields[:2]),'%Y%m%d %H:%M:%S')
        ts = dt.replace(tzinfo=ZoneInfo('Europe/Madrid')).timestamp()
        by_second.setdefault(ts,[]).append((int(fields[3]),int(fields[4])))
    return [(ts,median(rx),median(tx)) for ts,vals in by_second.items()
            for rx,tx in [tuple(zip(*vals))]]


def python_metrics(folder,row):
    result = dict(lines=None,docstring=None,typed=None,sort_calls=None)
    if row['name'].startswith('code') or row['name']=='tool':
        data = (folder/(row['name']+'.txt')).read_bytes()
        if hashlib.sha256(data).hexdigest()!=row['answer_sha']:
            raise ValueError('Answer digest mismatch')
        if row['ok']:
            tree = ast.parse(data)
            fun = next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='gaps')
            result.update(lines=len(data.splitlines()),docstring=bool(ast.get_docstring(fun)),
                          typed=all(a.annotation is not None for a in fun.args.args) and fun.returns is not None,
                          sort_calls=sum(isinstance(n,ast.Call) and
                                         (getattr(n.func,'attr','')=='sort' or getattr(n.func,'id','')=='sorted')
                                         for n in ast.walk(fun)))
    return result


def collect(folder):
    bus = bus_samples(folder.parent/'pcie.log')
    samples = list(csv.DictReader((folder/'samples.csv').open()))
    runs = [json.loads(s) for s in (folder/'runs.jsonl').read_text().splitlines()]
    server = [line for line in (folder/'server.txt').read_text().splitlines() if 'done ' in line and 'tg=' in line]
    if len(runs) != len(server):
        raise ValueError(f'{folder.name}: inconsistent server request count')
    log = next(folder.glob('.cache/basalt/*/engine.log')).read_text()
    if 'VRAM reserve: 2048 MiB' not in log or 'context 262144' not in log:
        raise ValueError('Settings not confirmed in engine log')
    tier = re.search(r'VRAM expert tier ([0-9.]+) GiB, (\d+) of 512 experts per layer.*CPU pool (\d+) workers',log)
    active = re.search(r'expert pool: (\d+) active workers',log)
    spec = json.loads((folder/'basalt_config.json').read_text())['models'][0]['spec']
    for row, line in zip(runs,server,strict=True):
        if f"tg={row['out']} " not in line:
            raise ValueError('Server token count mismatch')
        subset = [s for s in samples if row['start'] <= float(s['ts']) <= row['end']]
        def peak(field, fn=max):
            return fn((int(s[field]) for s in subset),default=None)
        hit = re.search(r'hit=([0-9.]+)%',line)
        t = row['timings']
        accepted, offered = t.get('draft_n_accepted',0), t.get('draft_n',0)
        # Skip adjacent seconds to limit contamination at phase boundaries.
        boundary = row['start']+row['ttft']
        def bus_stats(label,start,end):
            part = [(rx,tx) for ts,rx,tx in bus if start+1 <= ts <= end-1]
            return {label+'_samples':len(part),
                    label+'_rx_MBps':median([v[0] for v in part]) if part else None,
                    label+'_tx_MBps':median([v[1] for v in part]) if part else None}
        yield dict(case=folder.name,spec=spec,**{k:row[k] for k in (
            'name','input','cached','out','thinking','ttft','tps','wall','ok','finish','request_sha','answer_sha')},
            draft_n=offered,accepted=accepted,accept_pct=round(100*accepted/offered,2) if offered else None,
            hit_pct=float(hit[1]) if hit else None,engine_tps=t.get('predicted_per_second'),
            prefill_ms=t.get('prompt_ms'),decode_ms=t.get('predicted_ms'),tier_gib=tier[1],
            slots=tier[2],pool_size=tier[3],workers=active[1] if active else None,samples=len(subset),gpu_used_peak_mib=peak('gpu_used'),
            gpu_free_min_mib=peak('gpu_free',min),anon_peak_mib=peak('anon_mib'),
            host_available_min_mib=peak('host_available_mib',min),host_swap_peak_mib=peak('host_swap_used_mib'),
            **python_metrics(folder,row),**bus_stats('prefill',row['start'],boundary),**bus_stats('decode',boundary,row['end']))


def summarize(rows):
    for case in dict.fromkeys(r['case'] for r in rows):
        code = [r for r in rows if r['case']==case and r['name'].startswith('code')]
        if len(code)!=3:
            raise ValueError('Missing trials')
        print(case, 'pass',sum(r['ok'] for r in code),'mean t/s',round(sum(r['tps'] for r in code)/3,2),
              'median t/s',median(r['tps'] for r in code),'total s',round(sum(r['wall'] for r in code),2),
              'mean hit',round(sum(r['hit_pct'] for r in code)/3,2))
    idx = {(r['case'],r['name']):r for r in rows}
    pairs = []
    for (case,name),a in idx.items():
        if case.startswith('A') and name.startswith('code') and (b:=idx.get(('B'+case[1:],name))):
            if a['request_sha']!=b['request_sha'] or a['spec']!=b['spec']:
                raise ValueError('Not paired')
            pairs.append((a,b))
    for label,group in [('cold',[p for p in pairs if p[0]['name']=='code0']),
                        ('warm',[p for p in pairs if p[0]['name']!='code0']),('all',pairs)]:
        if not group:
            continue
        print(label,len(group),'identical answers',sum(a['answer_sha']==b['answer_sha'] for a,b in group))
        for metric in ('ttft','wall','tps','hit_pct','accept_pct'):
            diffs=[round(b[metric]-a[metric],3) for a,b in group if a['ok'] and b['ok']]
            if diffs:
                print(metric,'B-A min/median/max',min(diffs),round(median(diffs),3),max(diffs))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('lab',type=Path)
    p.add_argument('--csv',type=Path)
    args = p.parse_args()
    paths = sorted((f for f in args.lab.glob('*/server.txt') if f.parent.name!='collect'),
                   key=lambda f:f.stat().st_mtime)
    rows = [r for path in paths for r in collect(path.parent)]
    summarize(rows)
    if args.csv:
        with args.csv.open('x') as out:
            writer = csv.DictWriter(out, lineterminator="\n",fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
