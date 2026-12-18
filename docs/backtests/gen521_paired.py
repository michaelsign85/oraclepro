"""Additional fixed-entry diagnostics: no extra entries after earlier exits."""
import gen521 as g
from gen521 import ref,gen520,OUT,pd,np


def main():
    tdf=pd.read_csv(OUT/'trades.csv')
    spec,h,events,ctx=ref.inputs()
    base=ref.replace(ref.gen5.Market.make(h,spec,3600,False),risk_rate=.015,exposure_limit=.50)
    data=ref.read_ticks(sorted(ref.WORK.glob('gen519-deriv10s*.txt')))
    params={a:(s,v) for a,s,v in events}
    gap=gen520.widths(h)
    pairs=[]
    for year in [2025,2026]:
        part=data[data[:,0]<ref.TEST] if year==2025 else data[data[:,0]>=ref.TEST]
        t,q=part[:,0],part[:,2:]/1000
        quotes=q.tolist()
        for r in tdf.query("year==@year and filters and scenario=='base' and delay==0 and mode=='Atual'").itertuples():
            at=int(pd.Timestamp(r.at).timestamp())
            s,v=params[at]
            end=ref.TEST if year==2025 else ref.UNTIL
            row=dict(year=year,at=r.at,side=s,qty=r.qty,initial_risk=r.risk)
            for name,mode in [('Atual','new'),('T10',gen520.Policy('10',.1,.75,gap)),
                              ('T35',gen520.Policy('35',.35,.75,gap)),('M15','old')]:
                a=ref.trade(base,ref.NS(**spec),t,q,quotes,at,s,v,r.balance,end,mode,0,r.qty)
                assert a and abs(a['entry']-r.entry)<1e-7 and r.qty==a['qty'],r.at
                if name=='Atual':
                    assert abs(a['net']-r.net)<1e-6
                row[name]=a['net']
                row[name+'_gap']=a['max_gap']
            pairs.append(row)
        del quotes
    p=pd.DataFrame(pairs)
    p.to_csv(OUT/'paired.csv',index=False,float_format='%.6f')
    for y,f in p.groupby('year'):
        for b in [f,f[(f.Atual_gap<=60)&(f.T10_gap<=60)&(f.T35_gap<=60)&(f.M15_gap<=60)]]:
            print(y,len(b),b[['Atual','T10','T35','M15']].sum().round(2).to_dict())
        print('changed',sum(f.T10-f.Atual>.005),sum(f.T10-f.Atual<-.005))
        print('top5 effects',(f.T10-f.Atual).nlargest(5).sum())


if __name__=='__main__':
    main()
