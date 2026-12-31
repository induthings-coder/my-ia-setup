"""Export only aggregate measurements for two independent cvtask runs."""
import argparse
import csv
from datetime import datetime
import hashlib
from itertools import groupby
import json
from pathlib import Path
import re
from statistics import median

from transport import low_memory, milestones, summarize

PHASES = [f's{i}' for i in range(1, 7)]
RESTORE = ('prod_answers', 'prod_same_container', 'prod_same_image', 'prod_same_config',
           'prod_rejects_no_key', 'prod_context_262144', 'lab_removed', 'lab_port_closed', 'service_enabled')
OPS = ('ledger_before', 'collect_before', 'scope', 'core', 'data', 'collect_after', 'ledger')


def numbers(source, keys):
    result = {k: source[k] for k in keys}
    if not all(type(v) in (float, int) for v in result.values()):
        raise ValueError('Expected numeric data')
    return result


def stream_counts(root, ph):
    counts = dict(api_retries=0, compact_events=0, edits=0, shell_calls=0, econnreset=0)
    for stream in (root/'logs').glob(ph + '.*.jsonl'):
        with stream.open() as f:
            for line in f:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue  # interrupted stream
                counts['api_retries'] += event.get('subtype') == 'api_retry'
                counts['compact_events'] += event.get('subtype') == 'compact_boundary'
                if event.get('type') == 'result' and event.get('is_error'):
                    counts['econnreset'] += 'ECONNRESET' in str(event.get('result')).upper()
                if event.get('type') == 'assistant':
                    for part in event['message']['content']:
                        if isinstance(part, dict) and part.get('type') == 'tool_use':
                            counts['edits'] += part['name'] in ('Edit', 'Write')
                            counts['shell_calls'] += part['name'] == 'Bash'
    return counts


