import json
import sys
import time
import urllib.request
from urllib.error import URLError

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
port = int(sys.argv[1])
start = time.monotonic()
while time.monotonic()-start < 200:
    try:
        with opener.open(f'http://127.0.0.1:{port}/health',timeout=3) as res:
            data = json.load(res)
        if data.get('loaded'):
            if not data['api_key'] or data['max_context'] != 262144:
                raise RuntimeError('Unexpected server settings')
            print('Ready', port, round(time.monotonic()-start,1), flush=True)
            break
    except (URLError,TimeoutError,ConnectionError):
        pass
    time.sleep(1)
else:
    raise TimeoutError('No model loaded')
