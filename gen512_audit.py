"""Cross-check fills, H1 direction, sizing and the volatility reference offline."""
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
import gen5
from gen55 import load


def verify(root, archive):
    if not __debug__:
        raise RuntimeError('Requires assertions')
    data=json.loads((root/'report.json').read_bytes())
    assert sha256(archive.read_bytes()).hexdigest()==data['inputs'][archive.name]
    hourly=gen5.read_frame(load(archive)['H1'],3600)
    ts=hourly.index.as_unit('s').asi8
    prices=hourly.close.to_numpy()
    vols=np.std(sliding_window_view(np.diff(np.log(prices)),24),axis=1,ddof=1)
    total=0
    for y in ['2025','2026']:
        raw=(root/(y+'-trades.json')).read_bytes()
        assert sha256(raw).hexdigest()==data[y]['ledger_sha']
        for k,book in json.loads(raw).items():
            name=k.split('/')[0]
            row=data[y]['metrics'][k]
            count=0
            assert len(book)==row['n']
            total+=len(book)
            net=cost=0.
            for t in book:
                leg=t['legs'][0]
                net+=t['qty']*t['side']*(leg['price']-t['entry'])+leg['swap']-leg['commission']
                cost+=leg['spread']+leg['slippage']+leg['commission']-leg['swap']
                i=ts.searchsorted(t['at'])
                assert ts[i]==t['at']
                p=prices[i-25:i]
                if t['side']==-1 or name.endswith('_UP'):
                    er=(p[-1]-p[0])/abs(np.diff(p)).sum()
                    assert (abs(er) if t['side']==-1 else er)>=.2-1e-12
                z=i-25
                hist=vols[z-743:z-23]
                assert len(hist)==720
                scale=1.
                if name in ('VOL','VOL_BUY' if t['side']==1 else 'VOL_SELL'):
                    if np.isfinite(hist).sum()>=648 and vols[z]>0:
                        scale=min(1.,np.nanmedian(hist)/vols[z])
                count+=scale<1.
                assert min(abs(t['risk_cap']-r*scale) for r in (.01,.02))<1e-9
                assert abs(t['risk_cap']*25-t['exposure_cap'])<1e-9
            assert count==row['scaled']
            assert abs(net-row['net'])<.00501 and abs(cost-row['cost'])<.00501
            assert row['curve'][-1]==row['net']
    print(total,'positions checked')


if __name__=='__main__':
    verify(*(Path(p) for p in sys.argv[1:]))
