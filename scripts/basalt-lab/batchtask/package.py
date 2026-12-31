"""Prepare the public task without exposing the judge or a previous solution."""
import argparse
from pathlib import Path
import shutil

SOURCE = Path(__file__).resolve().parent/'public'
START = ('SPEC.md','schema.sql','example.json','expected.json','report.py',
         'sweep.cpp','summary.ts','winners.sql')


def prepare(dest):
    dest.mkdir(mode=0o700)
    for name in START:
        src = SOURCE/name
        if not src.is_file() or src.is_symlink():
            raise ValueError('unexpected public file')
        shutil.copyfile(src,dest/name)
    (dest/'tests').mkdir()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination',type=Path)
    prepare(parser.parse_args().destination)
