"""CPU-only checks for the experimental policy and one-step sensitivity."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import replay


class PolicyTests(unittest.TestCase):
    def test_policy(self):
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder)/'policy'
            subprocess.run(['g++', '-std=c++17', '-I', str(Path(__file__).parent),
                            '-x', 'c++', '-', '-o', exe], check=True, text=True, input=r'''
#include "coder_mtp.hpp"
using namespace basalt::program::serve::coder_mtp;
static_assert(plan(3,3,3,2,true,true) == 2);
static_assert(plan(3,3,2,2,true,true) == 3);
static_assert(plan(3,3,3,2,false,true) == 3);
static_assert(plan(3,4,3,3,true,true) == 3);
static_assert(plan(3,3,3,1,true,true) == 3);
static_assert(plan(0,3,3,2,true,true) == 0);
static_assert(plan(2,3,3,2,true,true) == 2);
int main() { return plan(3,3,3,2,true,enabled()); }
''')
            for value in (None, '', '0', '1', '10', 'true'):
                env = {} if value is None else {'BASALT_CODER_MTP':value}
                self.assertEqual(subprocess.run([exe], env=env).returncode,
                                 2 if value == '1' else 3)


class ReplayTests(unittest.TestCase):
    def test_sensitivity(self):
        rows = [(2,1,1,2,2,0,0,1,2), (3,2,2,3,3,0,0,2,2),
                (3,2,2,3,3,0,0,2,3), (4,3,3,4,4,0,0,3,3),
                (4,0,0,1,1,0,0,3,3)]
        clocks = [(2,1),(3,2),(3,2),(5,2),(99,99)]
        req = dict(name='example', timings=dict(predicted_n=13, predicted_ms=130))
        with patch.object(replay, 'requests', return_value=[(req, rows, clocks)]):
            result = replay.summarize(None)
        self.assertEqual(result['observed'], dict(plain_t3=2, candidate=1,
                                                 offered=1, reached=1, accepted=1))
        self.assertEqual(result['post_gap_ms'], 1)
        self.assertEqual([x['break_even_ms'] for x in result['sensitivity']], [10,9,8])

    def test_copy_and_grammar(self):
        plain = (3,2,2,3,3,0,0,2,3)
        for copy, grammar in [(1,0),(0,1)]:
            special = (4,3,3,4,4,copy,grammar,3,3)
            counts, _, _ = replay.summarize_request([plain,special,plain], [(1,1)]*3)
            self.assertEqual(counts, dict(plain_t3=1, candidate=1, other_next=1))

    def test_missing_data(self):
        with self.assertRaisesRegex(ValueError, 'desalineados'):
            replay.summarize_request([], [(1,2)])
        with patch.object(replay, 'requests', return_value=[]):
            with self.assertRaisesRegex(ValueError, 'Sin ventanas'):
                replay.summarize(None)


if __name__ == '__main__':
    unittest.main()
