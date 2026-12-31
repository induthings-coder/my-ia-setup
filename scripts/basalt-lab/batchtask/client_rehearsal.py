"""Real sandboxed CLI, disposable public copy, synthetic loopback API only."""
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import tempfile
import threading

from freeze import verify_lock
from launch import Fixture, Rejection, agent
from package import prepare

MARKER = '# synthetic probe\n'
TOOL = 'toolu_probe'


class Synthetic(Fixture):
    def reply(self, body, status=200, stream=False):
        self.send_response(status)
        self.send_header('Content-Type', 'text/event-stream' if stream else 'application/json')
        self.end_headers()
        if stream:
            for event in body:
                self.wfile.write(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode())
        else:
            self.wfile.write(json.dumps(body).encode())

    def do_POST(self):
        server = self.server
        if self.headers.get('Authorization') != 'Bearer '+server.key:
            return self.reply({}, 401)
        path = self.path.partition('?')[0]
        if path == '/v1/messages/count_tokens':
            return self.reply(dict(input_tokens=42))
        if path != '/v1/messages':
            return self.reply({}, 404)
        size = int(self.headers.get('Content-Length', 0))
        if not 0 < size <= 2**20:
            return self.reply({}, 413)
        req = json.loads(self.rfile.read(size))
        server.calls += 1
        if server.deny:
            return self.reply(dict(type='error', error=dict(type='authentication_error',
                                                           message='probe')), 401)
        blocks = req['messages'][-1]['content']
        if isinstance(blocks, list) and any(
                b.get('type') == 'tool_result' and b.get('tool_use_id') == TOOL
                and not b.get('is_error') for b in blocks):
            server.confirmed = True
        write = not server.sent and any(t.get('name') == 'Write' for t in req.get('tools', []))
        if write:
            server.sent = True
            block = dict(type='tool_use', id=TOOL, name='Write', input={})
            payload = dict(file_path='/g/tests/probe.py', content=MARKER)
            delta = dict(type='input_json_delta', partial_json=json.dumps(payload))
        else:
            block = dict(type='text', text='')
            delta = dict(type='text_delta', text='OK')
        reason = 'tool_use' if write else 'end_turn'
        msg = dict(id=f'msg_probe{server.calls}', type='message', role='assistant',
                   model=req['model'], content=[], stop_reason=None, stop_sequence=None,
                   usage=dict(input_tokens=42, output_tokens=1))
        if not req.get('stream'):
            msg.update(content=[dict(block, input=payload) if write else dict(block, text='OK')],
                       stop_reason=reason)
            return self.reply(msg)
        server.streams += 1
        self.reply([
            dict(type='message_start', message=msg),
            dict(type='content_block_start', index=0, content_block=block),
            dict(type='content_block_delta', index=0, delta=delta),
            dict(type='content_block_stop', index=0),
            dict(type='message_delta', delta=dict(stop_reason=reason, stop_sequence=None),
                 usage=dict(output_tokens=5)),
            dict(type='message_stop')], stream=True)


def probe(deny=False):
    verify_lock(check_private=False)
    with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(('127.0.0.1', 0), Synthetic) as api:
        work = Path(tmp)/'work'
        prepare(work)
        api.key = secrets.token_hex(32)
        api.deny = deny
        api.calls = api.streams = 0
        api.sent = api.confirmed = False
        thread = threading.Thread(target=api.serve_forever, args=(.05,), daemon=True)
        thread.start()
        stats = {}
        rejection = None
        try:
            agent(work, 'sql', api.key, api.server_port, False, '', 8 if deny else 45, stats)
        except Rejection as exc:
            rejection = str(exc)
        finally:
            api.shutdown()
            thread.join()
        marker = work/'tests/probe.py'
        ok = (api.calls > 0 and rejection == 'timeout' and stats.get('api_retries', 0) > 0 and
              not stats.get('success') and not marker.exists()) if deny else (
              rejection is None and api.confirmed and api.streams >= 2 and
              stats['tools'] == 1 and not stats['tool_errors'] and not stats['malformed']
              and marker.is_file() and marker.read_text() == MARKER)
        return dict(deadline_s=8 if deny else 45, passed=ok, denied=deny, calls=api.calls, streams=api.streams,
                    tool_confirmed=api.confirmed, rejection=rejection, client=stats)


if __name__ == '__main__':
    reports = [probe(), probe(True)]
    print(json.dumps(reports, indent=2))
    raise SystemExit(int(not all(r['passed'] for r in reports)))
