"""Independent replay of the immutable QuantLab observation. No broker dependency."""
import copy
import json
import sys
from pathlib import Path

import btc_shadow as b


def replay(state):
    t=state['stamp']
    mark=[t]+[state['opening']]*4+[0]*(len(state['columns'])-5)
    frame=b.gen5.read_frame(dict(columns=state['columns'],rows=state['bars']+[mark]),b.STEP)
    tape=b.gen5.Market.make(frame,state['spec'],b.STEP,False)
    def run(allow=None,at=None):
        history=copy.deepcopy(state['history'])
        if allow:
            for event in history:
                if event['side']==1 and (at is None or event['at_s']==at):
                    event['ev'][allow]=max(.75,event['ev'][allow])
        summary,books=b.evaluate(history,tape)
        return summary,books,history

    actual,books,history=run()
    if b.encode(actual)!=b.encode(state['summaries']) or b.encode(books)!=b.encode(state['books']):
        raise ValueError('Baseline diverged from QuantLab')
    report=dict(stamp=t,start=state['start'],until=state['until'],hours=len(history),
                missed=state['missed'],done=state['done'],models={},events=[])
    buys=[r for r in history if r['side']==1]
    for arm in ('F','E','SELL'):
        base=actual[arm]
        stats=dict(net=base['realized'],floating=base['floating'],dd=base['dd_pct'],cost=base['cost'],
                   closed=base['closed'],wins=base['wins'],buy=base['buy'],opened=base['opened'])
        report['models'][arm]=stats
        if arm=='SELL':
            continue
        no_gate=run(arm)[0][arm] if buys else base
        stats.update(control=no_gate['realized'],control_dd=no_gate['dd_pct'],
                     control_open=no_gate['opened'],control_float=no_gate['floating'],
                     delta=round(base['realized']-no_gate['realized'],2),
                     evaluated=len(buys),approved=0,veto=0,blocked=0,entered=0,
                     avoided=0.,missed=0.,pending=0,resolved=0,losses=0,profits=0)
        for r in buys:
            time=r['at_s']
            ev=r['ev'][arm]
            approved=ev>=.75
            stats['approved' if approved else 'veto']+=1
            event=dict(at=time,arm=arm,ev=round(ev,5),approved=approved,net=None)
            report['events'].append(event)
            if approved:
                batch=books[arm]
                event['reason']=r['decision'][arm]
            elif arm=='F' and r['scale']>=1:
                event['reason']='Também barrada pela volatilidade'
                stats['blocked']+=1
                continue
            else:
                _,trial,decisions=run(arm,time)
                batch=trial[arm]
                event['reason']=next(v['decision'][arm] for v in decisions if v['at_s']==time)
            trade=next((v for v in batch if v['at']==time and v['side']==1),None)
            if not trade:
                if not approved:
                    stats['blocked']+=1
                continue
            if approved:
                stats['entered']+=1
            if not trade['legs']:
                event['reason']='Em aberto' if approved else 'Simulação pendente'
                if not approved:
                    stats['pending']+=1
                continue
            net=round(trade['net'],2)
            event.update(net=net,reason=trade['legs'][0]['reason'],end=trade['close_at']+b.STEP,
                         cost=round(b.cost(trade),2),volume=trade['qty'])
            if not approved:
                stats['resolved']+=1
                stats['avoided']+=max(0.,-net)
                stats['missed']+=max(0.,net)
                stats['losses']+=int(net<0)
                stats['profits']+=int(net>0)
        for key in ('avoided','missed'):
            stats[key]=round(stats[key],2)
        stats['effect']=round(stats['avoided']-stats['missed'],2)
    report['events'].sort(key=lambda e:-e['at'])
    return report


if __name__=='__main__':
    sys.stdout.buffer.write(b.encode(replay(json.load(sys.stdin))))
