from hashlib import sha256
import json

import pytest

from shadow import alpha_hunter as h
from deployed.dashboard.backend import ai_monitor as api


def bars(n,start=0):
    return [[start+300*i,100,101,99,100,10] for i in range(n)]


def test_grid():
    assert len(set(map(h.tag,h.GRID)))==72
    assert all(sum(c[0]==tf for c in h.GRID)==24 for tf in h.FRAMES)


@pytest.mark.parametrize('tf,width',[('M5',1),('M15',3),('H1',12)])
def test_closed_slots_and_next_open(tf,width):
    xs=bars(width+1)
    assert not list(h.aggregate(xs[:-1],tf))
    xs[width][1:5]=[200,400,1,250]
    assert list(h.aggregate(xs,tf))==[(width,300*width,100,101,99,100)]
    if width>1:
        del xs[1]
        assert not list(h.aggregate(xs,tf))


@pytest.mark.parametrize('side',[1,-1])
def test_three_patterns_both_sides(side):
    seq=[(i,300*i,100,101,99,100) for i in range(33)]
    tr=[2.0]*33
    seq[-1]=(32,0,100,101,97,100) if side==1 else (32,0,100,103,99,100)
    assert ('Liquidez',side) in h.detect(seq,tr,32,8)
    seq[-1]=(32,0,100,105,95,100)
    assert not list(h.detect(seq,tr,32,8))
    seq[-1]=(32,0,100,104,99,104) if side==1 else (32,0,100,101,96,96)
    tr[-1]=5
    assert ('Volatilidade',side) not in h.detect(seq,tr,32,8)
    tr[-5:-1]=[.5]*4
    assert ('Volatilidade',side) in h.detect(seq,tr,32,8)
    for i in range(16,24):
        seq[i]=(i,0,100,102,98,100-2*side)
    assert ('Tendência',side) in h.detect(seq,tr,32,8)


def test_later_prices_cannot_create_signal():
    xs=bars(80)
    xs[48][3]=96
    pool=h.signals(xs,'M5',0)
    assert pool['Liquidez',1,8][0][0]==49
    xs[49][1:5]=[2,1000,1,995]
    assert h.signals(xs,'M5',0)['Liquidez',1,8][0]==pool['Liquidez',1,8][0]
    assert not h.signals(xs,'M5',xs[50][0])['Liquidez',1,8]


def test_holdout_never_used_by_selector(monkeypatch):
    xs=bars(h.lab.SIZE)
    observed=[]
    def select(s,train):
        observed.append(sha256(h.lab.encode(train)).hexdigest())
        return [],[]
    monkeypatch.setattr(h,'select',select)
    h.bootstrap('EURUSD',xs,1,1,'a')
    xs[h.lab.SPLIT][2]=500
    h.bootstrap('EURUSD',xs,1,1,'b')
    assert len(observed)==2 and observed[0]==observed[1]


def test_source_integrity(tmp_path,monkeypatch):
    monkeypatch.setattr(h,'SOURCE',tmp_path)
    (tmp_path/'EURUSD').mkdir()
    (tmp_path/'EURUSD'/'100.json').write_text('{"source":"different"}')
    (tmp_path/'EURUSD.bars').write_text('[]')
    with pytest.raises(ValueError,match='source mismatch'):
        h.read_snapshot('EURUSD',100)


def test_selection_lock_day_repeat_and_forward(tmp_path,monkeypatch):
    monkeypatch.setattr(h,'STATE',tmp_path)
    day=100*h.lab.DAY
    def source(s,cut):
        return bars(h.lab.SIZE,cut-300*h.lab.SIZE),str(cut)
    monkeypatch.setattr(h,'read_snapshot',source)
    first=h.research('BTCUSD',day,day+1200)
    assert first==h.research('BTCUSD',day,day+1300)
    def fail(*a):
        raise AssertionError('unexpected selection')
    monkeypatch.setattr(h,'select',fail)
    nxt=h.research('BTCUSD',day+h.lab.DAY,day+h.lab.DAY+1200)
    assert nxt['since']==day+1200 and nxt['split']==first['split']
    assert len(nxt['trials'])==72


def test_feed_failure_and_stale(tmp_path,monkeypatch):
    monkeypatch.setattr(h,'FEED',tmp_path/'alpha.json')
    monkeypatch.setattr(api,'FEED',tmp_path)
    def research(symbol,*args):
        if symbol=='USDJPY':
            raise ValueError('missing')
        return dict(symbol=symbol,rows=[dict(status='pass')],trials=[])
    monkeypatch.setattr(h,'research',research)
    with pytest.raises(SystemExit):
        h.run(10)
    data=json.loads(h.FEED.read_bytes())
    assert data['errors']==['USDJPY'] and len(data['assets'])==4
    assert api.report(1,data['at'])['alpha']['assets'][0]['rows'][0]['status']=='pass'
    assert api.report(1,data['at']+27*3600)['alpha']['assets'][0]['rows'][0]['status']=='stale'
