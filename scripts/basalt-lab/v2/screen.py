"""Check each short run, then compare the four uninstrumented runs only."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median
import sys

import analyze
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import report

CASES = ('w17s4', 'w26s3', 'w26s4', 'w17s3')


def check(folder):
    cfg = json.loads((folder/'basalt_config.json').read_text())['models'][0]
    workers = cfg['pool-workers']
    diag = folder.name.startswith('diag')
    expected = f'diag{workers}' if diag else f'w{workers}s{cfg["spec"]}'
    if (folder.name != expected or (diag and cfg['spec'] != 4)
            or ('draft-log' in cfg) != diag or 'expert-profile' in cfg):
        raise ValueError('Configuración del ensayo inesperada')
    rows = list(report.collect(folder))
    if [r['name'] for r in rows] != ['code0','code1','code2','tool','sql']:
        raise ValueError('Serie incompleta')
    for row in rows:
        if int(row['pool_size']) != workers or row['workers'] not in (None, str(workers)):
            raise ValueError('El pool no coincide con la configuración')
        if not row['samples'] or not row['ok'] or row['finish'] not in ('stop','tool_calls'):
            raise ValueError('Revisar telemetría y validación funcional de '+row['name'])
        row['workers'] = workers
    if diag:
        print(folder.name, analyze.diagnostic(folder))
    return rows


def compare(groups):
    base = groups[CASES[0]]
    for case in CASES:
        rows = groups[case]
        for a,b in zip(base, rows, strict=True):
            if any(a[k]!=b[k] for k in ('name','request_sha','input','cached')):
                raise ValueError('Entradas o prefijos distintos en '+case)
        code = rows[:3]
        print(case, 'copias/capa', code[0]['slots'], 'Python s', round(sum(r['wall'] for r in code),3),
              'tokens', sum(r['out'] for r in code), 'razonamiento', sum(r['thinking'] for r in code),
              't/s inicial', code[0]['tps'], 't/s caliente mediana', median(r['tps'] for r in code[1:]),
              'total 5 tareas s', round(sum(r['wall'] for r in rows),3))
    for left,right in [('w17s4','w26s4'),('w17s3','w26s3'),('w17s4','w17s3'),('w26s4','w26s3')]:
        a,b = groups[left],groups[right]
        if (a[0]['slots'],a[0]['tier_gib']) != (b[0]['slots'],b[0]['tier_gib']):
            print(left,right,'capacidad distinta, omitir contraste')
            continue
        def delta(field):
            return round(median(y[field]-x[field] for x,y in zip(a[:3],b[:3])),3)
        print(right,'menos',left,'Python, mediana de diferencias en s, TTFT s y t/s',
              delta('wall'),delta('ttft'),delta('tps'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('folder', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.check:
        check(args.folder)
    else:
        groups = {case:check(args.folder/case) for case in CASES}
        with (args.folder/'requests.csv').open('x') as out:
            writer = csv.DictWriter(out, lineterminator="\n", fieldnames=groups[CASES[0]][0].keys())
            writer.writeheader()
            for rows in groups.values():
                writer.writerows(rows)
        compare(groups)
