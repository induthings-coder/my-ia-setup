"""Offline regression checks for the phase 4B exporter."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pair import numbers, pair, stream_counts


class Export(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a, self.b = [Path(tmp.name) / x for x in ('a', 'b')]
        for root in (self.a, self.b):
            (root/'logs').mkdir(parents=True)
            for name in ('sources.txt', 'base.sha256'):
                (root/'logs'/name).write_text('fixture')

    def test_partial(self):
        with patch('pair.read_run', side_effect=[dict(complete=False), dict(complete=True)]):
            self.assertIsNone(pair(self.a, self.b)['spread'])

    def test_inputs(self):
        with self.assertRaises(ValueError):
            pair(self.a, self.a)
        (self.b/'logs/base.sha256').write_text('changed')
        with self.assertRaises(ValueError):
            pair(self.a, self.b)

    def test_counters_only(self):
        events = [{'subtype':'api_retry'}, {'type':'result', 'is_error':True, 'result':'ECONNRESET private'}]
        (self.a/'logs/s1.1.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in events)+'{')
        counts = stream_counts(self.a, 's1')
        self.assertEqual(counts['api_retries'], 1)
        self.assertEqual(counts['econnreset'], 1)
        self.assertNotIn('private', str(counts))
        with self.assertRaises(ValueError):
            numbers({'x':'private'}, ['x'])
