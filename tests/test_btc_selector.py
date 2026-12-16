import json
import pytest
from shadow import btc_selector as s
from test_btc_shadow import T, b, signal, snapshot
from shadow.panel_feed import project


def study(n, side=-1, er=-.4, nets=None):
    arms = {arm:dict(trades=[]) for arm in s.ARMS}
    rows = []
    for i in range(n):
        at = T+i*3600
        row = dict(at_s=at, seen=at+70, er=er, side=side, reason='test', bid=100, ask=101,
                   model_spread=1, decision={arm:'entrada virtual' for arm in s.ARMS})
        rows.append(row)
        for arm in arms:
            if side==1 and arm=='SELL':
                row['decision'][arm]='somente vendas'
                continue
            t = dict(at=at, side=side, risk=10, qty=.2, entry=100, net=0)
            if i<n-1:
                t.update(close_at=at, net=nets[i] if nets else 2, spread=.3,
                         slippage=.1, commission=0, swap=-.1)
            arms[arm]['trades'].append(t)
    return dict(start=T, until=T+720*3600, stamp=at, arms=arms, history=rows)


def run(d, prev=None):
    return s.evaluate(d, prev or dict(start=T, version=1, stamp=T, first=T, log=[]), d['stamp']+100)


def test_new_install_skips_prior_and_late_votes():
    d=study(6)
    out=s.evaluate(d,None,d['stamp']+540)
    assert not out['log'] and out['first']==T+6*3600
    out=run(study(8),out)
    assert len(out['log'])==2 and out['log'][0]['weight']==0
    assert out['log'][1]['weight']==50
    assert s.evaluate(d,None,d['stamp']+300)['log'][0]['weight']==50


def test_only_closed_outcomes_at_signal_and_one_position():
    first=run(study(1))
    assert first['log'][0]['arm']=='SELL'
    assert first['log'][0]['weight']==25
    d=study(2)
    d['arms']['SELL']['trades'][0].pop('close_at')
    d['arms']['SELL']['trades'][0]['net']=900
    second=run(d,first)
    assert second['log'][0]==first['log'][0]
    assert second['log'][1]['arm'] is None and second['floating']==225
    assert second['net']==0 and not second['closed']
    d=study(3)
    d['arms']['SELL']['trades'][0]['close_at']=T+3600
    third=run(d,second)
    assert third['log'][1]['arm'] is None
    assert third['closed']==1 and third['net']==.5 and third['cost']==.125
    assert third['log'][2]['n']==2
    assert run(d,third)==third
    d['arms']['SELL']['trades'][0]['net']=42
    with pytest.raises(ValueError):
        run(d,third)


def test_regime_spread_cooldown_and_promotion():
    assert run(study(1,1))['log'][0]['weight']==0
    assert run(study(6,1,.05))['log'][-1]['weight']==25
    d=study(11,1,.3)
    assert run(d)['log'][-1]['weight']==100
    d['history'][-1]['ask']=103
    assert run(d)['log'][-1]['weight']==50
    d['history'][-1]['ask']=110
    assert run(d)['log'][-1]['weight']==0
    d=study(4,nets=[-1,-1,-1])
    assert 'Pausa' in run(d)['log'][-1]['why']
    seq=[(T+i*3600,('alta',1),-1) for i in range(3)]
    assert s.score(seq,('alta',1),T+14*3600)['weight']==25
    assert run(study(6,nets=[-10,1,-10,1,-10]))['log'][-1]['weight']==0


def test_better_mean_selected_and_unknowns_rejected():
    d=study(6,1,.3)
    d['arms']['E']['trades'][0]['net']=10
    assert run(d)['log'][-1]['arm']=='E'
    d['history'][-1]['er']=None
    assert run(d)['log'][-1]['arm'] is None
    d['history'][-1]['decision']['E']='sem sinal'
    with pytest.raises(ValueError):
        run(d)


def test_actual_projection_and_atomic_publication(monkeypatch,tmp_path):
    monkeypatch.setattr(b,'decide',lambda *args:signal(-1))
    actual=b.advance(None,snapshot(),{},'fixture')
    def publish(state, rev, now):
        monkeypatch.setattr(s.time,'time',lambda:now)
        pulse=dict(phase='ok',revision=rev,collector=now,published=now)
        (tmp_path/'pulse.json').write_text(json.dumps(pulse))
        (tmp_path/'study.json').write_text(json.dumps(dict(revision=rev,study=project(json.loads(b.encode(state))))))
        s.publish(tmp_path,tmp_path/'selection.json')
        return json.loads((tmp_path/'selection.json').read_bytes())
    first=publish(actual,'a',T+100)
    assert first['active'] and first['log'][0]['arm']=='SELL'
    assert publish(actual,'a',T+200)==first
    snap=snapshot(T+900)
    snap['m']['rows'][-2][2]=50000
    later=b.advance(actual,snap,{},'fixture')
    second=publish(later,'b',T+1000)
    assert second['net']<0 and not second['active']
    assert second['log'][0]['recorded']==T+100
