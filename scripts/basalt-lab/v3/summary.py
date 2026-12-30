"""Export validated numeric results for the v3 off/on/on/off comparison."""
import csv
import json
from pathlib import Path
from statistics import mean
import sys

from check import check, replay


def export(lab, output):
    groups = {}
    telemetry = {}
    capacities = {}
    for case in ('diag17','onDiag','off1','on1','on2','off2'):
        folder = lab/case
        rows = check(folder)
        inputs = [(r['name'],r['input'],r['request_sha'],r['cached']) for r in rows]
        if case == 'diag17':
            reference = inputs
        if inputs != reference:
            raise ValueError('Entradas distintas en '+case)
        telemetry[case] = replay.reconcile.telemetry(folder)
        capacities[case] = replay.reconcile.capacity(folder)
        if case not in ('diag17','onDiag'):
            groups[case] = rows
    result = dict(telemetry=telemetry, capacity=capacities,
                  sensitivity=replay.summarize(lab/'diag17'))
    for mode in ('off','on'):
        rows = groups[mode+'1'] + groups[mode+'2']
        code = [r for r in rows if r['name'].startswith('code')]
        result[mode] = dict(python_tps=mean(r['tps'] for r in code),
                            python_s=sum(r['wall'] for r in code),
                            total_s=sum(r['wall'] for r in rows),
                            tokens=sum(r['out'] for r in rows),
                            reasoning=sum(r['thinking'] for r in rows))
        print(mode, result[mode])
    output.mkdir(parents=True,exist_ok=False)
    with (output/'requests.csv').open('x') as out:
        writer = csv.DictWriter(out, lineterminator="\n",fieldnames=list(rows[0]))
        writer.writeheader()
        for series in groups.values():
            writer.writerows(series)
    (output/'summary.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__':
    export(Path(sys.argv[1]), Path(sys.argv[2]))
