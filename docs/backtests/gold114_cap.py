"""Check the shortlisted rules at the lower demo sizing cap."""
import gold112 as sim
import inspect
from gold114 import OUT,SOURCES,MODELS,CENTER,prepare,keep,pd
def run():
    original=sim.treatment
    def capped(rule,r):
        reason,risk=original(rule,r)
        return reason,min(.50,risk)
    namespace=dict(vars(sim),treatment=capped)
    # Keep all invariants of the archived simulator, including its sizing check.
    source=inspect.getsource(sim.replay).replace("'risk_pct']==.75", "'risk_pct']==.50")
    exec(source,namespace)
    rows=[]
    try:
        for source,periods in SOURCES.items():
            for sc,pool in prepare(source).items():
                for period in periods:
                    for model in MODELS:
                        for code in ['A','D2','M20_75','M30_75']:
                            a,d,_,_=namespace['replay']([r for r in pool if keep(code,r)],model,period,CENTER,sc)
                            assert (d.risk_pct==.50).all()
                            a.update(rule=code,risk=.5)
                            rows.append(a)
    finally:
        sim.treatment=original
    df=pd.DataFrame(rows)
    assert len(df)==168
    df.to_csv(OUT/'risco_demo.csv',index=False,float_format='%.8f')
    print(df.query("period=='2025-2026'")[['model','scenario','rule','net','cost','dd_pct']].round(2).to_string(index=False))
if __name__=='__main__':run()
