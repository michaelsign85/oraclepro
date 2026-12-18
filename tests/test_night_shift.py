import json

import pytest

from shadow import night_shift as n

CUT = n.midnight(1797562800)


def closed(end,amount,idx,model='A'):
    return dict(start=end-900,end=end,net=amount,fees=-.1,symbol='EURUSD',seq=idx,model=model)


def audit(tmp_path):
    cache = {'90123':closed(CUT-n.DAY,-2,1),'90234':closed(CUT-1,4,2),
             '90345':closed(CUT,-5,3),'90456':closed(CUT-n.DAY-1,3,4)}
    data = dict(at=CUT+100,pending=0,scope=n.sha256(b'41356269').hexdigest(),cache=cache)
    n.save(tmp_path/'killer.json',data)
    return data


def test_manaus_cut_and_privacy(tmp_path):
    audit(tmp_path)
    assert CUT%86400==4*3600
    store=tmp_path/'history'
    store.mkdir()
    for _ in range(2):
        n.publish(CUT+200,tmp_path,store,tmp_path,tmp_path)
    raw=(tmp_path/'night.json').read_text(encoding='utf8')
    assert 'ticket' not in raw and 'scope' not in raw and '90123' not in raw and 'seq"' not in raw
    d=json.loads(raw)
    assert len(list(store.glob('*.json')))==1
    assert d['report']['prior']['net']==3 and d['today']['net']==-5
    assert d['report']['total']['net']==2 and d['report']['total']['fees']==-.2
    assert d['report']['total']['dd']==2 and d['report']['measured']==0
    assert len(d['warnings'])>=2 and not d['labs']


@pytest.mark.parametrize('bad',[dict(pending=1),dict(scope='other'),dict(at=CUT-1),
                                dict(cache={}),dict(at=CUT+2000),dict(at=CUT+1)])
def test_preserve_last_good(tmp_path,bad):
    data=audit(tmp_path)
    n.save(tmp_path/'night.json',{'ok':True})
    n.save(tmp_path/'killer.json',dict(data,**bad))
    with pytest.raises(ValueError):
        n.publish(CUT+800,tmp_path,tmp_path,tmp_path,tmp_path)
    assert n.read(tmp_path/'night.json')=={'ok':True}


def test_deterioration_by_version(tmp_path):
    rows={str(i):closed(CUT-30+i,1 if i<5 else -2,i) for i in range(10)}
    rows.update({str(10+i):closed(CUT-15+i,-1,10+i,None) for i in range(11)})
    rows['100']=closed(CUT,300,100)
    report=n.summarize(rows,CUT,tmp_path,tmp_path)
    assert report['total']['dd']==21 and report['total']['streak']==16
    a=next(r for r in report['models'] if r['model']=='A')
    assert a['weak'] and a['earlier']==5 and a['recent']==-10
    assert not report['models'][0]['weak']


def test_full_candles_only(tmp_path):
    r=closed(CUT-10,-20,2)
    r['start']=CUT-1000
    bars=[[CUT-i*300,1.1,1.106,1.094,1.1,10] for i in [2,3]]
    bars.append([CUT-300,1.1,1.2,1.,1.1,0])
    n.save(tmp_path/'EURUSD.bars',bars)
    (tmp_path/'oracle-engine.log').write_text(
        '[EURUSD] Ordem executada OK Ticket: 32 | SELL 0.1 lots @ 1.100 | SL: 1.110')
    loss=n.losses([dict(r,ticket='32')],tmp_path,tmp_path)[0]
    assert loss['mfe']==.59 and loss['gave_back']
    by_t={b[0]:b for b in bars}
    buy=('EURUSD','BUY',1.1,1.09)
    assert n.excursion(r,buy,by_t)==pytest.approx(.6)
    del by_t[CUT-600]
    assert n.excursion(r,buy,by_t) is None
    assert n.excursion(r,None,by_t) is None
