import json

import pytest
from shadow import strategy_killer as sk
from deployed.dashboard.backend import ai_monitor as api


def deal(i, entry=0, volume=1., magic=sk.MAGIC, profit=0):
    return dict(ticket=i, time=i, entry=entry, position_id=1, symbol='XAUUSD', type=int(entry!=0),
                price=2300, volume=volume, magic=magic, commission=-.1, profit=profit, swap=0, fee=0)


def test_net_after_full_exit_only():
    a,b,c=deal(1),deal(2,1,.6,profit=5),deal(3,3,.4,magic=0,profit=-4)
    c.update(swap=-.5,fee=-.1)
    assert sk.closed([a,b],1,.2) is None
    assert sk.closed([a,b,c],2,.2) is None
    row=sk.closed([b,c,b,a],1,.2)
    assert row['net']==.10 and row['fees']==-.9 and row['extra']==20.9
    assert row['end']==3
    assert sk.closed([dict(a,magic=0),b,c],1,.2) is None
    assert sk.closed([a,b,dict(c,entry=2)],1,.2) is None


def score(xs, since=0, extra=.1, dsr=.97, model='test', pending=0):
    rs=[dict(start=i,net=x,extra=extra,fees=0) for i,x in enumerate(xs)]
    return sk.assess(('X',model),rs,since,dsr,pending)


def test_streak_and_realized_dd():
    row=score([-2,-1,0,-2,8,-1,-2,0,-3,-2])
    assert row['dd']==8 and row['streak']==4 and row['worst']==4
    assert row['recent']==-8 and row['prior']==3
    assert row['net']==-5 and row['wins']==1 and row['losses']==7
    assert row['status']=='watch'


def test_gates_and_coverage():
    assert score([])['status']=='watch'
    assert score([-1]*19)['status']=='watch'
    assert score([-1]*20)['status']=='fail'
    assert score([-1]*20,model='')['status']=='watch'
    assert score([-1]*20,pending=1)['status']=='watch'
    assert score([20]+[-1]*19)['status']=='fail'
    assert score([1]*20,extra=1)['status']=='fail'
    assert score([1]*20,extra=None)['status']=='watch'
    assert score([1]*20,dsr=None)['status']=='watch'
    assert score([1]*20,since=11)['status']=='watch'
    assert score([5]*10+[-1]*10,since=10)['status']=='fail'
    assert score([5]*15+[-1]*5)['status']=='watch'
    assert score([1]*20)['status']=='pass'


def test_dsr_guard():
    assert not sk.deflated({'one':[1,2]*8})
    assert not sk.deflated({'one':[1,2]*8,'two':[1]*20})
    d=sk.deflated({'one':[1,2]*8,'two':[-2,1]*8})
    assert 0<=d['two']<d['one']<=1


def test_window_by_close_time_and_version():
    now=5*sk.DAY
    cache={i:dict(start=e-120,end=e,symbol='X',seq=i,model=m,net=i,extra=None,fees=0)
           for i,(e,m) in enumerate([(now,'v2'),(now-1,'v1'),(now-sk.DAY-1,'v1')])}
    w=sk.window(cache,{'X':'v3'},now,now-60,1,0)
    assert w['total']==1 and w['count']==2 and len(w['rows'])==3
    assert all(not r['new_n'] for r in w['rows'])
    assert sk.window(cache,{},now,now,7,0)['total']==3


def test_read_only_and_account_guard(monkeypatch):
    with pytest.raises(ValueError):
        sk.read('order_send')
    monkeypatch.setattr(sk,'read',lambda *a:dict(login=123,trade_mode=2))
    with pytest.raises(ValueError):
        sk.run({},10)


def test_cache_repeat_and_partials(monkeypatch):
    monkeypatch.setattr(sk,'inventory',lambda cut:({1:1},{1:('XAUUSD','candidate')},{},{}))
    def bridge(method,*args):
        if method=='account_info':
            return dict(login=123,trade_mode=0,server='Deriv-Demo',currency='USD')
        if method=='positions_get':
            return []
        assert method=='history_deals_get'
        return [deal(2,1,profit=20)] if len(args)==2 else [deal(1),deal(2,1,profit=20)]
    monkeypatch.setattr(sk,'read',bridge)
    first=sk.run({},20)
    again=sk.run(json.loads(json.dumps(first)),25)
    assert again['since']==20 and again['pending']==0
    assert again['windows']==first['windows']
    assert again['windows']['1']['total']==19.8
    assert again['windows']['1']['rows'][0]['model']=='candidate'


def test_public_report_stale_cache_hidden(tmp_path,monkeypatch):
    monkeypatch.setattr(api,'FEED',tmp_path)
    assert api.report(1,100)['killer'] is None
    obj=dict(at=5,since=3,pending=0,cache={'sensitive':42},scope='private',
             windows={'1':dict(rows=[dict(status='pass')])})
    (tmp_path/'killer.json').write_text(json.dumps(obj))
    new=api.report(1,6)['killer']
    assert new['rows'][0]['status']=='pass' and 'cache' not in new and 'scope' not in new
    assert api.report(1,730)['killer']['rows'][0]['status']=='stale'
