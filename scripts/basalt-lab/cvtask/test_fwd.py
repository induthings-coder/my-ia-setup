"""Loopback only. The lab may stay silent for longer than TCP connect takes."""
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest


class Relay(unittest.TestCase):
    def test_silent_intervals(self):
        with tempfile.TemporaryDirectory() as tmp, socket.socket() as lab:
            path = str(Path(tmp) / 'lab.sock')
            lab.bind(('127.0.0.1', 0))
            lab.listen()
            lab.settimeout(5)
            cmd = [sys.executable, '-I', str(Path(__file__).with_name('fwd.py')),
                   'unix-to-tcp', path, str(lab.getsockname()[1])]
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
                        for chunk in (b'a', b'b'):
                            time.sleep(11)
                            server.sendall(chunk)
                            self.assertEqual(client.recv(1), chunk)
                        server.shutdown(socket.SHUT_WR)
                        self.assertEqual(client.recv(1), b'')
                finally:
                    relay.terminate()
                    relay.wait(timeout=5)
