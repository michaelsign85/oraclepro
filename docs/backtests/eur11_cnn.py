"""Rebuild a causal EURUSD-only encoder, then refit the Oracle decision head quarterly."""
from eur11_data import *
import sys
sys.path.insert(0,str(ROOT/'oraclepro/deployed/pilot/engine/modules'))
from shadow.market_models import forex_features,fit_head,sigmoid

def main():
    _,f=pd.read_pickle(P/'cache.pkl')
    df,low,span,windows=forex_features(dict(columns='time open high low close tick_volume spread real_volume'.split(),rows=f.reset_index().to_numpy()))
    t=df.index.to_numpy('int64')+300
    ix=np.where((np.arange(len(t))>=480)&(np.r_[np.diff(t),0]==300)&(t%86400!=78900))[0]
    delta=(df.close-df.open).shift(-1).to_numpy()*1000
    def batch(i):
        b=windows[i-59]-low[i,None,:]
        a=span[i,None,:]
        return np.divide(b,a,out=np.zeros_like(b),where=a!=0)
    train=ix[(t[ix]+300<FOLDS[0])&(delta[ix]!=0)][-16000:]
    print('encoder',len(train),fmt(t[train[0]]),fmt(t[train[-1]]),flush=True)
    import tensorflow as tf
    tf.config.threading.set_intra_op_parallelism_threads(4)
    tf.config.threading.set_inter_op_parallelism_threads(1)
    tf.keras.utils.set_random_seed(1101)
    L=tf.keras.layers
    inp=L.Input((60,11))
    x=inp
    for n in [64,128]:
        x=L.BatchNormalization()(L.Conv1D(n,3,activation='relu',padding='same')(x))
    x=L.Dropout(.25)(L.MaxPool1D(2)(x))
    for n in [96,48]:
        x=L.Dropout(.25)(L.BatchNormalization()(L.GRU(n,return_sequences=n==96)(x)))
    h=L.Dropout(.1)(L.Dense(32,activation='relu')(x))
    model=tf.keras.Model(inp,L.Dense(1,activation='sigmoid')(h))
    model.compile(optimizer='adam',loss='binary_crossentropy')
    model.fit(batch(train),(delta[train]>0).astype('float32'),batch_size=256,epochs=4,verbose=2)
    enc=tf.keras.Model(inp,h)
    enc.save_weights(P/'eur.weights.h5')
    ix=ix[max(0,np.searchsorted(t[ix],FOLDS[0])-19000):]
    @tf.function(input_signature=[tf.TensorSpec([None,60,11],tf.float32)])
    def infer(x):return enc(x,training=False)
    vectors=np.concatenate([infer(batch(ix[i:i+512])).numpy() for i in range(0,len(ix),512)])
    assert np.isfinite(vectors).all()
    ts=t[ix]
    out=[]
    audit=[('CNN-GRU',fmt(FOLDS[0]),fmt(t[train[0]]),fmt(t[train[-1]]+300),len(train))]
    for a,b in zip(FOLDS,FOLDS[1:]):
        ii=np.where(ts+300<a)[0][-18000:]
        assert len(ii)==18000 and ts[ii[-1]]+300<a
        beta=fit_head([(ts[j],vectors[j],None,delta[ix[j]]) for j in ii])
        mask=(ts>=a)&(ts<b)
        scores=sigmoid(vectors[mask]@beta[:-1]+beta[-1])
        out.append(pd.Series(scores,index=ts[mask]))
        audit.append(('head',fmt(a),fmt(ts[ii[0]]),fmt(ts[ii[-1]]+300),len(ii)))
        print(fmt(a),np.quantile(scores,[0,.25,.5,.75,1]))
    pd.concat(out).to_pickle(P/'pred.pkl')
    pd.DataFrame(audit,columns=['modelo','teste','inicio','fim_rotulo','n']).to_csv(OUT/'treino_a.csv',index=False)
if __name__=='__main__': main()
