from pathlib import Path
import tempfile
import subprocess
import unittest
import csv
import json
import analyze
import matrix
import screen
import reconcile
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

class Stats(unittest.TestCase):
    def test_alignment(self):
        windows = ('1 0 0 1 1 0 0 0 0\n3 2 2 3 3 0 0 2 2\n'
                   '4 3 3 4 4 0 0 3 3\n4 3 3 4 4 1 0 0 3\n')
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d/'verify.txt').write_text(windows)
            (d/'draft.log').write_text('R temp=0 S=4\nW 1 0 0\nW 1 0 0\nW 3 2 0\nW 4 3 0\nW 4 3 1\n')
            metrics = dict(decode_windows=4, draft_n=8, draft_n_accepted=8)
            req = dict(name='fixture', out=13, timings=metrics)
            (d/'runs.jsonl').write_text(json.dumps(req)+'\n')
            with patch.object(analyze, 'diagnostic', return_value={'mtp_rows':[3,3,2]}):
                result = reconcile.crosscheck(d)
                self.assertTrue(result['requests'][0]['aligned_after_first'])
                groups = result['third_by_previous_width']
                self.assertEqual(groups['T3']['accepted'],1)
                self.assertEqual(groups['T4+']['computed'],1)
                self.assertEqual(groups['T4+']['accepted'],0)
                metrics['draft_n'] += 1
                (d/'runs.jsonl').write_text(json.dumps(req)+'\n')
                with self.assertRaises(ValueError):
                    reconcile.crosscheck(d)

    def test_short(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'run'
            matrix.main(d)
            groups={}
            for case in screen.CASES:
                rows=[dict(name=n, pool_size=case[1:3], workers=None, samples=4, ok=True,
                           finish='stop', slots='76',tier_gib='6.77',request_sha=n,
                           input=20,cached=0,wall=2,out=100,thinking=40,ttft=.2,tps=55)
                      for n in ('code0','code1','code2','tool','sql')]
                with patch.object(screen.report,'collect',return_value=rows):
                    groups[case]=screen.check(d/case)
            with redirect_stdout(StringIO()) as out:
                screen.compare(groups)
                groups['w26s3'][0]['slots']='75'
                screen.compare(groups)
                self.assertIn('omitir contraste',out.getvalue())
                groups['w26s3'][1]['cached']=5
                with self.assertRaises(ValueError):
                    screen.compare(groups)

    def test_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            header=Path(__file__).with_name('coder_stats.hpp').read_text()
            cpp=header.replace('/data/',tmp+'/').replace('#pragma once','')+"""
using namespace basalt::models::mistral5;
int main() {
    CoderMtp mt;
    int32_t ids[30];
    mt.ids=ids;
    for(int i=0;i<30;i++) ids[i]=i;
    if(!mt.record(3,10) || !mt.record(2,10) || !mt.record(1,10)) return 1;
    ids[29]=28;
    if(mt.record(3,10)) return 2;
    ids[29]=512;
    if(mt.record(3,10)) return 3;
    mt.save();
    CoderCpu cpu;
    cpu.enabled=true;
    cpu.visits[1]=5; cpu.jobs[1][1]=7; cpu.jobs[1][2]=2;
    cpu.visits[28]=3; cpu.jobs[28][1]=4;
    cpu.save();
}"""
            subprocess.run(['c++','-std=c++20','-x','c++','-','-o',d/'test'],input=cpp,text=True,check=True)
            subprocess.run([d/'test'],check=True)
            log=d/'verify.txt'
            log.write_text('4 2 2 3 3 0 0 3 3\n2 0 0 1 1 0 0 1 2\n3 2 2 3 3 1 0 0 0\n2 1 0 1 1 0 1 1 1\n')
            result=analyze.diagnostic(d)
            self.assertEqual(result['mtp_rows'],[3,2,1])
            self.assertEqual(result['cpu_jobs_by_nt'][:2],[7,2])
            self.assertEqual(result['mtp_cpu_jobs'],4)
            self.assertEqual(result['verify']['mtp']['tested2'],1)
            self.assertEqual(result['verify']['mtp']['accepted3'],0)
            self.assertEqual(result['verify']['lookup']['accepted'],2)
            log.write_text('4 4 2 3 3 0 0 3 3\n')
            with self.assertRaises(ValueError):
                analyze.diagnostic(d)

    def test_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'run'
            matrix.main(d)
            with (d/'plan.csv').open() as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),26)
            self.assertEqual(len({(r['workers'],r['spec']) for r in rows if r['stats']=='0'}),24)
            for row in rows:
                cfg=json.loads((d/row['case']/'basalt_config.json').read_text())
                self.assertEqual(cfg['engine']['vram-reserve-mib'],2048)
                self.assertEqual(cfg['models'][0]['max-context'],262144)
                self.assertEqual('draft-log' in cfg['models'][0],row['stats']=='1')

if __name__=='__main__':
    unittest.main()