def read_run(root):
    win = root.with_name(root.name + '.window')
    r = json.loads((root/'report.json').read_text())
    w = json.loads((win/'window.json').read_text())
    if (w != r['window'] or root.name != w['run'] or not re.fullmatch(r'\d{8}-\d{6}', root.name)
            or not all(w[k] == 1 for k in RESTORE) or (win/'key').stat().st_size):
        raise ValueError('Verify restoration and key cleanup')
    complete = r['finished'] and not r['interrupted'] and not w['relay_rc'] and not r['open_phases']
    if w['stop_reason'] not in ('finished', 'time_limit', 'memory_pressure', 'relay_error'):
        raise ValueError('Review stop reason')
    if complete and (set(r['engine']) != set(PHASES) or set(r['phases']) != set(PHASES)):
        raise ValueError('Unexpected phase assignment')
    if any(p['key_seen'] or p['forbidden_hits'] for p in r['phases'].values()):
        raise ValueError('Review private logs before exporting')
    window_log = (win/'window.log').read_text().splitlines()
    def when(prefix):
        line, = [l for l in window_log if l.startswith(prefix)]
        return datetime.fromisoformat(line[-19:])
    downtime = when('### PRODUCTION RESTORED AND VERIFIED') - when('### stop production')
    grade_time, = [float(m[1]) for line in window_log
                   if (m := re.fullmatch(r'grade rc=\d+ in ([0-9.]+) s', line))]
    log = next(win.glob('data/.cache/basalt/*/engine.log')).read_text()
    if 'VRAM reserve: 2048 MiB' not in log or 'context 262144' not in log:
        raise ValueError('Unexpected engine configuration')
    slots = list(map(int, re.search(r'copies by layer .*?: ([0-9 ]+)', log)[1].split()))
    if len(slots) != 29:
        raise ValueError('Missing layer data')
    workers = [int(x) for x in re.findall(r'expert pool: (\d+) active workers', log)]
    with (win/'samples.csv').open() as f:
        free = [int(row['gpu_free']) for row in csv.DictReader(f)]
    if min(free) != r['memory']['gpu_free_min_mib'] or len(free) != r['memory']['samples']:
        raise ValueError('Telemetry mismatch')
    # Include cancelled work in decode time. Do not equate server tokens with
    # responses delivered to the agent. Export no generated content.
    outcomes = {}
    with (root/'logs/phases.tsv').open() as f:
        spans = [(ph, float(start), float(end)) for ph, start, end in list(csv.reader(f, delimiter='\t'))[1:]]
    if any(ph not in PHASES for ph, _, _ in spans):
        raise ValueError('Unexpected phase name')
    cancelled = {}
    done_count = 0
    for line in (win/'server.log').read_text().splitlines():
        if re.search(r'\bdone\s+.*?\bend=', line):
            done_count += 1
        m = re.search(r'\bdone\s+pp=.*?\btg=(\d+)\s+([0-9.]+)t/s.*?\bend=([a-z_]+)', line)
        if not m:
            continue
        kind = m[3] if m[3] in ('stop','length','cancelled','error','tool_calls') else 'other'
        if kind == 'cancelled':
            finish = datetime.fromisoformat(line.split()[0]).timestamp()
            ph = next((name for name, a, b in spans if a <= finish <= b + 5), 'outside')
            cancelled[ph] = cancelled.get(ph, 0) + 1
        bucket = outcomes.setdefault(kind, dict(requests=0, tokens=0, decode_s=0.0))
        bucket['requests'] += 1
        bucket['tokens'] += int(m[1])
        if float(m[2]):
            bucket['decode_s'] += int(m[1])/float(m[2])
    for bucket in outcomes.values():
        bucket['decode_s'] = round(bucket['decode_s'], 2)
    grade = json.loads((root/'grade/grade.json').read_text())
    if grade != r['grade']:
        raise ValueError('Grade mismatch')
    checks = {k: numbers(r['checks'][k], ('seconds', 'failed', 'calls')) for k in OPS if k in r['checks']}
    attempts = {}
    with (root/'logs/coord.tsv').open() as f:
        for row in csv.DictReader(f, delimiter='\t'):
            name = row['phase']
            if not re.fullmatch(r's[1-6]\.\d+', name) or name in attempts:
                raise ValueError('Unexpected attempt')
            attempts[name] = dict(rc=int(row['rc']), seconds=float(row['secs']), gate_ok=row['gate']=='ok')
    metrics = {}
    for ph in PHASES:
        if ph not in r['phases'] or 'wall_s' not in r['phases'][ph]:
            continue
        metrics[ph] = numbers(r['phases'][ph], ('tries','wall_s','agent_s','tools','tool_errors',
                                               'compactions','peak_context','model_s','tool_s','output'))
        metrics[ph].update(stream_counts(root, ph))
        metrics[ph].update(numbers(r['engine'][ph], ('requests','prompt_tokens','reused_tokens',
                         'prefill_s','decode_tokens','decode_s','ttft_median_s','ttft_max_s')))
    unassigned = {ph: stream_counts(root, ph) for ph in PHASES
                  if ph not in metrics and list((root/'logs').glob(ph + '.*.jsonl'))}
    total = {k:round(sum(row[k] for row in r['engine'].values()), 3)
             for k in ('requests','prompt_tokens','reused_tokens','prefill_s','decode_tokens','decode_s')}
    if complete:
        for k in ('agent_s','tools','tool_errors','compactions','api_retries'):
            total[k] = round(sum(row[k] for row in metrics.values()), 3)
        total['client_tokens'] = sum(p['output'] for p in metrics.values())
        total.update(numbers(r, ('relay_wall_s','agent_runs','rejected_runs')))
    if (done_count != total['requests'] or sum(v['requests'] for v in outcomes.values()) != total['requests']
            or sum(v['tokens'] for v in outcomes.values()) != total['decode_tokens']):
        raise ValueError('Check server finish events against phase totals')
    total['grade_s'] = grade_time
    total.update(decode_tps=round(total['decode_tokens']/total['decode_s'], 2),
                 reused_pct=round(100*total['reused_tokens']/total['prompt_tokens'], 2),
                 checks_s=round(sum(x['seconds'] for x in checks.values()),3),
                 downtime_s=int(downtime.total_seconds()))
    total.update(numbers(w, ('relay_s','lab_load_s','restore_s','engine_restarts')))
    results = numbers(grade, ('hidden_passed','hidden_failed','hidden_rc','own_passed','own_failed',
                     'own_rc','suite_passed','suite_failed','suite_skipped','suite_rc','prod_rc','rss_rc',
                     'fuzz_pow2_rc','fuzz_mixed_rc','hidden_s','own_s','suite_s','fuzz_s'))
    for label in ('fuzz_pow2','fuzz_mixed'):
        match = re.fullmatch(r'N=(\d+) bad=(\d+)', grade[label])
        if not match and grade[label + '_rc']:
            results[label] = None
            continue
        if not match:
            raise ValueError('Missing differential results')
        results[label] = dict(cases=int(match[1]), mismatches=int(match[2]))
    if not results['suite_rc'] and not results['own_rc']:
        results['repository_only_passed'] = results['suite_passed'] - results['own_passed']
    memory = numbers(r['memory'], ('samples','gpu_used_max_mib','gpu_free_min_mib','host_available_min_mib',
                                   'swap_used_max_mib','engine_anon_max_mib'))
    memory['samples_below_2048'] = sum(v<2048 for v in free)
    memory['samples_below_700'] = sum(v < 700 for v in free)
    memory['max_consecutive_below_700'] = max(
        (sum(1 for _ in group) for low, group in groupby(free, lambda v: v < 700) if low), default=0)
    outside = numbers(r['engine']['outside'], ('requests','decode_tokens','decode_s','prefill_s')) if 'outside' in r['engine'] else None
    return dict(run=root.name, restored=True, complete=bool(complete), stop_reason=w['stop_reason'], outside=outside,
                attempts=attempts, unfinished_streams=unassigned, active_workers=workers, copies=sum(slots), layers=slots,
                totals=total, outcomes=outcomes, cancelled_by_phase=cancelled,
                checks=checks, phases=metrics, evaluation=results, memory=memory)


