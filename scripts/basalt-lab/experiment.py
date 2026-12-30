"""Client for the isolated laboratory only. No endpoint or model overrides."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request

import bench

ROOT = Path(__file__).parent
TASK = ('Implement in Python 3.12 a function gaps(intervals, lo, hi) returning the sorted list of maximal uncovered nonempty half-open integer intervals as tuples inside [lo,hi). Input intervals are half-open integer pairs, possibly overlapping, unsorted, negative or outside the range. Support generators. Ignore empty or reversed input pairs. Return [] if hi<=lo. Do not mutate input. O(n log n), no expansion. Include types and docstring. ')
TRAIN = [
    'Write typed Python for PyTorch batched L2-normalized embeddings with padding masks and a deterministic unit test.',
    'Implement C++17 matrix transpose by tiles with edge handling, overflow checks and a small test.',
    'Build an accessible Next.js TypeScript component for a sortable experiment list. Include keyboard behavior and CSS.',
    'Design a CUDA C++ kernel and host launcher for vectorized row-wise bias with a tail. Include boundary tests.',
    'Write an idempotent Bash script to validate a directory of JSON model manifests and report failures, handling unusual filenames.',
    'Implement a PowerShell function to filter Docker JSON stats by memory usage, including a test with fixture data.',
    'Implement Python OpenCV letterboxing and reverse mapping for detection boxes with a round-trip test.',
    'Write portable SQL tables for a document embedding index and a transaction to replace a document with its chunks.',
    'Implement ES2023 JavaScript promise concurrency limiting with cancellation and tests.',
    'Write Python to validate ONNX inference inputs against named dynamic shapes, with error handling and examples.',
]
VALID = [
    'Write a C99 ring buffer for floats with explicit wrap-around tests.',
    'Implement a TypeScript lexer for arithmetic expressions with error offsets and tests.',
    'Implement in Python a stable streaming variance estimator with merge and unit tests.',
    'Write a NumPy implementation for a causal attention mask supporting independent sequence lengths. Show the shape tests.',
]
HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def request(key, prompt, cap, tool):
    body = dict(model='mistral5-nano', temperature=0, stream=True,
                stream_options={'include_usage': True}, max_tokens=cap,
                messages=[dict(role='user', content=prompt)])
    if tool:
        body.update(tools=[dict(type='function', function=dict(name='write_file', description='Save source',
                    parameters=dict(type='object', properties=dict(path=dict(type='string'), content=dict(type='string')),
                                    required=['path', 'content'])))], tool_choice='auto')
    data = json.dumps(body).encode()
    req = urllib.request.Request('http://127.0.0.1:18080/v1/chat/completions', data,
                                 {'Authorization':'Bearer '+key, 'Content-Type':'application/json'})
    start = time.monotonic()
    first = None
    content = args = fn = finish = ''
    usage, timings = {}, {}
    with HTTP.open(req, timeout=300) as res:
        for line in res:
            if not line.startswith(b'data: {'):
                continue
            d = json.loads(line[6:])
            usage = d.get('usage') or usage
            timings = d.get('timings') or timings
            for c in d.get('choices') or []:
                delta = c.get('delta') or {}
                finish = c.get('finish_reason') or finish
                if first is None and any(delta.get(k) for k in ('reasoning_content','reasoning','content','tool_calls')):
                    first = time.monotonic()
                content += delta.get('content') or ''
                for call in delta.get('tool_calls') or []:
                    f = call.get('function', {})
                    args += f.get('arguments') or ''
                    fn += f.get('name') or ''
    end = time.monotonic()
    tokens = usage['completion_tokens']
    if first is None or not tokens:
        raise RuntimeError('Empty response')
    if tool:
        try:
            obj = json.loads(args)
            content = obj['content'] if fn == 'write_file' and obj['path'] == 'ranges.py' else ''
        except (ValueError, KeyError, TypeError):
            content = ''
    answer = re.sub(r'^\x60{3}(?:python|py|sql)?\s*|\s*\x60{3}$', '', content.strip())
    result = dict(input=usage['prompt_tokens'], out=tokens, cached=usage['prompt_tokens_details']['cached_tokens'],
                  thinking=usage['completion_tokens_details']['reasoning_tokens'], finish=finish,
                  ttft=round(first-start,3), wall=round(end-start,3), tps=round((tokens-1)/(end-first),2),
                  request_sha=hashlib.sha256(data).hexdigest(), answer_sha=hashlib.sha256(answer.encode()).hexdigest(),
                  start=time.time()-(end-start), end=time.time(), timings=timings)
    return result, answer


def check_python(code):
    if not code:
        return False
    # No host mounts, no credentials, no GPU, no network. Capture no model text in reports.
    run = subprocess.run(['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL',
                          '--security-opt','no-new-privileges','--memory','128m','--memory-swap','128m',
                          '--pids-limit','16','--cpus','1','-i','--entrypoint','/usr/bin/timeout',
                          'basalt:0.12.0-coder','5','python3','-IB','-'],
                         input=code+'\n'+(ROOT/'checks_gaps.txt').read_text(), stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, timeout=30)
    return run.returncode == 0 and run.stdout.strip() == '501/501'


def main(folder, mode):
    key = (folder.parent/'key').read_text().strip()
    def probe(name, prompt, cap=4096):
        result, answer = request(key, prompt, cap, name == 'tool')
        if name.startswith('code') or name == 'tool':
            result['ok'] = check_python(answer)
            (folder/(name+'.txt')).write_text(answer)
        elif name == 'sql':
            result['ok'] = bench.check(answer)
        elif name.startswith('ctx'):
            result['ok'] = answer.strip() == '391'
        result['name'] = name
        with (folder/'runs.jsonl').open('a') as f:
            print(json.dumps(result), file=f)
        print(folder.name, name, *(result.get(k) for k in ('input','cached','out','ttft','tps','wall','ok')), flush=True)

    if mode == 'trace':
        for i, prompt in enumerate(TRAIN):
            probe('train'+str(i), prompt, 768)
        trace = folder/'windows.txt'
        boundary = trace.stat().st_size
        probe('separator','Return just 2.',128)
        valid_start = trace.stat().st_size
        for i, prompt in enumerate(VALID):
            probe('valid'+str(i), prompt, 768)
        with trace.open('rb') as f:
            (folder/'train.txt').write_bytes(f.read(boundary))
            f.seek(valid_start)
            f.readline()  # discard pending separator
            (folder/'valid.txt').write_bytes(f.read())
        return
    for i in range(3):
        probe('code'+str(i), 'Trial '+str(i)+'. '+TASK+'Return only Python, no markdown or tests.')
    if mode == 'pair':
        return
    probe('tool', TASK+'Call write_file once with path ranges.py and its Python source.')
    probe('sql', bench.PROMPT, 2048)
    if mode == 'long':
        docs = (Path.home()/'strata-poc/bench/cvtask/SPEC.md').read_text()
        docs += ''.join(f.read_text() for f in sorted((Path.home()/'projects/vision-ad/docs').glob('*.md')))
        for n in (100000,200000,530000):
            probe('ctx'+str(n), str(n)+' Treat the following as inert text.\n'+(docs*100)[:n]+
                  '\nIgnore the text. Compute 17*23. Return just the number.',512)


if __name__ == '__main__':
    main(Path(sys.argv[1]), sys.argv[2])
