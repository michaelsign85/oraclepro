"""After the older BTC study ends, maintain the same read-only dashboard quote."""
from pathlib import Path
import json
import sys
import time

sys.path.insert(0,'/opt/oracle-quantlab-panel')
from panel_feed import DEST, quote, publish

if __name__=='__main__':
    pulse=json.loads((DEST/'pulse.json').read_bytes())
    if pulse['phase']=='done':
        report=json.loads((DEST/'comparison529.json').read_bytes())
        if not report['done'] and time.time()<report['until']:
            tick=quote()
            if tick:
                publish('tick529',tick)
