"""Reconstruct the first tick of a forming candle, without its later high/low/close."""
import numpy as np
import pandas as pd
from forex_august import fx, ROOT, TEST, configure


def opening_frame(bars):
    frame=bars.copy()
    idx=frame.index[-1]
    for name in ('high','low','close'):
        frame.at[idx,name]=frame.at[idx,'open']
    frame.at[idx,'volume']=0
    frame.at[idx,'tick_volume']=1
    frame.at[idx,'spread']=0
    return frame


def prepare(root=None, window=None):
    if root is None:
        configure()
        root=ROOT
    from tensorflow.keras.models import load_model
    from modules.data_collector import DataPipeline
    cfg,markets=fx.inputs()
    pipe=DataPipeline(cfg)
    network=load_model(fx.ENGINE/'models/lstm_forex.keras',compile=False)
    features=cfg.ai.lstm.features
    length=cfg.ai.lstm.sequence_length
    start,end=map(fx.utc,window or TEST)
    for pair in fx.PAIRS:
        bars=fx.read_bars(markets[pair]['bars']['M5'])
        sequences,rows,times=[],[],[]
        # Reset the EMA for each 500-bar window before taking MinMax limits.
        indices=np.flatnonzero((bars.index>=start)&(bars.index<end))
        for part in np.array_split(indices,60):
            block=bars.iloc[(part[:,None]+np.arange(-499,1)).ravel()].reset_index(drop=True)
            current=block.index[499::500]
            for name in ('high','low','close'):
                block.loc[current,name]=block.loc[current,'open']
            block.loc[current,'volume']=0
            block.loc[current,'tick_volume']=1
            block.loc[current,'spread']=0
            full=pipe.add_indicators(block)
            def ema(values,span):
                a=2/(span+1)
                output=values.copy()
                for j in range(1,500):
                    output[:,j]=a*values[:,j]+(1-a)*output[:,j-1]
                return output
            prices=block.close.to_numpy().reshape(-1,500)
            macd=ema(prices,pipe._safe('macd_fast'))-ema(prices,pipe._safe('macd_slow'))
            signal=ema(macd,pipe._safe('macd_signal'))
            for key,data in [('macd',macd),('macd_signal',signal),('macd_hist',macd-signal)]:
                full[key]=data.ravel()[full.index]
            window=full.loc[(np.arange(len(part))[:,None]*500+np.arange(19,500)).ravel()]
            a=window[features].to_numpy().reshape(len(part),481,-1)
            low=a.min(axis=1,keepdims=True)
            span=a.max(axis=1,keepdims=True)-low
            seq=a[:,-length-1:-1,:]
            sequences.append(np.divide(seq-low,span,out=np.zeros_like(seq),where=span!=0))
            rows.append(full.loc[current])
            times.extend(bars.index[part])
        x=np.concatenate(sequences).astype('float32')
        for j in (0,len(indices)//2,-1):
            i=indices[j]
            frame=pipe.add_indicators(opening_frame(bars.iloc[i-499:i+1]))
            expected=pipe.normalize(frame)[features].to_numpy()[-length-1:-1]
            np.testing.assert_allclose(x[j],expected,rtol=1e-4,atol=1e-4)
        scores=network.predict(x,batch_size=512,verbose=0).ravel()
        result=pd.concat(rows,ignore_index=True)
        result.index=times
        result['prob']=scores
        result.to_csv(root/f'{pair}-opening.csv.gz')
        print(pair,len(scores),flush=True)


if __name__=='__main__':
    prepare()
