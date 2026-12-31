"""Offline checks for 4C diagnostics."""
import json
from pathlib import Path
import tempfile
import unittest

from transport import low_memory, milestones, summarize


class Telemetry(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_intervals(self):
        (self.root/'server.log').write_text(
            '1970-01-01T00:00:10Z s1 done  pp=300/0c 3.0s  tg=200 100.0t/s end=stop\n')
        (self.root/'samples.csv').write_text('ts,gpu_free\n1,2000\n6,1500\n7,2048\n9,700\n')
        self.assertEqual(low_memory(self.root), dict(prefill=1, decode=1, unassigned=1))

    def test_transport(self):
        path = self.root/'log'
        event = dict(reader='lab', operation='recv', errno=104, first_ms=10000, gap_ms=10001)
        path.write_text(json.dumps(event))
        summary = summarize(path)
        self.assertEqual(summary['errno_counts'], {104: 1})
        self.assertEqual(summary['first_over_10s'], 0)
        self.assertEqual(summary['gap_over_10s'], 1)
        path.write_text(json.dumps(dict(event, reader='private')))
        with self.assertRaises(ValueError):
            summarize(path)

    def test_first_definition(self):
        for n in (2, 3):
            path = self.root/f'ckpt/s{n}/vsx'
            path.mkdir(parents=True)
            (path/'segment.py').write_text('def segment_view(): pass\ndef unrelated(): pass\n')
        self.assertEqual(milestones(self.root), {'segment_view': 2})
