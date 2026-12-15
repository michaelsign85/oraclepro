const review=require('../deployed/dashboard/backend/static/btc-review.js');
const test=require('node:test'),assert=require('node:assert/strict');
const start=1797375600;
function sample(n=5) {
    const history=Array.from({length:n},(_,i)=>({at_s:start+3600*i,seen:start+3600*i+80,
        bid:100,ask:103,model_spread:2,side:0,decision:{}}));
    const arms=Object.fromEntries(['F','SELL','E'].map(k=>[k,{opened:0,closed:0,realized:0,trades:[],dd_pct:0,cost:0}]));
    return {start,until:start+720*3600,history,arms,stamp:start+n*3600-900,missed:0,done:false};
}
function trade(s,arm,i,net,side=-1,open=false) {
    const r=s.history[i], a=s.arms[arm];
    r.side=side;
    r.decision[arm]='entrada virtual';
    const t={at:r.at_s,net,side};
    if(open) a.opened++;
    else {a.closed++;a.realized+=net;t.close_at=r.at_s+900;}
    a.trades.push(t);
}
test('Same-hour SELL, unique exits and BUY reconcile without floating P&L',()=>{
    const s=sample();
    trade(s,'F',0,11);trade(s,'SELL',0,8);
    trade(s,'SELL',1,4);trade(s,'F',2,-6);
    trade(s,'F',3,2,1);trade(s,'E',3,500,1,true);
    const r=review(s);
    const f=r.rows.F;
    assert.deepEqual([f.pairs,f.paired,f.unpaired,f.buyNet,f.delta],[1,3,-10,2,-5]);
    assert.equal(r.rows.E.delta,-12);
    assert.equal(r.rows.E.buys,0);
    assert.equal(r.daily.reduce((n,d)=>n+d.E,0),0);
    assert.equal(f.residual,-4);
    assert.ok(f.concentrated);
    assert.equal(review(s,5).rows.F.residual,-6);
    assert.equal(review(s,10).rows.F.removed,2);
    assert.throws(()=>review(s,3));
});
test('Never counts missed H1 as a vote, price or latency sample',()=>{
    const s=sample(2);
    s.history[0]={at_s:start,reason:'janela perdida'};
    s.missed=1;
    const r=review(s);
    assert.deepEqual([r.count,r.valid,r.missed,r.spread,r.model,r.maxDelay],[2,1,1,3,2,80]);
    assert.equal(review(sample(0)).spread,null);
});
test('Refuses incomplete, duplicate and unmatched events',()=>{
    const s=sample();
    trade(s,'F',0,8);
    for(const change of [
        d=>d.history.pop(),d=>d.history[1].at_s=start,d=>d.history[0].seen=start+301,
        d=>d.history[0].decision.F='filtro',d=>d.done=true,d=>d.arms.F.realized++,
        d=>d.arms.F.trades[0].close_at=d.stamp,d=>trade(d,'F',0,8)
    ]){
        const d=structuredClone(s);
        change(d);
        assert.throws(()=>review(d));
    }
});
test('Complete window can still be settling, no automatic winner',()=>{
    const s=sample(720);
    s.stamp=s.until;
    trade(s,'E',719,1,1,true);
    assert.equal(review(s).phase,'Aguardando saídas');
    s.done=true;
    assert.throws(()=>review(s));
    s.arms.E.trades[0].close_at=s.until-900;
    Object.assign(s.arms.E,{opened:0,closed:1,realized:1});
    assert.equal(review(s).phase,'Janela encerrada');
});
test('Realized days split at local midnight in Manaus',()=>{
    const s=sample(6);
    trade(s,'SELL',4,3);trade(s,'SELL',5,-2);
    assert.deepEqual(review(s).daily.map(d=>d.SELL),[3,-2]);
});
