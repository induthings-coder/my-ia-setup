"""CPU-only batchtask grader. Cases and expected outputs stay outside candidate mounts."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
PUBLIC = HERE/'public'
PRIVATE = Path.home()/'strata-poc/bench-private/batchtask-v1'
NODE = Path(os.environ.get('BATCH_NODE', Path.home()/'.local/opt/node-v22.23.4-linux-x64/bin/node')).resolve()
FILES = ('report.py', 'sweep.cpp', 'winners.sql', 'summary.ts')
COMMANDS = {'sweep': ['./sweep'], 'sql': ['python3','-I','sql_driver.py'],
            'summary': ['node','--experimental-strip-types','summary.ts'],
            'report': ['python3','report.py']}


def isolated(root, args, data='', build=None):
    cmd = ['timeout','-k','3','60','bwrap','--unshare-all','--die-with-parent','--new-session',
           '--clearenv','--setenv','PATH','/opt/bin:/usr/bin:/bin','--ro-bind',str(NODE),'/opt/bin/node','--setenv','HOME','/tmp',
           '--setenv','PYTHONDONTWRITEBYTECODE','1','--ro-bind','/usr','/usr',
           '--symlink','usr/bin','/bin','--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64',
           '--proc','/proc','--dev','/dev','--tmpfs','/tmp','--ro-bind',str(root),'/g','--chdir','/g']
    if build:
        cmd.extend(['--bind',str(build),'/build'])
    cmd.extend(['prlimit','--cpu=30','--fsize=33554432','--core=0','--',*args])
    with tempfile.TemporaryFile() as output:
        p = subprocess.run(cmd, input=data.encode(), stdout=output, stderr=subprocess.DEVNULL)
        if p.returncode:
            raise RuntimeError(f'exit {p.returncode}')
        output.seek(0)
        return output.read().decode()


def evaluate(root, stage, pairs):
    inputs, expected = zip(*pairs)
    if stage == 'sweep':
        lines = [str(len(inputs))]
        for spans in inputs:
            lines.append(str(len(spans)))
            lines.extend(f'{a} {b}' for a,b in spans)
        raw = isolated(root, COMMANDS[stage], '\n'.join(lines)+'\n')
        rows = raw.splitlines()
        if not all(re.fullmatch(r'[0-9]+ [0-9]+', row) for row in rows):
            raise ValueError('bad interval format')
        actual = [list(map(int, row.split())) for row in rows]
    else:
        raw = isolated(root, COMMANDS[stage], json.dumps(inputs))
        actual = json.loads(raw)
    if type(actual) is not list or len(actual) != len(expected):
        raise ValueError('output shape')
    return sum(json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True)
               for a,b in zip(actual,expected))


def grade(candidate, suites):
    report = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)/'work'
        root.mkdir()
        for name in FILES:
            path = candidate/name
            if not stat.S_ISREG(path.lstat().st_mode) or path.stat().st_size > 1_000_000:
                raise ValueError('expected a small regular source file')
            shutil.copyfile(path, root/name)
        shutil.copyfile(PUBLIC/'schema.sql',root/'schema.sql')
        shutil.copyfile(HERE/'sql_driver.py',root/'sql_driver.py')
        build = Path(tmp)/'build'
        build.mkdir()
        try:
            isolated(root,['g++','-std=c++20','-O2','sweep.cpp','-o','/build/sweep'],build=build)
            binary = build/'sweep'
            if not stat.S_ISREG(binary.lstat().st_mode):
                raise ValueError('expected regular binary')
            shutil.copyfile(binary,root/'sweep')
            (root/'sweep').chmod(0o700)
        except (RuntimeError, ValueError, OSError):
            report['build_failed'] = True
        for stage, pairs in suites.items():
            entry = report[stage] = dict(total=len(pairs), passed=0)
            start = time.monotonic()
            try:
                entry['passed'] = evaluate(root,stage,pairs)
            except (ValueError,RuntimeError,RecursionError) as error:
                entry['error'] = type(error).__name__
            entry['seconds'] = round(time.monotonic()-start,3)
    return report


def cases(public):
    if public:
        a,b = [json.loads((PUBLIC/name).read_text()) for name in ('example.json','expected.json')]
        return {'report':list(zip(a,b,strict=True))}
    path = PRIVATE/'cases.py'
    spec = importlib.util.spec_from_file_location('private_cases',path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('candidate',type=Path)
    parser.add_argument('--public',action='store_true')
    args = parser.parse_args()
    if not args.public and (args.candidate.resolve().parent/'state.json').exists():
        parser.error('use finish.py for managed runs')
    suites = cases(args.public)
    report = grade(args.candidate,suites)
    print(json.dumps(report,indent=2))
    raise SystemExit(int(any(report[k]['passed'] != len(v) for k,v in suites.items())
                         or report.get('build_failed',False)))
