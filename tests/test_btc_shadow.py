import copy
import json
import pytest
import btc_shadow as b

T = 1800000000
SPEC = dict(trade_contract_size=1,currency_profit='USD',swap_mode=5,trade_tick_size=.001,
            point=.001,volume_min=.01,volume_step=.01,volume_max=5,trade_stops_level=20000,
            trade_freeze_level=0,swap_long=-17.59,swap_short=-17.59,swap_rollover3days=1)


def snapshot(t=T,delay=60):
    def pack(step,n):
        return dict(columns='time open high low close tick_volume spread real_volume'.split(),
                    rows=[[i,45000,45020,44980,45000,123,2000,0]
                          for i in range(t//step*step-(n-1)*step,t+1,step)])
    return dict(now=t+delay,spec=SPEC,h=pack(3600,800),m=pack(900,160),
                tick=dict(time=t+delay-5,bid=45000,ask=45002))


def signal(side=1,ev=1.,scale=.7):
    return dict(at_s=T,side=side,ev={'E':ev,'F':ev},scale=scale,er=-.4,atr=200.,reason='test')


def test_immediate_mark_then_stop(monkeypatch):
    monkeypatch.setattr(b,'decide',lambda *args:signal())
    snap = snapshot()
    snap['m']['rows'][-1][3]=40000
    state=b.advance(None,snap,{},'test')
    assert state['summaries']['SELL']['entries']==0
    from shadow.panel_feed import project
    state=json.loads(b.encode(state))
    assert project(state)['arms']['F']['trades'][0]['carry']==0
    assert project(state)['history'][0]['ev']=={'F':1.,'E':1.}
    for key in ('F','E'):
        assert state['summaries'][key]['opened']==1 and not state['books'][key][0]['legs']
        assert state['summaries'][key]['realized']==0 and state['summaries'][key]['floating']<0
    state=json.loads(b.encode(state))
    snap=snapshot(T+900)
    snap['m']['rows'][-2][3]=40000
    state=b.advance(state,snap,{},'test')
    assert state['books']['E'][0]['legs'][0]['reason']=='SL'
    assert project(json.loads(b.encode(state)))['arms']['E']['trades'][0]['reason']=='SL'
    assert state['summaries']['F']['realized']<0
    assert b.advance(state,snap,{},'test')==state
    assert b.advance(json.loads(b.encode(state)),snapshot(T+1800),{},'test')['books']==state['books']


@pytest.mark.parametrize('proposal,counts',[(signal(scale=1.),[0,0,1]),
    (signal(ev=.74),[0,0,0]), (signal(-1),[1,1,1]), (signal(ev=.75),[1,0,1])])
def test_arms(monkeypatch,proposal,counts):
    monkeypatch.setattr(b,'decide',lambda *args:copy.deepcopy(proposal))
    s=b.advance(None,snapshot(),{},'p')
    assert [len(s['books'][k]) for k in b.ARMS]==counts


def test_catch_up_without_late_entries():
    first=b.advance(None,snapshot(T,400),{},'p')
    assert first['start']==T+3600 and not first['history']
    next_state=b.advance(first,snapshot(T+7200,370),{},'p')
    assert next_state['missed']==2
    assert all(v['entries']==0 for v in next_state['summaries'].values())


def test_fail_closed():
    s=b.advance(None,snapshot(),{},'p')
    for fault in ('identity','stale','gap','revise','clock'):
        data=snapshot(T+1800)
        if fault=='gap': del data['m']['rows'][-2]
        if fault=='clock': data=snapshot(T-900)
        if fault=='revise': data['m']['rows'][-3][1]+=1
        if fault=='stale': data['tick']['time']-=400
        with pytest.raises(ValueError):
            b.advance(copy.deepcopy(s),data,{},'x' if fault=='identity' else 'p')


def test_no_current_h1_leak():
    h=snapshot()['h']
    before=b.decide(h,{},T)
    h['rows'][-1][2]=50000
    h['rows'][-1][4]=49000
    assert b.decide(h,{},T)==before


def test_last_signal_exclusive():
    s=b.advance(None,snapshot(),{},'p')
    s['until']=T+3600
    final=b.advance(s,snapshot(T+3600),{},'p')
    assert final['done'] and len(final['history'])==1


def test_buy_mark_can_be_serialized_after_three_bars(monkeypatch):
    monkeypatch.setattr(b,'decide',lambda *args:signal())
    state=b.advance(None,snapshot(),{},'p')
    snap=snapshot(T+2700)
    for i,px in enumerate([44900,44850,44750]):
        snap['m']['rows'][i-4][3:5]=[px-1,px]
    new=json.loads(b.encode(b.advance(state,snap,{},'p')))
    assert new['books']['F'][0]['pending'] and new['summaries']['F']['closed']==0
    monkeypatch.setattr(b,'decide',lambda *args:dict(signal(),side=0,at_s=T+3600))
    result=b.advance(new,snapshot(T+3600),{},'p')
    assert result['books']['F'][0]['legs'][0]['reason']=='EARLY'


def test_report_waiting_and_active():
    from shadow.report import render
    assert 'Nenhuma ordem' in render(None,dict(now=T,phase='waiting',tick=T-610))
    s=b.advance(None,snapshot(),{},'p')
    page=render(s)
    assert '1 de 720' in page and 'sem sinal' in page and 'sem envio de ordens' in page
