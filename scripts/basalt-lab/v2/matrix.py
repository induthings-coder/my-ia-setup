"""Generate isolated data directories and a plan. Never starts Docker."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
WORKERS=(17,26,14,24,16,22,18,20)
SPECS=(4,3,2)


def main(root):
    root=root.resolve()
    if root.is_relative_to((Path.home()/'strata-poc').resolve()):
        raise ValueError('outside strata-poc only')
    root.mkdir(mode=0o700)
    with (root/'plan.csv').open('x') as out:
        writer=csv.writer(out)
        writer.writerow(['case','workers','spec','image','stats'])
        def case(name,workers,spec,diag=False):
            folder=root/name
            subprocess.run([sys.executable,'-B',HERE.parent/'config.py',folder,'--spec',str(spec)],check=True)
            file=folder/'basalt_config.json'
            cfg=json.loads(file.read_text())
            cfg['models'][0]['pool-workers']=workers
            if diag:
                cfg['models'][0]['draft-log']='/data/draft.log'
            file.write_text(json.dumps(cfg,indent=2)+'\n')
            writer.writerow([name,workers,spec,'basalt:0.12.0-coder'+('-v2' if diag else ''),int(diag)])
        case('diag17',17,4,True)
        case('diag26',26,4,True)
        for i in range(len(SPECS)):
            order=WORKERS if i%2==0 else WORKERS[::-1]
            for w in order:
                spec=SPECS[(i+WORKERS.index(w))%3]
                case(f'w{w}s{spec}',w,spec)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('new_directory',type=Path)
    main(p.parse_args().new_directory)
