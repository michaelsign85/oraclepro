"""Export only pinned public market examples and numeric network weights for offline fitting."""
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

import h5py
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
FX='1150c507256b876475834b0c73a0eea7666996e9f509c11124634be6ce32d88a'


def prepare(dest):
    dest.mkdir(exist_ok=True)
    base=ROOT/'deployed/state/training/candidate-aed484bfa8d8.keras'
    if hashlib.sha256(base.read_bytes()).hexdigest()!=FX:
        raise ValueError('Forex reference changed')
    weights={}
    with zipfile.ZipFile(base) as z, h5py.File(io.BytesIO(z.read('model.weights.h5'))) as h:
        def export(name, item):
            if isinstance(item,h5py.Dataset):
                weights[name]=item[()]
        h['layers'].visititems(export)
    np.savez(dest/'encoder.npz',**weights)
    sys.path.insert(0,str(ROOT/'docs/backtests'))
    from gold_shadow_models import dataset
    result=[]
    for m in ['aug','sep','oct','nov','dec']:
        for scenario in ('stress','base'):
            rows,samples=dataset(m,'neutral',scenario)
            for task in ['entry','exit']:
                for seq,context,label,i in samples[task]:
                    row=rows[i]
                    risk=abs(row['entry']-row['initial_sl'])*row['volume']*100
                    result.append([row['entry_at'],row['exit_at'],task,scenario,
                        np.r_[seq.ravel(),context].tolist(),float(label),risk,float(row['net'])])
    (dest/'gold.json').write_text(json.dumps(result,allow_nan=False,separators=(',',':')))
    print(len(result),'gold labels',len(weights),'arrays')
    from market_nn import encode
    import tensorflow as tf
    model=tf.keras.models.load_model(base,compile=False)
    x=np.random.default_rng(771).random((11,60,11),dtype=np.float32)
    hidden,pred=encode(x,weights)
    expected=tf.keras.Model(model.inputs,[model.layers[-1].input,model.outputs[0]])(x,training=False)
    np.testing.assert_allclose(hidden,expected[0].numpy(),atol=2e-5,rtol=2e-5)
    np.testing.assert_allclose(pred,expected[1].numpy().ravel(),atol=2e-5,rtol=2e-5)
    print('TF maximum error:',np.max(abs(pred-expected[1].numpy().ravel())))


if __name__=='__main__':
    prepare(ROOT.parent/'quantlab-results/market-seed')
