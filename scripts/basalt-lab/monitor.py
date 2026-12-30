"""One-second device and memory telemetry, scoped to a lab container."""
from pathlib import Path
import subprocess
import sys
import time

folder = Path(sys.argv[1])
cid = (folder/'cid').read_text().strip()
cg = Path('/sys/fs/cgroup/system.slice') / ('docker-'+cid+'.scope')
fail = 0
with (folder/'samples.csv').open('x') as out:
    print('ts,gpu_used,gpu_free,gpu_pct,power_w,anon_mib,host_available_mib,host_swap_used_mib',file=out)
    while cg.exists():
        try:
            values = subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,memory.free,utilization.gpu,power.draw',
                                              '--format=csv,noheader,nounits'],text=True,timeout=5).strip().replace(' ','')
            mem = {l.split(':')[0]:int(l.split()[1])//1024 for l in Path('/proc/meminfo').read_text().splitlines()}
            anon = int(dict(l.split() for l in (cg/'memory.stat').read_text().splitlines())['anon'])//1048576
            print(time.time(),values,anon,mem['MemAvailable'],mem['SwapTotal']-mem['SwapFree'],sep=',',file=out,flush=True)
            fail = fail+1 if mem['MemAvailable'] < 1200 or int(values.split(',')[1]) < 700 else 0
            if fail >= 5:
                (folder/'pressure').touch()
                subprocess.run(['docker','stop','-t','15',cid],check=True)
                break
        except FileNotFoundError:
            break
        time.sleep(1)
