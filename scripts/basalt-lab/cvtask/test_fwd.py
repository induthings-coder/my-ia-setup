"""Loopback only. The lab may stay silent for longer than TCP connect takes."""
from pathlib import Path
import socket
import json
import subprocess
import sys
import tempfile
import time
import unittest


class Relay(unittest.TestCase):
    def test_client_disconnect(self):
        self.exercise(True)

    def test_silent_intervals(self):
        self.exercise(False)

    def exercise(self, disconnect):
        with tempfile.TemporaryDirectory() as tmp, socket.socket() as lab:
            path = str(Path(tmp) / 'lab.sock')
            lab.bind(('127.0.0.1', 0))
            lab.listen()
            lab.settimeout(5)
            log = Path(tmp)/"transport"
            cmd = [sys.executable, '-I', str(Path(__file__).with_name('fwd.py')),
                   'unix-to-tcp', path, str(lab.getsockname()[1]), str(log)]
            with subprocess.Popen(cmd) as relay, socket.socket(socket.AF_UNIX) as client:
                try:
                    client.settimeout(16)
                    for _ in range(100):
                        if Path(path).exists():
                            break
                        time.sleep(.02)
                    client.connect(path)
                    client.sendall(b'q')
                    server, _ = lab.accept()
                    with server:
                        server.settimeout(5)
                        self.assertEqual(server.recv(1), b'q')
                        if disconnect:
                            client.shutdown(socket.SHUT_WR)
                            self.assertEqual(server.recv(1), b'')
                        else:
                            for chunk in (b'a', b'b'):
                                time.sleep(11)
                                server.sendall(chunk)
                                self.assertEqual(client.recv(1), chunk)
                            server.shutdown(socket.SHUT_WR)
                            self.assertEqual(client.recv(1), b'')
                        event = json.loads(log.read_text())
                        self.assertEqual(event['reader'], 'client' if disconnect else 'lab')
                        self.assertEqual(event['operation'], 'eof')
                        if not disconnect:
                            self.assertGreaterEqual(event['first_ms'], 10000)
                            self.assertGreaterEqual(event['gap_ms'], 10000)
                finally:
                    relay.terminate()
                    relay.wait(timeout=5)
