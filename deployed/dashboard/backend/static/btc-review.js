// Uses only the owner-visible projection. No network, credentials or trading functions.
function btcReview(study, top=1) {
    if (![1,5,10].includes(top)) throw Error('top');
    const {start,until,history,arms,stamp,done}=study;
    const labels=['F','SELL','E'];
    const sum=rows=>rows.reduce((n,t)=>n+t.net,0);
    const mean=items=>items.length?items.reduce((n,v)=>n+v,0)/items.length:null;
    const observed=history.filter(r=>r.reason!=='janela perdida');
    const missed=history.length-observed.length;
    const count=history.length;
    const expected=Math.min(720,Math.max(0,1+Math.floor((stamp-start)/3600)));
    if (until-start!==720*3600 || count!==expected || missed!==study.missed ||
        history.some((r,i)=>r.at_s!==start+i*3600) ||
        observed.some(r=>!(r.seen>=r.at_s && r.seen<=r.at_s+300 && r.bid>0 && r.ask>=r.bid && r.model_spread>=0)) ||
        (done && (stamp<until || count!==720))) throw Error('history');

    const spreads=observed.map(r=>r.ask-r.bid);
    const latency=observed.map(r=>r.seen-r.at_s);
    const rows={}, books={}, days=new Map();
    const alerts=[];
    if (missed) alerts.push(missed+' hora(s) sem avaliação. Revise as lacunas antes de comparar.');
    for (const arm of labels) {
        const a=arms[arm];
        const closed=a.trades.filter(t=>t.close_at!=null);
        const buys=closed.filter(t=>t.side===1);
        const wins=closed.filter(t=>t.net>1e-7).sort((a,b)=>b.net-a.net);
        const times=new Set(a.trades.map(t=>t.at));
        if (times.size!==a.trades.length || a.closed!==closed.length || a.opened!==a.trades.length-a.closed ||
            (done && a.opened) || Math.abs(sum(closed)-a.realized)>.005001 ||
            observed.filter(r=>r.decision[arm]==='entrada virtual').length!==times.size)
            throw Error('book');
        for (const t of a.trades) {
            const signal=history[(t.at-start)/3600];
            if (!signal || signal.side!==t.side || signal.decision[arm]!=='entrada virtual' ||
                (arm==='SELL' && t.side!==-1) || !Number.isFinite(t.net)) throw Error('entry');
        }
        for (const t of closed) {
            // close_at is the opening time of the confirmed exit bar.
            if (!(t.close_at>=t.at && t.close_at<stamp)) throw Error('exit');
            const day=Math.floor((t.close_at-14400)/86400)*86400+14400;
            if (!days.has(day)) days.set(day,{day,F:0,SELL:0,E:0});
            days.get(day)[arm]+=t.net;
        }
        const removed=wins.slice(0,top);
        const residual=sum(closed)-sum(removed);
        const concentrated=sum(closed)>.005 && residual<.005;
        if (concentrated) alerts.push(arm+' perde o saldo positivo ao retirar '+removed.length+' ganho(s).');
        if (arm!=='SELL' && !buys.length && count) alerts.push(arm+' ainda sem compra encerrada para avaliar.');
        rows[arm]={closed:closed.length,buys:buys.length,buyNet:sum(buys),sellNet:sum(closed)-sum(buys),
            removed:removed.length,residual,concentrated,cost:a.cost,net:a.realized,dd:a.dd_pct};
        books[arm]=new Map(closed.filter(t=>t.side===-1).map(t=>[t.at,t.net]));
    }
    // A sale settled on one arm only is unmatched in the realized comparison.
    for (const arm of ['F','E']) {
        const row=rows[arm];
        const common=[...books[arm].keys()].filter(t=>books.SELL.has(t));
        row.pairs=common.length;
        row.paired=common.reduce((n,t)=>n+books[arm].get(t)-books.SELL.get(t),0);
        row.unpaired=row.sellNet-rows.SELL.sellNet-row.paired;
        row.delta=row.net-rows.SELL.net;
    }
    const daily=[...days.values()].sort((a,b)=>a.day-b.day);
    const phase=done?'Janela encerrada':stamp>=until?'Aguardando saídas':count?'Resultado parcial':'Aguardando a primeira hora';
    return {phase,rows,daily,alerts,missed,count,valid:observed.length,buys:observed.filter(r=>r.side===1).length,
        spread:mean(spreads),model:mean(observed.map(r=>r.model_spread)),
        maxDelay:latency.length?Math.max(...latency):null};
}
if (typeof module!=='undefined') module.exports=btcReview;
