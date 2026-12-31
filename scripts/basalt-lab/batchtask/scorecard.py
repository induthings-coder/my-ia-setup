"""Aggregate only completed restoration records, including failed attempts."""
import argparse
import json
from pathlib import Path

from infrastructure import require
from launch import HERE, STEPS, checked_snapshot, fingerprint


def read(path):
    return json.loads(path.read_text())


def baseline():
    runs = read(HERE.parent/'results/2026-12-31/cvtask-4d.json')['runs']
    require(len(runs)==4 and all(r['complete'] and r['restored'] for r in runs),'series')
    sums = [r['totals'] for r in runs]
    tokens = sum(r['decode_tokens'] for r in sums)
    seconds = sum(r['decode_s'] for r in sums)
    return dict(runs=len(runs), hidden_passed=[r['evaluation']['hidden_passed'] for r in runs],
                decode_tokens=tokens,decode_s=round(seconds,2),decode_tps=round(tokens/seconds,2),
                needed_pct_for_135=round(100*(135*seconds/tokens-1),2),
                needed_pct_for_150=round(100*(150*seconds/tokens-1),2),
                mean_relay_s=round(sum(r['relay_wall_s'] for r in sums)/len(runs),2))


def scorecard(root):
    restored = read(root/'restored.json')
    require(restored['verified'] is True and not (root/'key').exists(),'restoration')
    run = root/'run'
    state = read(run/'state.json')
    require(state['simulated'] is False and state['protocol']==fingerprint(),'protocol')
    checked_snapshot(run,state)
    stats = read(root/'summary.json')
    require(stats['closed']==state['closed'],'closure')
    attempts = []
    for line in (run/'attempts.ndjson').read_text().splitlines():
        row = json.loads(line)
        require(row['step'] in STEPS,'stage')
        event = dict(step=row['step'], accepted=row['result']=='accepted')
        for field in ('wall_s','agent_s','checks_s','tools','tool_errors','api_retries',
                      'compactions','turns','peak_context','malformed'):
            value = row.get(field,row['client'].get(field))
            require(value is None or type(value) in (float,int),'counter')
            event[field] = value
        attempts.append(event)
    require([a['step'] for a in attempts if a['accepted']]==state['accepted'],'attempts')
    report = dict(cvtask_4d=baseline(), protocol=fingerprint(), restored=True,
                  downtime_s=restored['downtime_s'], reference=stats, attempts=attempts,
                  attempt_wall_s=round(sum(a['wall_s'] for a in attempts),3))
    if state['closed']:
        evaluation = read(run/'evaluation.json')
        ref = read(HERE.parent/'results/2026-12-31/batchtask-4e.json')['private']
        require(all(evaluation[s]['total']==ref[s]['total'] for s in STEPS),'cases')
        report.update(evaluation=evaluation,
                      passed=sum(evaluation[s]['passed'] for s in STEPS),
                      total=sum(evaluation[s]['total'] for s in STEPS))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('window',type=Path)
    print(json.dumps(scorecard(parser.parse_args().window),indent=2,allow_nan=False))
