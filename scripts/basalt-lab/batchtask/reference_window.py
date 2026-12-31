"""One explicitly authorised Batchtask window. Run as a transient user unit with ExecStopPost."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import signal
import statistics
import subprocess as sp
import sys
import time

from freeze import verify_lock
from infrastructure import require, expected, State
from observations import normalize, lease
from telemetry import verify

HOME = Path.home()
BASE = HOME/'strata-poc/basalt'
CFG = BASE/'data-prod/basalt_config.json'
MODELS = HOME/'strata-poc/models/basalt-mistral5'
RUNS = HOME/'basalt-batchtask-runs'
NAME = 'basalt-batchtask-lab'
TAG = 'basalt:0.12.0'
LABEL = 'batchtask.window'
UNIT = 'mistral.service'
LAUNCH = Path(__file__).with_name('launch.py')


def cmd(*args, timeout=10):
    result = sp.run(args, stdout=sp.PIPE, stderr=sp.DEVNULL, timeout=timeout)
    require(result.returncode == 0, 'command '+str(args[0]))
    return result.stdout.decode().strip()


def inspect(name):
    return json.loads(cmd('docker','inspect','--type=container',name))[0]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def vacant():
    return (not cmd('ss','-Hltn','sport = :18080') and
            not cmd('docker','ps','-aq','--filter','name=^/'+NAME+'$'))


def production():
    raw = inspect('mistral')
    image = cmd('docker','image','inspect','-f','{{.Id}}',TAG)
    spec = expected(image,sha(CFG))
    require(raw['Image'] == image and raw['Config']['Image'] == TAG, 'image')
    require(cmd('systemctl','is-active',UNIT) == 'active' and
            cmd('systemctl','is-enabled',UNIT) == 'enabled','service')
    require(set(x.split()[3] for x in cmd('ss','-Hltn','sport = :8080').splitlines()) ==
            {'127.0.0.1:8080','172.17.0.1:8080'}, 'listeners')
    require(cmd('docker','ps','--no-trunc','-q','--filter','publish=8080') == raw['Id'],'publisher')
    bindings = {(ip,'8080'):[raw['Id']] for ip in ('127.0.0.1','172.17.0.1')}
    state = normalize(raw, CFG.read_bytes(),sha(CFG),HOME,enabled=True,healthy=True,listeners=bindings)
    require(state == State(raw['Id'],spec,True,True), 'production settings')
    require((MODELS/Path(spec.model).name).is_file() and MODELS.resolve() == MODELS, 'model')
    return dict(cid=raw['Id'],image=image,config=sha(CFG))


def api(answer=False):
    key = (BASE/'secrets/api_key').read_text().strip()
    def request(path, auth=True, body=None):
        headers = {'Content-Type':'application/json'}
        if auth:
            headers['Authorization'] = 'Bearer '+key
        c = http.client.HTTPConnection('127.0.0.1',8080,timeout=20 if body else 3)
        try:
            c.request('POST' if body else 'GET',path,json.dumps(body) if body else None,headers)
            res = c.getresponse()
            require(res.status == (200 if auth else 401),'status')
            return json.loads(res.read(65536)) if auth else None
        finally:
            c.close()
    h = request('/health')
    require(h['service']=='basalt' and h['model']=='mistral5-nano' and h['loaded'] is True
            and h['api_key'] is True and h['max_context']==262144,'health')
    request('/v1/models',False)
    model, = request('/v1/models')['data']
    require(model['id']=='mistral5-nano' and model['status']['value']=='loaded','model')
    if answer:
        resp = request('/v1/chat/completions',body=dict(model='mistral5-nano',max_tokens=300,
                       messages=[dict(role='user',content='What is 17*23? Answer with the number only.')]))
        require(resp['choices'][0]['message']['content'].strip()=='391','answer')


def preflight():
    verify_lock()
    cmd('sudo','-n','true')
    before = production()
    api()
    require(vacant() and not cmd('ss','-Htn','state','established',
                                '( sport = :8080 or dport = :8080 )'),'busy')
    return before


def save(path,data):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data))
    temp.replace(path)


def own(root):
    cid = cmd('docker','ps','-aq','--no-trunc','--filter','label='+LABEL+'='+root.name)
    if cid:
        require(re.fullmatch('[a-f0-9]{64}',cid) and inspect(cid)['Name']=='/'+NAME,'owner')
    return cid


def recover(root):
    if not (root/'armed.json').exists() or (root/'restored.json').exists():
        return
    before = json.loads((root/'armed.json').read_text())
    print('restoring',flush=True)
    try:
        cid = own(root)
        if cid:
            cmd('docker','rm','-f',cid,timeout=40)
    finally:
        try:
            (root/'key').unlink(missing_ok=True)
        finally:
            cmd('sudo','-n','systemctl','start',UNIT,timeout=150)
    end = time.monotonic()+150
    while True:
        try:
            require(production() == before['identity'] and vacant(),'restore')
            api(True)
            break
        except Exception:
            if time.monotonic() >= end:
                raise
            time.sleep(3)
    save(root/'restored.json',dict(verified=True,downtime_s=round(time.time()-before['start'],2)))
    print('verified restoration',flush=True)


def aggregate(log):
    pattern = r'\bdone\s+pp=(\d+)/(\d+)c\s+([\d.]+)s.*?\btg=(\d+)\s+([\d.]+)t/s.*?\bttft=([\d.]+)s'
    rows = [list(map(float,row)) for row in re.findall(pattern,log)]
    if not rows:
        return dict(requests=0)
    tokens = sum(r[3] for r in rows)
    seconds = sum(r[3]/r[4] for r in rows if r[4])
    valid = seconds and all(r[4] or not r[3] for r in rows)
    return dict(requests=len(rows), decode_tokens=int(tokens),decode_s=round(seconds,3),
                decode_tps=round(tokens/seconds,2) if valid else None,
                prefill_s=round(sum(r[2] for r in rows),3),max_prompt=int(max(r[0] for r in rows)),
                ttft_median_s=statistics.median(r[5] for r in rows),ttft_max_s=max(r[5] for r in rows))


def ram():
    return int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines()
                    if l.startswith('MemAvailable:')))//1024


def lab(root, before):
    cfg = root/'data/basalt_config.json'
    require(sha(cfg)==before['config'] and vacant() and ram()>50000 and
            not inspect('mistral')['State']['Running'], 'offline')
    cid = cmd('docker','create','--pull=never','--name',NAME,'--label',LABEL+'='+root.name,
              '--gpus','all','--ulimit','memlock=-1:-1','--ulimit','core=0','--read-only',
              '--tmpfs','/tmp','--cap-drop','ALL','--security-opt','no-new-privileges',
              '--pids-limit','2048','-v',str(root/'data')+':/data','-v',str(MODELS)+':/models:ro',
              '-v',str(root/'key')+':/run/labkey:ro','-p','127.0.0.1:18080:8080',
              before['image'],'--api-key-file','/run/labkey')
    raw = inspect(cid)
    spec = expected(before['image'],before['config'],root.name)
    mounts = {(m['Source'],m['Destination'],not m['RW']) for m in raw['Mounts'] if m['Type']=='bind'}
    require(own(root)==cid and raw['Image']==before['image'] and raw['HostConfig']['ReadonlyRootfs']
            and mounts=={(os.path.expanduser(src),dest,ro) for src,dest,ro in spec.mounts}
            and raw['HostConfig']['PortBindings']=={'8080/tcp':[{'HostIp':'127.0.0.1','HostPort':'18080'}]},
            'lab settings')
    cmd('docker','start',cid,timeout=45)
    return cid


def supervise(root,before,start):
    cid = lab(root,before)
    proc = None
    samples = pressure = peak = 0
    min_ram = min_gpu = 10**9
    stats = dict(closed=False)
    try:
        while True:
            tick = time.monotonic()
            left = int(start+2700-tick)
            require(left>0,'deadline')
            gpu = int(cmd('nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits',timeout=4))
            avail = ram()
            min_gpu, min_ram = min(min_gpu,gpu), min(min_ram,avail)
            samples += 1
            pressure = pressure+1 if gpu<700 or avail<1200 else 0
            peak = max(pressure,peak)
            require(pressure<5, 'pressure')
            require(cmd('docker','inspect','-f','{{.State.Running}} {{.RestartCount}}',cid)=='true 0','engine')
            if proc is None:
                require(tick-start<240,'startup')
                try:
                    verify(18080,(root/'key').read_text().strip())
                except Exception:
                    time.sleep(max(0,1-time.monotonic()+tick))
                    continue
                require(own(root)==cid and inspect(cid)['NetworkSettings']['Ports']==
                        {'8080/tcp':[{'HostIp':'127.0.0.1','HostPort':'18080'}]} and
                        [l.split()[3] for l in cmd('ss','-Hltn','sport = :18080').splitlines()] ==
                        ['127.0.0.1:18080'],'lab listener')
                stats['startup_s'] = round(time.monotonic()-start,2)
                print('lab ready',flush=True)
                proc = sp.Popen([sys.executable,'-B',str(LAUNCH),str(root/'run'),
                                 '--authorised-lab-key',str(root/'key'),'--global-seconds',str(left)],
                                stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
            elif proc.poll() is not None:
                stats.update(closed=proc.returncode==0,rc=proc.returncode)
                break
            if samples%30==0:
                print('sample',samples,'free MiB',gpu,avail,flush=True)
            time.sleep(max(0,1-time.monotonic()+tick))
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=6)
            except sp.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL)
                proc.wait()
        stats.update(samples=samples,min_gpu_mib=min_gpu,min_ram_mib=min_ram,max_pressure_streak=peak,
                     elapsed_s=round(time.monotonic()-start,2))
        save(root/'summary.json',stats)
        logs = sp.run(['docker','logs',cid],stdout=sp.PIPE,stderr=sp.STDOUT,timeout=8,check=True)
        stats.update(aggregate(logs.stdout.decode(errors='replace')))
        save(root/'summary.json',stats)


def main():
    os.umask(0o077)
    if sys.argv[1:] == ['--check']:
        preflight()
        print('preflight ok')
        return
    action,name = sys.argv[1:]
    require(re.fullmatch('[0-9]{8}-[0-9]{6}-[a-f0-9]{8}\\.window',name),'name')
    root = RUNS/name
    if action=='--recover':
        recover(root)
        return
    require(action=='--authorised-window' and os.environ.get('INVOCATION_ID'),'unit')
    RUNS.mkdir(mode=0o700,exist_ok=True)
    require(RUNS.resolve()==RUNS and RUNS.stat().st_uid==os.getuid() and not RUNS.stat().st_mode&0o077,'root')
    with lease(RUNS/'lease'):
        before = preflight()
        root.mkdir(mode=0o700)
        (root/'data').mkdir()
        (root/'data/basalt_config.json').write_bytes(CFG.read_bytes())
        (root/'key').write_text(secrets.token_hex(32))
        def stop(*_):
            raise SystemExit(143)
        signal.signal(signal.SIGTERM,stop)
        signal.signal(signal.SIGINT,stop)
        start = time.monotonic()
        try:
            save(root/'armed.json',dict(identity=before,start=time.time()))
            print('stopping',flush=True)
            cmd('sudo','-n','systemctl','stop',UNIT,timeout=110)
            supervise(root,before,start)
        finally:
            signal.signal(signal.SIGTERM,signal.SIG_IGN)
            signal.signal(signal.SIGINT,signal.SIG_IGN)
            recover(root)


if __name__ == '__main__':
    main()
