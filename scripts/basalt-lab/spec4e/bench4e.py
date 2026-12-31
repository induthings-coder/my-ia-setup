"""One lab start of phase 4E: automatic settings against 17 workers and spec 3. Numbers only; answers are not kept.

bench4e.py <start folder> <key file>     env: LAB_PORT=18080 (8080 is refused)
Every start sends the same requests in the same order: 2 warm-ups (not measured; the engine picks its worker count
there), 16 coding prompts cut at 800 tokens, a ~20K-token document with 3 follow-up turns, and one full function that
must pass 501 checks. The cut keeps answer length, which varies a lot between runs, out of the comparison.
Temperature 1 with a fixed seed, like an agent client; greedy decoding would flatter speculation.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from experiment import TASK, TRAIN, VALID  # noqa: E402

PROMPTS = TRAIN + VALID + [
    'Review this design for races and propose fixes: several Python workers claim jobs from one SQLite table with a lease column.',
    'Write a JSON Schema for an inspection report with nested defects, plus three valid and three invalid example documents.']
CUT, WARM = 800, 2
HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def document():
    text = (Path.home()/'strata-poc/bench/cvtask/SPEC.md').read_text()
    text += ''.join(f.read_text() for f in sorted((Path.home()/'projects/vision-ad/docs').glob('*.md')))
    return text


def plan():
    """(name, measured, max_tokens, messages): identical for every start. Follow-ups use canned replies."""
    user = lambda s: dict(role='user', content=s)
    out = [(f'warm{i}', False, 1200, [user(f'Warm-up {i}. '+TRAIN[i])]) for i in range(WARM)]
    out += [(f'cut{i:02}', True, CUT, [user(p)]) for i, p in enumerate(PROMPTS)]
    talk = [user('Project documents:\n'+document()+'\n\nWrite Python dataclasses for the main records, with validation.')]
    for i, ask in enumerate(('Now write unit tests for them.', 'Now add JSON load and save functions.', None)):
        out.append((f'ctx{i}', True, CUT, list(talk)))
        if ask:
            talk += [dict(role='assistant', content='Done.'), user(ask)]
    out.append(('gaps', False, 8192, [user(TASK+'Return only Python, no markdown or tests.')]))
    return out


def ask(port, key, name, cap, messages):
    data = json.dumps(dict(model='mistral5-nano', temperature=1, seed=527, stream=True, max_tokens=cap,
                           stream_options={'include_usage': True}, messages=messages)).encode()
    req = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', data,
                                 {'Authorization': 'Bearer '+key, 'Content-Type': 'application/json'})
    start, first, text, usage, timings, finish = time.monotonic(), None, '', {}, {}, ''
    with HTTP.open(req, timeout=300) as res:
        for line in res:
            if not line.startswith(b'data: {'):
                continue
            d = json.loads(line[6:])
            usage, timings = d.get('usage') or usage, d.get('timings') or timings
            for c in d.get('choices') or []:
                delta = c.get('delta') or {}
                finish = c.get('finish_reason') or finish
                if first is None and any(delta.get(k) for k in ('reasoning_content', 'reasoning', 'content')):
                    first = time.monotonic()
                text += delta.get('content') or ''
    end = time.monotonic()
    n = usage['completion_tokens']
    if first is None or n < 2:
        raise RuntimeError('Empty response')
    return dict(name=name, input=usage['prompt_tokens'], cached=(usage.get('prompt_tokens_details') or {}).get('cached_tokens'),
                out=n, finish=finish, ttft=round(first-start, 3), wall=round(end-start, 3),
                ms_per_token=round(1000*(end-first)/(n-1), 4), draft_n=timings.get('draft_n'),
                accepted=timings.get('draft_n_accepted'), request_sha=hashlib.sha256(data).hexdigest()), text


def passes(answer):
    code = re.sub(r'^\x60{3}(?:python|py)?\s*|\s*\x60{3}$', '', answer.strip())
    run = subprocess.run(['timeout', '10', 'bwrap', '--unshare-all', '--die-with-parent', '--new-session', '--clearenv',
                          '--ro-bind', '/usr', '/usr', '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64',
                          '--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp', '/usr/bin/python3', '-IB', '-'],
                         input=code+'\n'+(ROOT/'checks_gaps.txt').read_text(), capture_output=True, text=True)
    return run.returncode == 0 and run.stdout.strip() == '501/501'


def main(folder, keyfile):
    port = int(os.environ.get('LAB_PORT', 18080))
    if port == 8080:
        raise SystemExit('port 8080 is production')
    key = keyfile.read_text().strip()
    with (folder/'runs.jsonl').open('x') as out:
        for name, measured, cap, messages in plan():
            row, text = ask(port, key, name, cap, messages)
            row['measured'] = measured
            if name == 'gaps':
                row['ok'] = passes(text)
            print(json.dumps(row), file=out, flush=True)
            print(folder.name, name, row['input'], row['out'], row['ttft'], row['ms_per_token'], row.get('ok', ''), flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
