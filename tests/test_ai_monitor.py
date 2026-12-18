import copy
import json
import sys
from pathlib import Path

import pytest

from shadow import ai_btc, ai_demo
from test_btc_shadow import b, snapshot, signal, T

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deployed/dashboard/backend'))
import ai_monitor as monitor


def study(monkeypatch,scale=.7,ev=.2):
    monkeypatch.setattr(b,'decide',lambda *a:signal(scale=scale,ev=ev))
    return b.advance(None,snapshot(),{},'test')


@pytest.mark.parametrize('won',[True,False])
def test_isolated_veto_and_control(monkeypatch,won):
    s=study(monkeypatch)
    result=ai_btc.replay(s)
    assert result['models']['E']['pending']==1
    assert result['models']['E']['resolved']==0
    snap=snapshot(T+900)
    snap['m']['rows'][-2][2 if won else 3]=46000 if won else 44000
    s=b.advance(s,snap,{},'test')
    original=copy.deepcopy(s)
    data=ai_btc.replay(json.loads(b.encode(s)))
    assert s==original
    for arm in ('E','F'):
        r=data['models'][arm]
        assert r['veto']==r['resolved']==1 and r['net']==0
        assert r['avoided']>=0 and r['missed']>=0
        assert r['effect']==r['delta']==-r['control']
        assert r['effect']<0 if won else r['effect']>0
    assert 'avoided' not in data['models']['SELL']


def test_veto_shared_with_volatility_is_not_savings(monkeypatch):
    s=study(monkeypatch,scale=1.)
    f=ai_btc.replay(s)['models']['F']
    assert f['blocked']==1 and f['pending']==f['resolved']==0
    s['summaries']['E']['realized']=1
    with pytest.raises(ValueError):
        ai_btc.replay(s)


def test_approved_is_not_veto(monkeypatch):
    s=study(monkeypatch,ev=.75)
    f=ai_btc.replay(s)['models']['F']
    assert f['approved']==f['entered']==1 and f['veto']==0


def offer():
    return dict(bar=0,side='BUY',bid=99.9,ask=100,sl=98,tp=105,volume=.1,score=-.2,allowed=False)


def test_static_benchmark_ambiguous_gaps_and_time():
    bars={t:(100,101,99,100.50) for t in range(0,3600,60)}
    assert ai_demo.reference(offer(),bars,3599)['status']=='pending'
    assert ai_demo.reference(offer(),bars,3600)['net']==4.6
    bars[60]=(100,105,97,100)
    assert ai_demo.reference(offer(),bars,3600)['status']=='ambiguous'
    bars[60]=(100,101,97,100)
    assert ai_demo.reference(offer(),bars,3600)['net']==-20.4
    bars.pop(0)
    assert ai_demo.reference(offer(),bars,3600)['status']=='gap'


def test_sells_have_ask_and_entry_minute_is_censored():
    item=dict(offer(),side='SELL',sl=101,tp=95)
    bars={0:(100,100.95,99,100)}
    assert ai_demo.reference(item,bars,60)['status']=='ambiguous'
    bars[60]=bars[0]
    bars[0]=(100,100,99,100)
    assert ai_demo.reference(item,bars,120)['net']==-11.4


def test_decisions_not_execution_failures():
    rows=[(1,3,'x','entry',json.dumps(offer())),(2,4,'x','rejected','{}'),
          (3,300,'x','filtered','{}')]
    bars={0:(100,101,99,100),60:(100,101,97,100)}
    results=ai_demo.audit_gold(rows,bars,120,{})
    assert results['excluded']==dict(rejected=1,filtered=1)
    scored=monitor.score_gold(results['rows'])
    assert scored['veto']==1 and scored['effect']==20.4 and scored['closed']==0
    assert ai_demo.audit_gold(rows,{},180,{1:results['rows'][0]})==results


def test_gold_candidate_simulation_never_counts_as_fill_or_mixed_history():
    entry=dict(offer(),policy='candidate-only-v2',reference_score=.08)
    mixed=dict(offer(),policy='second-opinion-v1',score=.08,allowed=True,reference_used=True)
    rows=[(1,3,'x','entry',json.dumps(mixed)),(2,4,'x','entry',json.dumps(entry))]
    bars={t:(100,101,99,100.50) for t in range(0,3600,60)}
    prior,current=ai_demo.audit_gold(rows,bars,3600,{})['rows']
    assert prior['version']!=current['version'] and prior['source']=='Referência'
    assert current['benchmark']['net']==4.6 and current['trial']==current['benchmark']
    assert current['real'] is None and not current['filled'] and not current['allowed']
    assert ai_demo.audit_gold(rows,{},3700,{2:current})['rows'][1]==current
    entry.update(allowed=True,score=.07,reference_score=-.09)
    rows=[(3,3,'x','entry',json.dumps(entry)),(4,4,'x','fill',json.dumps(dict(bar=0,ticket=20))),
          (5,182,'x','review',json.dumps(dict(ticket=20,score=-.02,reference_score=.05))),
          (6,400,'x','settled',json.dumps(dict(ticket=20,net=-2,closed=395)))]
    actual=ai_demo.audit_gold(rows,bars,3600,{})['rows'][0]
    assert actual['real']==-2 and actual['benchmark']['net']==4.6
    assert actual['review']['reference_score']==.05 and 'trial' not in actual


def test_exit_attribution_separate():
    row=dict(allowed=True,real=-3,filled=True,review={},confirmed=True,hold=dict(status='closed',net=-8))
    result=monitor.score_gold([row])
    assert result['exit_effect']==5 and result['realized']==-3 and result['resolved']==0
    vetoes=[dict(allowed=False,real=None,filled=False,trial=dict(status='closed',net=v)) for v in (-3,7)]
    assert monitor.score_gold(vetoes)['effect']==-4


def test_first_vote_future_m5_only():
    from datetime import datetime
    line='2026-12-15 10:05:10 | INFO | [EURUSD|forex] Sinal: NEUTRAL | Rede: BUY (escore 0.56) | Técnica: SELL (0.35)'
    at=int(datetime.strptime(line[:19],'%Y-%m-%d %H:%M:%S').timestamp())-10
    def bars(*_):
        return {at:(10,10,8,8),at+300:(8,9,8,9)}
    signals=ai_demo.network([line,line.replace('BUY','SELL')],at+599,{},bars)
    assert signals['EURUSD']==[[at,'BUY','SELL','NEUTRAL',None]]
    resolved=ai_demo.network([],at+600,signals,bars)
    r=monitor.score_network(resolved['EURUSD'],at,at+600)
    assert r['model']['pct']==100 and r['tech']['pct']==0 and r['combined']['pct'] is None
