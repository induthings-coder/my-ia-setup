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
        steps = (folder/'draft.log.steps').read_text().splitlines()
        calls = (folder/'runs.jsonl').read_text().splitlines()
        offset = total = 0
        for row, line in zip(rows, calls, strict=True):
            count = json.loads(line)['timings']['decode_windows']
            batch = steps[offset:offset+count]
            if count <= 0 or len(batch) != count:
                raise ValueError('Faltan ventanas de diagnóstico')
            offset += count
            changes = candidates = 0
            previous = None
            for i, step in enumerate(batch):
                width, available, neural, eligible, original, want, end = map(int, step.split())
                if (eligible not in (0,1) or end != int(i == count-1)
                        or (previous is not None and available != previous)):
                    raise ValueError('Secuencia de borradores incoherente')
                change = eligible and (width,available,neural,original) == (3,3,2,3)
                if want != original - int(change):
                    raise ValueError('Decisión MTP inesperada')
                previous = want
                changes += int(change)
                candidates += eligible
            print(row['name'], 'ventanas', count, 'elegibles', candidates, 'reducciones', changes)
            total += changes
        if not total or offset != len(steps):
            raise ValueError('Sobran ventanas o la regla está inactiva')
        print('Reducciones MTP', total)
    return rows


if __name__ == '__main__':
    check(Path(sys.argv[1]))
