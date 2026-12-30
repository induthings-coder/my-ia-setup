"""Offline summaries. The CPU test and the diagnostic image are separate."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median


def avx2(path):
    groups=defaultdict(list)
    with path.open() as f:
        for r in csv.DictReader(f):
            key = tuple(r[k] for k in ('projection','nt','nonzero_percent','experts'))
            groups[key].append(100*(1-float(r['avx2_us'])/float(r['stock_us'])))
    if len(groups)!=16 or any(len(v)!=6 for v in groups.values()):
        raise ValueError('incomplete ABBA measurement')
    for key,v in groups.items():
        print(*key, 'min/med/max %', *(round(fn(v),2) for fn in (min,median,max)))


def diagnostic(folder):
    with (folder/'cpu_jobs.csv').open() as f:
        jobs=list(csv.reader(f))[1:]
    with (folder/'mtp.csv').open() as f:
        mtp=list(csv.reader(f))[1:]
    def table(rows,n,width):
        if len(rows)!=n:
            raise ValueError('incomplete table')
        for i,row in enumerate(rows):
            if len(row)!=width or int(row[0])!=i or min(map(int,row))<0:
                raise ValueError('invalid row')
    table(jobs,29,10)
    table(mtp,512,4)
    steps=[sum(int(r[i]) for r in mtp) for i in range(1,4)]
    if not steps[0] or steps!=sorted(steps,reverse=True) or any(t%10 for t in steps):
        raise ValueError('invalid MTP totals')
    types=defaultdict(Counter)
    with (folder/'verify.txt').open() as f:
        for line in f:
            if not line.endswith('\n'):
                raise ValueError('truncated window')
            width,raw,a,out,kept,copy,grammar,neural,available=map(int,line.split())
            if not (1<=width<=32 and 0<=raw<width and 0<=a<width and 0<=out<=width and 0<=kept<=width
                    and copy in (0,1) and grammar in (0,1) and 0<=available<=3 and 0<=neural<width):
                raise ValueError('invalid window')
            src=('grammar' if grammar else 'anchor' if width==1 else 'lookup' if copy
                 else 'mtp' if neural==width-1<=available else 'other')
            c=types[src]
            c.update(windows=1,offered=width-1,accepted=a,emitted=out,kept=kept)
            if src=='mtp':
                for i in range(1,width):
                    c[f'proposed{i}']+=1
                    c[f'tested{i}']+=int(raw>=i-1)
                    c[f'accepted{i}']+=int(raw>=i)
    if not types or not sum(int(r[1]) for r in jobs[:28]):
        raise ValueError('missing CPU or verification coverage')
    return dict(mtp_rows=[v//10 for v in steps], verify=dict(types),
                cpu_jobs_by_nt=[sum(int(r[i]) for r in jobs[:28]) for i in range(2,10)],
                mtp_ring_visits=int(jobs[28][1]),mtp_cpu_jobs=sum(map(int,jobs[28][2:])))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--diagnostic',type=Path)
    p.add_argument('--avx2',type=Path,default=Path(__file__).with_name('avx2.csv'))
    a=p.parse_args()
    if a.diagnostic:
        print(diagnostic(a.diagnostic))
    else:
        avx2(a.avx2)
