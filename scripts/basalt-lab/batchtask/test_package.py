from pathlib import Path
import tempfile
import unittest

from package import START, prepare


class Package(unittest.TestCase):
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/'new'
            prepare(dest)
            self.assertEqual({p.name for p in dest.iterdir()}, set(START)|{'tests'})
            self.assertEqual(list((dest/'tests').iterdir()), [])
            self.assertFalse(any(p.is_symlink() for p in dest.iterdir()))
            for name in ('report.py','sweep.cpp','summary.ts','winners.sql'):
                self.assertEqual((dest/name).read_bytes(), b'')
            with self.assertRaises(FileExistsError):
                prepare(dest)
