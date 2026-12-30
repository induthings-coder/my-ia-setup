"""Cross-check numeric logs and retain only aggregate metrics for the short suite."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
from statistics import mean, median
import sys

import analyze
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import profile_lab


def capacity(folder):
    log = next(folder.glob('.cache/basalt/*/engine.log')).read_text()
    values = re.findall(r'VRAM expert tier copies by layer .*?: ([0-9 ]+)', log)
    if len(values) != 1:
        raise ValueError(f'{folder.name}: capacidad por capa desconocida')
    slots = list(map(int, values[0].split()))
    if len(slots) != 29 or any(s < 1 or s > 512 for s in slots):
        raise ValueError('Capacidad inválida')
    return slots


def telemetry(folder):
    with (folder/'samples.csv').open() as f:
        rows = list(csv.DictReader(f))
    extrema = dict(gpu_free=min, anon_mib=max, host_available_mib=min, host_swap_used_mib=max)
    return dict(samples=len(rows), **{k:op(int(r[k]) for r in rows) for k,op in extrema.items()})


def third_step(windows):
    """Observed outcomes only. Do not mix adjacent requests or infer saved time."""
    groups = {}
    for previous, current in zip(windows, windows[1:]):
        width, raw, counted, emitted, kept, lookup, grammar, neural, available = current
        if available < 3:
            continue
        group = 'T3' if previous[0] == 3 else 'T4+' if previous[0] >= 4 else 'T1-2'
        c = groups.setdefault(group, Counter())
        pure = not (lookup or grammar) and width == 4 and neural == 3
        c.update(computed=1, proposed=int(pure), reached=int(pure and raw >= 2),
                 accepted=int(pure and raw >= 3), counted=int(pure and counted >= 3))
    return groups


def crosscheck(folder):
    stats = analyze.diagnostic(folder)
    calls = [json.loads(line) for line in (folder/'runs.jsonl').read_text().splitlines()]
    windows = [tuple(map(int, s.split())) for s in (folder/'verify.txt').read_text().splitlines()]
    batches = []
    skipped = 0
    for line in (folder/'draft.log').read_text().splitlines():
        tag, *v = line.split()
        if tag == 'R':
            batches.append([])
        elif tag == 'K':
            skipped += 1
        elif tag == 'W':
            batches[-1].append(tuple(map(int, v[:3])))
        else:
            raise ValueError('Registro de propuestas desconocido')
    offset = 0
    checks = []
    groups = {}
    for req, batch in zip(calls, batches, strict=True):
        t = req['timings']
        n = t['decode_windows']
        current = windows[offset:offset+n]
        offset += n
        offered = sum(w[0]-1 for w in current)
        accepted = sum(w[2] for w in current)
        emitted = sum(w[3] for w in current)
        if (len(current), offered, accepted) != (n, t['draft_n'], t['draft_n_accepted']):
            raise ValueError(f"{req['name']}: discrepancia de contadores")
        aligned = batch == [(1,0,0)] + [(w[0],w[1],w[5]) for w in current]
        for key, counts in third_step(current).items():
            groups.setdefault(key, Counter()).update(counts)
        checks.append(dict(name=req['name'], windows=n, offered=offered, accepted=accepted,
                           emitted=emitted, out=req['out'], draft_windows=len(batch),
                           aligned_after_first=aligned))
    if offset != len(windows):
        raise ValueError('Sobran ventanas')
    available = [sum(w[8] >= i for w in windows) for i in range(1,4)]
    if available != stats['mtp_rows'] or sum(g['computed'] for g in groups.values()) != available[2]:
        raise ValueError('Las propuestas disponibles no concuerdan con los histogramas')
    stats.update(requests=checks, skipped_log_entries=skipped, third_by_previous_width=groups)
    return stats


def coverage(folder, count):
    # Descriptive only. No ranking is learned from the evaluation prompts.
    order = [e for l,e in profile_lab.read(profile_lab.FACTORY) if l==28]
    fixed = set(order[:count])
    with (folder/'mtp.csv').open() as f:
        hist = list(csv.DictReader(f))
    result = []
    for step in ('step1','step2','step3'):
        total = sum(int(r[step]) for r in hist)
        inside = sum(int(r[step]) for r in hist if int(r['expert']) in fixed)
        result.append(dict(selected=total, inside_factory=inside,
                           unique=sum(int(r[step])>0 for r in hist)))
    return result


def summarize(folder):
    slots = capacity(folder)
    result = dict(slots=slots, telemetry=telemetry(folder))
    if folder.name.startswith('diag'):
        result.update(crosscheck(folder), coverage=coverage(folder, slots[-1]))
    return result


def timing(rows):
    """Keep wall time separate from throughput and from reasoning length."""
    if [r['name'] for r in rows] != ['code0','code1','code2','tool','sql']:
        raise ValueError('Serie de cinco solicitudes incompleta')
    if any(r['ok'] != 'True' for r in rows):
        raise ValueError('Revisar fallo funcional antes de comparar')
    code = rows[:3]
    return dict(python_mean_tps=round(mean(float(r['tps']) for r in code), 3),
                cold_tps=float(code[0]['tps']),
                warm_median_tps=median(float(r['tps']) for r in code[1:]),
                cold_ttft=float(code[0]['ttft']),
                warm_median_ttft=round(median(float(r['ttft']) for r in code[1:]), 4),
                python_wall=round(sum(float(r['wall']) for r in code), 3),
                python_tokens=sum(int(r['out']) for r in code),
                python_thinking=sum(int(r['thinking']) for r in code),
                tool_wall=float(rows[3]['wall']), sql_wall=float(rows[4]['wall']),
                total_wall=round(sum(float(r['wall']) for r in rows), 3),
                total_tokens=sum(int(r['out']) for r in rows),
                total_thinking=sum(int(r['thinking']) for r in rows))


def suite(root):
    names = ('diag17','diag26','w17s4','w26s3','w26s4','w17s3')
    data = {n:summarize(root/n) for n in names}
    with (root/'requests.csv').open() as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 20:
        raise ValueError('Se esperaban 20 mediciones sin instrumentación')
    for name in names[2:]:
        data[name]['timing'] = timing([r for r in rows if r['case']==name])
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('folders', type=Path, nargs='+')
    parser.add_argument('--suite', action='store_true')
    args = parser.parse_args()
    if args.suite and len(args.folders)!=1:
        parser.error('Se requiere un solo directorio de laboratorio')
    data = suite(args.folders[0]) if args.suite else {p.name:summarize(p) for p in args.folders}
    print(json.dumps(data, indent=2))
