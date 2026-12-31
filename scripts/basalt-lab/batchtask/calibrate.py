"""Reproduce the local calibration. No private inputs, outputs or solutions exported."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

from grade import PRIVATE, PUBLIC, cases, grade


def main():
    spec = importlib.util.spec_from_file_location('controls',PRIVATE/'controls.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    suites = cases(False)
    report = {}
    for label, inputs in [('public',cases(True)),('private',suites)]:
        result = grade(PRIVATE/'ref', inputs)
        if result.get('build_failed') or any(r['passed'] != r['total'] for r in result.values()):
            raise RuntimeError('reference failed')
        report[label] = result
    report['mismatches_by_negative_control'] = module.calibrate(grade, suites)
    if len(report['mismatches_by_negative_control']) != 7:
        raise RuntimeError('unexpected controls')
    starter = grade(PUBLIC,cases(True))
    if not starter.get('build_failed') or starter['report']['passed']:
        raise RuntimeError('empty starter accepted')
    report['empty_starter_rejected'] = True
    for label,root in [('public_sha256',PUBLIC),('private_sha256',PRIVATE)]:
        report[label] = {str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest()
                         for f in sorted(root.rglob('*')) if f.is_file() and '__pycache__' not in f.parts}
    with Path(sys.argv[1]).open('x') as out:
        json.dump(report,out,indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