def pair(first, second):
    if first.resolve() == second.resolve():
        raise ValueError('Use distinct runs')
    hashes = {}
    for file in ('logs/sources.txt', 'logs/base.sha256'):
        a, b = ((root/file).read_bytes() for root in (first,second))
        if a != b:
            raise ValueError('Input mismatch: '+file)
        hashes[file] = hashlib.sha256(a).hexdigest()
    runs = [read_run(first), read_run(second)]
    logs = [root/'logs/transport.ndjson' for root in (first, second)]
    if any(path.exists() for path in logs):
        for run, root, path in zip(runs, (first, second), logs):
            run['transport'] = summarize(path)
            run["first_definition_step"] = milestones(root)
            run['estimated_low_vram_samples'] = low_memory(root.with_name(root.name + '.window'))
    variants = [root/'logs/variant' for root in (first, second)]
    if any(v.exists() for v in variants):
        labels = [v.read_text().strip() for v in variants]
        if set(labels) != {'control', 'owners'}:
            raise ValueError('Expected control and owners')
        for run, label in zip(runs, labels):
            run['variant'] = label
    spread = {}
    if any(v.exists() for v in variants) or not all(run['complete'] for run in runs):
        return dict(input_hashes=hashes, runs=runs, spread=None)
    for k in ('relay_wall_s','agent_s','decode_tps','prefill_s','decode_s','decode_tokens','checks_s','downtime_s','grade_s'):
        values = [run['totals'][k] for run in runs]
        spread[k] = dict(min=min(values), median=round(median(values),4), max=max(values))
    return dict(input_hashes=hashes, runs=runs, spread=spread)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('first', type=Path)
    parser.add_argument('second', type=Path)
    parser.add_argument('output', type=Path)
    a = parser.parse_args()
    data = pair(a.first,a.second)
    with a.output.open('x') as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.write('\n')
