import json
from hashlib import sha256
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deployed/dashboard/backend'))
from shadow import adaptive_manager as manager
from shadow import adaptive_fit as fit
from shadow.panel_feed import project
from test_btc_shadow import T,b,signal,snapshot


def test_alarm_scope_and_cooldown():
    losses=[dict(at=T+3600*i,close_at=T+3600*i,legs=[{}],net=-2,risk=5,side=-1) for i in range(3)]
    state=dict(books=dict(F=losses,E=[]),stamp=T+4*3600)
    assert not manager.triggers(state)
    for loss in losses:
        loss['side']=1
    active=manager.triggers(state)
    assert set(active.values())=={'F'}
    items=[dict(created=T,alerts=[])]
    end=T+30*86400
    assert manager.due(items,active,T+2*86400,end) is None
    assert manager.due(items,active,T+3*86400,end)=='BUY F'
    items[0]['alerts']=list(active)
    assert manager.due(items,active,T+3*86400,end) is None
    assert manager.due(items,active,T+7*86400,end)=='weekly'
    assert manager.due(items,active,end-86400,end) is None
    losses[2]['legs']=[]
    assert not manager.triggers(state)


def trial():
    def summary(net,buy,dd):
        return dict(net=net,buy_net=buy,dd=dd,opened=0,buys=11)
    return dict(complete=True,hours=336,missed=0,results={m:{'F':dict(
        control=summary(30,1,2),candidate=summary(40,2,1.3),changed=4)} for m in ('base','stress')})


def test_gates_are_independent():
    t=trial()
    assert manager.verdict(t,'F')=='review'
    for key,value in [('net',30),('buy_net',1),('dd',2.01)]:
        t=trial()
        t['results']['stress']['F']['candidate'][key]=value
        assert manager.verdict(t,'F')=='rejected'
    for field,value in [('buys',9),('opened',1)]:
        t=trial()
        t['results']['base']['F']['candidate'][field]=value
        assert manager.verdict(t,'F')=='insufficient'
    assert manager.verdict(dict(t,missed=1),'F')=='gaps'
    assert manager.verdict(dict(t,complete=False),'F')=='collecting'


def test_registration_hash_and_first_hour(tmp_path,monkeypatch):
    monkeypatch.setattr(manager,'ROOT',tmp_path)
    (tmp_path/'models').mkdir()
    model=dict(raw='test',params=dict(sha256=sha256(b'test').hexdigest(),cutoff=T))
    reg=dict(items=[])
    manager.register(reg,dict(model=model),'initial',{},T+330)
    item=reg['items'][0]
    assert item['first']==T+3600
    frozen=json.loads(next((tmp_path/'models').iterdir()).read_text())
    assert manager.validate(frozen)==item['id']
    frozen['params']['offset']=1
    assert manager.validate(frozen)!=item['id']
    frozen['raw']='corrupt'
    with pytest.raises(ValueError):
        manager.validate(frozen)


def test_candidate_forward_integrity(monkeypatch):
    monkeypatch.setattr(b,'decide',lambda *a:signal(1))
    snap=snapshot()
    state=json.loads(b.encode(b.advance(None,snap,{},'test')))
    monkeypatch.setattr(b,'Trees',lambda *args:object())
    candidate=dict(params=dict(identity='test',cutoff=T-3600),raw='sample')
    monkeypatch.setattr(b,'decide',lambda *a:dict(side=1,ev=dict(F=1,E=1,new=.2)))
    check=fit.forward(state,snap['h'],{},candidate,T)
    assert check['signals']==1 and not check['complete']
    assert check['results']['base']['F']['control']['opened']==1
    assert check['results']['base']['F']['candidate']['opened']==0
    assert project(state)['arms']['F']['opened']==1
    with pytest.raises(ValueError):
        fit.forward(state,snap['h'],{},candidate,T-3600)
    state['history'][0]['h1_digest']='changed'
    with pytest.raises(ValueError):
        fit.forward(state,snap['h'],{},candidate,T)


def test_closed_labels_and_boundaries(monkeypatch):
    import pandas as pd
    import numpy as np
    cutoff=fit.END
    stamps=pd.date_range('2022-01-01',periods=3,freq='h',tz='UTC')
    def signals(frame):
        return pd.DataFrame({'side':[1,1,1]},index=stamps)
    monkeypatch.setattr(b.gen5,'signals',signals)
    monkeypatch.setattr(b.gen5.Market,'make',lambda *args: type('Tape',(),{'seconds':3600})())
    def labels(buys,tape,lo,hi):
        rows=pd.DataFrame(np.ones((300,len(b.FEATURES))),columns=b.FEATURES)
        rows['at_s']=hi-86400
        rows['weight']=rows['net']=1
        rows['rule']=np.resize(list(b.gen5.FAMILIES),len(rows))
        return rows
    monkeypatch.setattr(fit.gen51,'labeled',labels)
    with pytest.raises(ValueError,match='Invalid dated sample'):
        fit.training_sets(signals(None),{},cutoff)
