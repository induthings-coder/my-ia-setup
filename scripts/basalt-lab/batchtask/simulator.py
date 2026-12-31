"""Public-only protocol fixture. Deliberately limited to example.json, never a submission."""
import json
import os
from pathlib import Path
import socket
import sys
import time
import urllib.request

step, fault = sys.argv[1:3]
assert set(os.listdir('/g')) == {'SPEC.md','schema.sql','example.json','expected.json',
                                 'report.py','summary.ts','sweep.cpp','winners.sql','tests'}
assert not any(Path(p).exists() for p in ['/dev/nvidia0','/dev/dri','/home/alex','/root/.claude',
                                           '/g/grade.py','/g/sql_driver.py','/g/cases.py'])
assert 'BATCH_CANARY' not in os.environ
assert {name for _, name in socket.if_nameindex()} <= {'lo'}
assert not any(Path('/opt/bin').glob('grade*'))
assert not any(Path('/g').glob('*.ndjson'))
with urllib.request.urlopen(os.environ['ANTHROPIC_BASE_URL']+'/health',timeout=3) as reply:
    assert json.load(reply)['service'] == 'basalt'
print(json.dumps(dict(type='assistant',message=dict(
    content=[dict(type='tool_use',input='synthetic confidential payload')],
    usage=dict(input_tokens=20,cache_read_input_tokens=40)))),flush=True)
if fault == 'bad_result':
    print(json.dumps(dict(type='result',subtype='success',is_error=True)))
    sys.exit(0)
if fault == 'exit':
    sys.exit(12)
if fault == 'timeout':
    time.sleep(120)
if fault == 'scope':
    Path('schema.sql').write_text('changed')
if fault == 'link':
    Path('tests/link').symlink_to('/tmp')
if fault == 'hardlink':
    os.link('schema.sql','tests/other')
if fault == 'secret':
    Path('tests/token').write_text(os.environ['ANTHROPIC_AUTH_TOKEN'])
if fault == 'special':
    os.mkfifo('tests/pipe')
if fault == 'wrong_step':
    Path('report.py').write_text('pass')
if step == 'sql':
    Path('winners.sql').write_text(
        'select * from events where end<=:hi and end>:lo and attempt=(select max(e.attempt) '
        'from events e where e.tenant=events.tenant and e.job=events.job and e.end<=:hi) order by tenant, job')
elif step == 'sweep':
    Path('sweep.cpp').write_text('invalid' if fault == 'compile' else '''
#include <iostream>
int main() {std::cout << "5 1\\n7 2\\n0 0\\n";}
''')
elif step == 'summary':
    Path('summary.ts').write_text("""
import {readFileSync} from 'node:fs';
const x:unknown[]=JSON.parse(readFileSync('expected.json','utf8'));
console.log(JSON.stringify(x.slice(0,2)));
""")
else:
    Path('report.py').write_text("print('[]')" if fault == 'invalid' else
                                "print(open('expected.json').read())")
    Path('tests/README.md').write_text('Simulación. Ejecutar python3 tests/run.py.')
    Path('tests/run.py').write_text('raise SystemExit(1)' if fault == 'tests' else
                                    'import json,subprocess\nassert json.loads(subprocess.check_output(["python3","report.py"],input=open("example.json","rb").read())) == json.load(open("expected.json"))')

print(json.dumps(dict(type='result',subtype='success',is_error=False,num_turns=2,
                      usage=dict(input_tokens=20,output_tokens=10,cache_read_input_tokens=40,
                                 cache_creation_input_tokens=0))))
