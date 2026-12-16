import json
import sys

import numpy as np
import pytest

from shadow import market_models as m
from shadow import market_worker as worker


def results(n=550):
    return {name:dict(cases=n,changed=10,control=dict(n=17,net=-1,dd=5),
        candidate=dict(n=14,net=1,dd=4)) for name in ('base','stress')}


def test_review_requires_both_costs_and_full_window():
    assert m.check(results(),False,'direction')=='collecting'
    assert m.check(results(),True,'direction')=='review'
    assert m.check(results(499),True,'direction')=='insufficient'
    assert m.check(results(19),True,'exit')=='insufficient'
    assert m.check(results(20),True,'entry')=='review'
    assert m.check({'base':results()['base']},True,'direction')=='insufficient'
    r=results()
    r['base']['candidate']['net']=float('nan')
    assert m.check(r,True,'entry')=='insufficient'
    r=results()
    r['stress']['candidate']['dd']=6
    assert m.check(r,True,'direction')=='rejected'
    r=results()
    r['base']['candidate']['net']=0
    assert m.check(r,True,'exit')=='rejected'


def test_each_head_separate_and_feature_dimension():
    rng=np.random.default_rng(42)
    data=[[t,x.tolist(),.5,1 if x[1]>0 else -1,.05,.08] for t,x in enumerate(rng.normal(size=(2500,32)))]
    fitted=m.fit_head(data)
    assert len(fitted)==33
    assert m.forex_eval(data,fitted)['base']['candidate']['net']>0
    assert m.fit_head([[t,x,p,-y,b,s] for t,x,p,y,b,s in data])!=fitted
    with pytest.raises(ValueError):
        m.fit_head(data[:300])


def test_no_cost_twice_or_data_before_activation():
    result=m.forex_eval([[1,[0],.6,1,.2,.3],[2,[0],.4,-1,.2,.3]],[0.,0.])
    assert result['base']['control']['net']==1.6
    assert result['stress']['control']['net']==1.4
    assert result['base']['candidate']['n']==0
    d=dict(symbol='USDJPY',state=dict(symbol='EURUSD',rows=[]),now=5)
    with pytest.raises(ValueError,match='Wrong symbol'):
        m.run(d)


def test_maturity_is_independent_and_tampering_detected(monkeypatch):
    monkeypatch.setattr(m,'forex_rows',lambda sym,p,old: old)
    rows=[[i,[1],.8,1,.2,.3] for i in (10,20,30,40)]
    item=dict(first=30,created=23,symbol='EURUSD',weights={'direction':[0.,0.]})
    item['id']=m.signature(item)
    data=dict(symbol='EURUSD',state=dict(symbol='EURUSD',models=[item],rows=rows,at=500000),
              now=45,pack=dict(rows=[[1]]))
    out=m.run(data)['models'][0]['results']['direction']
    assert out['status']=='collecting' and out['metrics']['base']['cases']==2
    item['weights']['direction'][0]=1
    with pytest.raises(ValueError,match='mismatch'):
        m.run(data)


def test_cooldown_and_independent_loss_trigger():
    rows=[[300000+i,[0],.6,-1,.2,.3] for i in range(3)]
    assert m.cause(rows,'direction',0,3*m.DAY-1) is None
    assert m.cause(rows,'direction',0,4*m.DAY)=='losses'
    assert m.cause([],'entry',0,8*m.DAY) is None
    assert m.cause([rows[0]],'direction',0,8*m.DAY)=='weekly'


def test_gap_blocks_even_a_profitable_candidate(monkeypatch):
    monkeypatch.setattr(m,'forex_rows',lambda sym,p,old:old)
    monkeypatch.setattr(m,'basic',lambda *args:results())
    item=dict(first=300,created=240,symbol='EURUSD',weights={'direction':[0.,0.]})
    item['id']=m.signature(item)
    data=dict(symbol='EURUSD',state=dict(symbol='EURUSD',models=[item],rows=[],at=300),
              now=16*m.DAY,pack=dict(rows=[[m.DAY]]))
    out=m.run(data)['models'][0]
    assert out['done'] and out['results']['direction']['status']=='gap'


def test_retraining_keeps_original_forward_window(tmp_path,monkeypatch):
    monkeypatch.setattr(worker,'ROOT',tmp_path)
    for name in ('private','feed'):
        (tmp_path/name).mkdir()
    # With no directional reference votes the only trigger is weekly.
    rows=[[i*300,[i%2],.5,1 if i%2 else -1,.05,.08] for i in range(5000)]
    monkeypatch.setattr(m,'forex_rows',lambda sym,p,old:rows.copy())
    start=rows[-1][0]+300
    state=dict(symbol='GBPUSD',models=[],rows=[])
    def cycle(now):
        return m.run(dict(now=now,state=state,symbol='GBPUSD',pack=dict(rows=[[now-900000]])))
    worker.publish('GBPUSD',cycle(start),start+1)
    first=state['models'][0]
    original_id=first['id']
    assert first['first']==start+300
    rows.extend([[start+i*300,[i%2],.5,-1,.05,.08] for i in range(100)])
    worker.publish('GBPUSD',cycle(start+7*m.DAY),start+7*m.DAY+1)
    assert len(state['models'])==2
    second=state['models'][1]
    assert second['reason']=='weekly' and second['id']!=original_id
    assert first['id']==m.signature(first)==original_id
    assert first['results']['direction']['metrics']['base']['cases']==99
    assert 'results' not in second
    cycle(start+14*m.DAY+4000)
    assert first['results']['direction']['status']=='insufficient'
    assert second['results']['direction']['status']=='collecting'
    assert second['results']['direction']['metrics']['base']['cases']==0


def test_public_data_cannot_contain_models_or_examples(tmp_path,monkeypatch):
    monkeypatch.setattr(worker,'ROOT',tmp_path)
    for name in ('private','feed'):
        (tmp_path/name).mkdir()
    state=dict(rows=[[10,'secret']],models=[dict(symbol='EURUSD',created=184,counts={},weights={'direction':[2.]})])
    worker.publish('EURUSD',state,299)
    obj=worker.read(tmp_path/'feed/EURUSD.json')
    assert obj['items'][0]['first']==300
    assert 'weights' not in json.dumps(obj) and 'secret' not in json.dumps(obj)
    assert m.signature(state['models'][0])==obj['items'][0]['id']


def test_gold_reference_censors_ambiguous_and_incomplete():
    from shadow import ai_demo
    sys.modules['ai_demo']=ai_demo
    at=1800000000
    x=[0.]*43
    x[36]=1
    row=dict(bar=at,side='BUY',ask=100.02,bid=100.,volume=.01,sl=99.,tp=102.,features=x,allowed=True)
    bars={'rows':[[at+i*60,100.,100.4,99.8,100.2] for i in range(60)]}
    events=[(at+3,'entry',row)]
    assert not m.live_gold(events,bars,at+300,[])
    both=m.live_gold(events,bars,at+3900,[])
    assert len(both)==2 and both[0][7]>both[1][7]
    bars['rows'][15][2:4]=[103.,98.]
    assert not m.live_gold(events,bars,at+3900,[])
