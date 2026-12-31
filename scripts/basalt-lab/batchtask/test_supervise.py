"""Loopback-only supervision and telemetry regressions."""
import io
import json
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer

from launch import Fixture, HERE, launch
from supervise import StandIn, supervise
from telemetry import Client, IdentityError, MAX_LINE, verify


class Probes(unittest.TestCase):
    def test_numeric_only(self):
        c = Client()
        private = 'secret-text'
        events = [
            dict(type='system',subtype='api_retry'),
            dict(type='system',subtype='compact_boundary'),
            dict(type='assistant',message=dict(content=[dict(type='tool_use',input=private)],
                                               usage=dict(input_tokens=2,cache_read_input_tokens=5))),
            dict(type='user',message=dict(content=[dict(type='tool_result',is_error=True)])),
            dict(type='result',is_error=False,subtype='success',result=private,num_turns=3,
                 usage=dict(input_tokens=True,output_tokens=17,cache_read_input_tokens=private))]
        data = b'bad\n'+b'a'*(MAX_LINE+1)+b'\n'+b'\n'.join(json.dumps(e).encode() for e in events)
        c.consume(io.BytesIO(data))
        s = c.stats
        self.assertNotIn(private,json.dumps(s))
        self.assertEqual((s['events'],s['malformed'],s['peak_context']),(5,2,7))
        self.assertEqual((s['tools'],s['tool_errors'],s['compactions'],s['api_retries']),(1,1,1,1))
        self.assertIsNone(s['input_tokens'])
        self.assertIsNone(s['cache_read_input_tokens'])
        self.assertEqual((s['turns'],s['output_tokens']),(3,17))

    def test_identity_fail_closed(self):
        credentials = []
        class Stub(Fixture):
            def do_GET(self):
                credentials.append('Authorization' in self.headers)
                if self.server.scenario == 'redirect':
                    self.send_response(302)
                    self.send_header('Location','/other')
                    self.end_headers()
                elif self.server.scenario == 'open' and self.path=='/v1/models':
                    self.send_response(200)
                    self.end_headers()
                elif self.server.scenario == 'model' and self.path=='/v1/models' and credentials[-1]:
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b'{"data":[{"id":"wrong"}]}')
                elif self.server.scenario == 'context':
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b'{"service":"basalt","status":"ok","loaded":true,"api_key":true,"model":"mistral5-nano","max_context":8192}')
                else:
                    super().do_GET()
        with ThreadingHTTPServer(('127.0.0.1',0),Stub) as srv:
            srv.key='fixture'
            thread=threading.Thread(target=srv.serve_forever,args=(.05,),daemon=True)
            thread.start()
            try:
                for scenario in ('redirect','open','model','context','wrong_key'):
                    credentials.clear()
                    srv.scenario=scenario
                    with self.subTest(scenario=scenario), self.assertRaises(IdentityError):
                        verify(srv.server_port,'invalid' if scenario=='wrong_key' else srv.key)
                    if scenario in ('redirect','open','context'):
                        self.assertNotIn(True,credentials)
                srv.scenario='normal'
                verify(srv.server_port,srv.key)
            finally:
                srv.shutdown()
                thread.join()
        with self.assertRaises(IdentityError):
            verify(8080,'unused')


class Windows(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'scenario'

    def test_identity_before_client(self):
        with patch('launch.verify',side_effect=IdentityError), patch('launch.execute') as run:
            self.assertFalse(launch(self.root))
            run.assert_not_called()
        self.assertEqual(json.loads((self.root/'attempts.ndjson').read_text())['result'],'identity')

    def test_result_error(self):
        self.assertFalse(launch(self.root,faults={('sql',0):'bad_result'},tries=1))
        self.assertEqual(json.loads((self.root/'attempts.ndjson').read_text())['result'],'client_result')

    def test_deadline_and_resume(self):
        service=StandIn()
        first=supervise(self.root,seconds=3,stall='sweep',service=service)
        self.assertEqual(first['reason'],'deadline')
        self.assertTrue(first['offline'] and first['restored'] and service.offline())
        self.assertEqual(json.loads((self.root/'run/state.json').read_text())['accepted'],['sql'])
        second=supervise(self.root,resume=True)
        self.assertEqual(second['reason'],'finished')
        self.assertTrue(second['restored'])
        self.assertGreater(second['peak_tree_rss_kib'],0)
        data=(self.root/'run/attempts.ndjson').read_text()
        self.assertNotIn('confidential',data)
        rows=[json.loads(line) for line in data.splitlines()]
        self.assertEqual([r['step'] for r in rows if r['result']=='accepted'],
                         ['sql','sweep','summary','report'])
        self.assertEqual(rows[1]['result'],'interrupted')
        self.assertEqual(rows[-1]['client']['output_tokens'],10)
        with self.assertRaises(ValueError):
            supervise(self.root,resume=True)

    def test_restore_failure(self):
        service=StandIn()
        start=service.start
        def fail_second():
            if service.port:
                raise RuntimeError('unavailable')
            start()
        with patch.object(service,'start',side_effect=fail_second):
            result=supervise(self.root,seconds=1,stall='sql',service=service)
        self.assertEqual(result['reason'],'restore_failed')
        self.assertFalse(result['restored'])

    def test_external_signal(self):
        with subprocess.Popen([sys.executable,'-B',str(HERE/'supervise.py'),str(self.root),
                               '--stall','sweep'],stdout=subprocess.PIPE) as proc:
            try:
                for _ in range(150):
                    if (self.root/'run/attempts.ndjson').exists():
                        break
                    time.sleep(.1)
                else:
                    self.fail('first stage did not finish')
                proc.send_signal(signal.SIGTERM)
                out,_ = proc.communicate(timeout=10)
                self.assertEqual(proc.returncode,130)
                result=json.loads(out)
                self.assertEqual(result['reason'],'cancelled')
                self.assertTrue(result['restored'])
            finally:
                if proc.poll() is None:
                    proc.kill()


class Freeze(unittest.TestCase):
    def test_drift(self):
        from freeze import verify_lock
        with patch('freeze.describe',return_value={'protocol':'different'}), self.assertRaises(ValueError):
            verify_lock()

    def test_private_material_after_close_only(self):
        import freeze
        original=freeze.sha
        def guarded(path):
            if path.is_relative_to(freeze.PRIVATE):
                raise AssertionError('private material requested')
            return original(path)
        with patch('freeze.sha',side_effect=guarded):
            freeze.verify_lock(check_private=False)
