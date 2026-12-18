"""EURUSD 1.7. Local replay using the frozen 1.6 out-of-sample decisions."""
from eur15 import P,CACHE,CUTS,YEARS,Replay,pd,np,stamp,gzip,json,run
from hashlib import sha256
BASE=P.parents[1]/'quantlab-results'
PREV=BASE/'eurusd-16'
OUT=BASE/'eurusd-17'
OUT.mkdir(exist_ok=True)
LABELS={'C50':'C50 original','A':'ADX + volatilidade','B':'ADX + XGBoost',
    'C':'Volatilidade + XGBoost','D':'Retomada M15 + volatilidade','E':'Retomada M15 + ADX',
    'F':'ADX + volatilidade + XGBoost','ADX':'ADX crescente','VOL':'Volatilidade',
    'M15':'Retomada M15','XGB':'XGBoost'}
def frozen(pool):
    d=pd.read_csv(PREV/'sinais.csv',index_col='entrada')
    assert len(d)==403 and d.index.tolist()==[stamp(r[0]) for r in pool]
    adx=d.adx3>0
    vol=d.vol_rel.between(.75,1.25)
    ret=d.retomada==1
    xgb=d.prob>=.50
    assert (adx==d.passa_A2).all() and (vol==d.passa_E).all()
    assert (ret==d.passa_D).all() and (xgb==d.passa_F).all()
    train=pd.read_csv(PREV/'treinos.csv')
    assert len(train)==20 and (train.rotulo_final<train.teste).all()
    assert [stamp(t) for t in CUTS[:-1]]==train.teste.tolist()
    mask=pd.DataFrame(dict(C50=True,A=adx&vol,B=adx&xgb,C=vol&xgb,D=ret&vol,
        E=ret&adx,F=adx&vol&xgb,ADX=adx,VOL=vol,M15=ret,XGB=xgb),index=d.index)
    audit=d[['adx','adx3','retomada','vol_rel','prob']].join(mask.add_prefix('passa_'))
    audit.to_csv(OUT/'sinais.csv')
    for name in ('fontes','treinos','previsoes'):
        (OUT/(name+'.csv')).write_bytes((PREV/(name+'.csv')).read_bytes())
    (OUT/'origens.txt').write_text(''.join(sha256((PREV/n).read_bytes()).hexdigest()+'  eurusd-16/'+n+'\n'
        for n in ['sinais.csv','treinos.csv','previsoes.csv','operacoes.csv']))
    print('Candidatos',mask.sum().to_dict(),flush=True)
    return mask

def main():
    m,rows,_,_=pd.read_pickle(CACHE/'data.pkl')
    assert m.index.is_unique and m.index.is_monotonic_increasing and m.index[-1]==CUTS[-1]-60
    spec=json.load(gzip.open(P.parent/'forex-20261215'/'deriv.json.gz'))['markets']['EURUSD']['specs']
    assert spec['swap_short']==-2.64 and spec['trade_tick_value']==1
    pool=[row for row in rows if row[0]>=CUTS[0]]
    mask=frozen(pool)
    ledger,annual,quarters=[],[],[]
    for scenario in ('base','alto'):
        market=Replay(m,scenario=='alto',spec)
        for key,label in LABELS.items():
            accepted=[row for row,ok in zip(pool,mask[key]) if ok]
            for year in YEARS:
                tr,an,qt=[],[],[]
                run(market,scenario,'C50',year,accepted,tr,an,qt)
                for item in tr+an+qt:item['modelo']=key
                an[0]['regra']=label
                ledger.extend(tr)
                annual.extend(an)
                quarters.extend(qt)
        print(scenario,len(ledger),flush=True)
        del market
    for name,items in [('anual',annual),('trimestral',quarters),('operacoes',ledger)]:
        pd.DataFrame(items).to_csv(OUT/(name+'.csv'),index=False,float_format='%.12f')
    (OUT/'replay.ok').write_text(str(len(ledger)))
    for cost in ['base','alto']:
        print(cost,pd.DataFrame(annual).query('cenario==@cost').pivot(index='modelo',columns='ano',values='liquido').round(2))
if __name__=='__main__':main()
