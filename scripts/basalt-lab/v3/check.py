"""Validate each short GPU run before proceeding to the next."""
import json
from pathlib import Path
import sys

import replay
import report


def check(folder):
    rows = list(report.collect(folder))
    if [r['name'] for r in rows] != ['code0','code1','code2','tool','sql']:
        raise ValueError('Serie incompleta')
    if not all(r['ok'] and r['samples'] and r['pool_size'] == '17' and r['spec'] == 4
               and r['finish'] in ('stop','tool_calls') for r in rows):
        raise ValueError('Revisar configuración, telemetría y respuestas')
    if folder.name == 'diag17':
        print(json.dumps(replay.summarize(folder)))
    elif folder.name == 'onDiag':
        changes = ends = 0
        for line in (folder/'draft.log.steps').read_text().splitlines():
            width, available, neural, eligible, original, want, end = map(int,line.split())
            change = eligible and (width,available,neural,original) == (3,3,2,3)
            if want != original - int(change):
                raise ValueError('Decisión MTP inesperada')
            changes += int(change)
            ends += end
        if not changes or ends != len(rows):
            raise ValueError('Diagnóstico incompleto o regla inactiva')
        print('Reducciones MTP', changes)
    return rows


if __name__ == '__main__':
    check(Path(sys.argv[1]))
