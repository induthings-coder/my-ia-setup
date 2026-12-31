"""Loopback preflight and content-free counters for the Batchtask client."""
import http.client
import json
import subprocess
import threading
import time

MODEL = 'mistral5-nano'
CONTEXT = 262144
MAX_LINE = 1024 * 1024


class IdentityError(Exception):
    pass


def verify(port, key):
    """No proxies, redirects or inference. Send the credential only after public checks."""
    def get(path, status, authenticated=False):
        conn = http.client.HTTPConnection('127.0.0.1', port, timeout=3)
        try:
            headers = {'Authorization': 'Bearer '+key} if authenticated else {}
            conn.request('GET', path, headers=headers)
            reply = conn.getresponse()
            raw = reply.read(65537)
            if reply.status != status or len(raw) > 65536:
                raise IdentityError
            if status == 200:
                return json.loads(raw)
        finally:
            conn.close()

    if not 1024 <= port <= 65535 or port == 8080:
        raise IdentityError
    try:
        h = get('/health', 200)
        if not (h['service'] == 'basalt' and h['status'] == 'ok' and h['loaded'] is True
                and h['model'] == MODEL and h['max_context'] == CONTEXT and h['api_key'] is True):
            raise IdentityError
        get('/v1/models', 401)
        models = get('/v1/models', 200, True)['data']
        if not (isinstance(models,list) and len(models)==1 and models[0]['id']==MODEL
                and models[0]['meta']['n_ctx']==CONTEXT and models[0]['owned_by']=='basalt' and models[0]['status']['value']=='loaded'):
            raise IdentityError
    except (OSError, ValueError, KeyError, TypeError, RecursionError, http.client.HTTPException):
        raise IdentityError from None


def number(value):
    return value if type(value) is int and 0 <= value < 2**53 else None


class Client:
    """Read stream-json in memory. Persist only counters with fixed keys."""
    def __init__(self):
        self.start = time.monotonic()
        self.stats = dict(events=0, malformed=0, tools=0, tool_errors=0, api_retries=0,
                          compactions=0, first_assistant_s=None, peak_context=0,
                          input_tokens=None, output_tokens=None, cache_read_input_tokens=None,
                          cache_creation_input_tokens=None, turns=None, results=0, success=False)

    def consume(self, pipe):
        s = self.stats
        while raw := pipe.readline(MAX_LINE+1):
            if len(raw) > MAX_LINE:
                s['malformed'] += 1
                while raw and not raw.endswith(b'\n'):
                    raw = pipe.readline(MAX_LINE+1)
                continue
            try:
                event = json.loads(raw)
                if not isinstance(event,dict):
                    raise ValueError
            except (ValueError,RecursionError):
                s['malformed'] += 1
                continue
            s['events'] += 1
            kind = event.get('type')
            s['api_retries'] += event.get('subtype') == 'api_retry'
            s['compactions'] += event.get('subtype') == 'compact_boundary'
            if kind == 'assistant' and s['first_assistant_s'] is None:
                s['first_assistant_s'] = round(time.monotonic()-self.start,3)
            msg = event.get('message')
            if isinstance(msg,dict):
                usage = msg.get('usage')
                if isinstance(usage,dict):
                    size = sum(number(usage.get(k)) or 0 for k in (
                        'input_tokens','cache_read_input_tokens','cache_creation_input_tokens'))
                    s['peak_context'] = max(s['peak_context'],size)
                parts = msg.get('content')
                if isinstance(parts,list):
                    for part in parts:
                        if isinstance(part,dict):
                            s['tools'] += part.get('type') == 'tool_use'
                            s['tool_errors'] += part.get('type') == 'tool_result' and part.get('is_error') is True
            if kind == 'result':
                s['results'] += 1
                s['success'] = (event.get('subtype') == 'success' and event.get('is_error') is False)
                s['turns'] = number(event.get('num_turns'))
                usage = event.get('usage')
                if isinstance(usage,dict):
                    for field in ('input_tokens','output_tokens','cache_read_input_tokens','cache_creation_input_tokens'):
                        s[field] = number(usage.get(field))


def execute(cmd,key,timeout,stats):
    client = Client()
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as p:
        reader = threading.Thread(target=client.consume,args=(p.stdout,),daemon=True)
        reader.start()
        try:
            p.stdin.write((key+'\n').encode())
            p.stdin.close()
            return p.wait(timeout=timeout)
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            reader.join(timeout=3)
            stats.update(client.stats)
            if reader.is_alive():
                stats['success'] = False
