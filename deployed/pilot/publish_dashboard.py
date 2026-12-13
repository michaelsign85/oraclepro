import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

STATE = Path('/state')
BRIDGE = 'http://127.0.0.1:18743/mt5'
FEED = STATE / 'dashboard-feed' / 'status.json'


def read_status():
    request = Request(BRIDGE, b'{"method":"dashboard","args":[]}', {'Content-Type': 'application/json'}, method='POST')
    try:
        with urlopen(request, timeout=8) as response:
            status = json.load(response).get('result')
    except (OSError, ValueError):
        return {'connected': False}
    if not status or status.get('server') != 'Deriv-Demo' or status.get('currency') != 'USD':
        return {'connected': False}
    return status


def main():
    while True:
        status = read_status()
        temporary = FEED.with_suffix('.tmp')
        temporary.write_text(json.dumps({'at': int(time.time()), 'status': status}, allow_nan=False))
        temporary.chmod(0o644)
        temporary.replace(FEED)
        time.sleep(15)


if __name__ == '__main__':
    main()
