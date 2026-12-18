// Isolated read-only view. Keep credentials in the dashboard session, never in the DOM.
globalThis.createBtcLab = function (signOut) {
    const el = id => document.getElementById('ql-' + id);
    const names = { F:'XGBoost + volatilidade', SELL:'Controle técnico', E:'XGBoost original' };
    const arms = Object.keys(names);
    const date = new Intl.DateTimeFormat('pt-BR', {dateStyle:'short', timeStyle:'short', timeZone:'America/Manaus'});
    const clock = new Intl.DateTimeFormat('pt-BR', {timeStyle:'medium', timeZone:'America/Manaus'});
    const stamp = t => date.format(t*1000);
    const num = (n,digits=2) => n.toLocaleString('pt-BR',{minimumFractionDigits:digits,maximumFractionDigits:digits});
    const usd = v => 'US$ ' + num(v);
    const sign = v => v > 0 ? 'ql-pos' : v < 0 ? 'ql-neg' : '';
    const node = (tag,text,cls) => {
        const n = document.createElement(tag);
        if (text !== undefined) n.textContent = text;
        if (cls) n.className = cls;
        return n;
    };
    const reasons = {SL:'Stop', TP:'Alvo', BE:'Breakeven', TRAIL:'Trailing stop', TIME:'Prazo', EARLY:'Saída antecipada'};
    const status = {ok:'Coleta ativa', error:'Falha na coleta', waiting:'Aguardando cotação', stale:'Leitura atrasada', done:'Estudo encerrado'};
    let token, request, state, revision, tick, lastTable;
    let view='open', limit=25;
    const buttons = Array.from(document.querySelectorAll('#page-btc-lab [data-view]'));
    function setView(next) {
        view = next;
        limit = 25;
        for (const button of buttons) button.setAttribute('aria-pressed',String(button.dataset.view === view));
        el('log').scrollTop=0;
        if (state) journal();
    }
    for (const button of buttons) button.addEventListener('click',()=>setView(button.dataset.view));
    el('arm').addEventListener('change',()=>setView(view));
    el('more').addEventListener('click',()=>{limit+=25; journal();});
    const estimate = t => t.side*((t.side===1 ? tick.bid : tick.ask)-t.entry)*t.qty+t.carry;

    function cards() {
        el('cards').replaceChildren(...arms.map(arm => {
            const a = state.arms[arm];
            const card = node('article',undefined,'ql-model');
            const title = node('h3');
            title.append(node('span',arm),names[arm]);
            const stats = node('dl');
            const add = (key,value,cls) => stats.append(node('dt',key),node('dd',value,cls));
            const live = a.trades.filter(t=>!t.close_at).reduce((v,t)=>tick?v+estimate(t):0,0);
            add('Abertas · encerradas', a.opened+' · '+a.closed);
            add('Flutuante M15',usd(a.floating),sign(a.floating));
            add('Estimativa ao vivo',a.opened && tick ? usd(live) : '—',sign(live));
            add('Patrimônio M15',usd(10000+a.realized+a.floating));
            add('Custos de encerradas',usd(a.cost));
            add('Drawdown máximo',num(a.dd_pct)+'%');
            add('Acerto',a.closed ? num(100*a.wins/a.closed,1)+'%' : '—');
            add('Compras · vendas',num(a.buy)+' / '+num(a.sell));
            card.append(title,node('small','Resultado líquido realizado'),
                node('div',usd(a.realized),'ql-net '+sign(a.realized)),stats);
            return card;
        }));
        el('delta').textContent = 'Vantagem realizada de F sobre SELL  ·  '+usd(state.arms.F.realized-state.arms.SELL.realized);
    }

    function journal() {
        const selected = el('arm').value ? [el('arm').value] : arms;
        const log = el('log');
        const decisions = view==='decisions';
        const closed = view==='closed';
        const rows = decisions ? [...state.history].reverse() :
            selected.flatMap(arm=>state.arms[arm].trades.filter(t=>Boolean(t.close_at)===closed)
                .map(t=>({...t,arm}))).sort((a,b)=>(b.close_at||b.at)-(a.close_at||a.at));
        const headings = decisions ? ['Hora','Sinal',...selected,'Eficiência H1','Spread observado / sim.'] :
            ['Entrada','Carteira','Lado','Lote','Preço','Stop','Alvo',...(closed?['Saída · M15','Custos','Líquido']:['Flutuante M15','Ao vivo'])];
        const table = node('table');
        const head = table.createTHead().insertRow();
        for (const h of headings) head.append(node('th',h));
        const body = table.createTBody();
        for (const row of rows.slice(0,limit)) {
            const tr = body.insertRow();
            function cell(value,small,cls) {
                const td = node('td',value,cls);
                if (small) td.append(node('small',small));
                tr.append(td);
                return td;
            }
            if (decisions) {
                cell(stamp(row.at_s));
                cell(row.side===1 ? 'BUY · tendência H4' : row.side===-1 ? 'SELL · rompimento' : row.reason);
                for (const arm of selected) {
                    const ev = row.ev[arm];
                    const note = ev!==undefined ? 'EV US$ '+num(ev,4) :
                        row.side===-1 ? 'Regra técnica' : arm==='SELL' ? 'Sem IA' : 'IA não consultada';
                    cell(row.decision[arm],note,row.decision[arm]==='entrada virtual'?'ql-pos':'');
                }
                cell(row.er==null?'—':num(100*row.er,1)+'%');
                cell(row.ask ? num(row.ask-row.bid,3)+' / '+num(row.model_spread,3) : '—');
            } else {
                cell(stamp(row.at)); cell(row.arm);
                cell(row.side===1?'BUY':'SELL',row.pending?'Saída pendente':'');
                cell(num(row.qty)); cell(num(row.entry,3));
                const stop=cell(num(row.stop,3));
                if(row.updates.length){
                    const history=node('details');
                    history.append(node('summary',row.updates.length+' ajustes'),node('small','Inicial '+num(row.initial,3)));
                    for(const u of row.updates) history.append(node('small',stamp(u.at+900)+' · '+num(u.stop,3)));
                    stop.append(history);
                }
                cell(num(row.target,3));
                if (closed) {
                    cell(stamp(row.close_at), (reasons[row.reason]||row.reason)+' · '+num(row.price,3));
                    cell(usd(row.spread+row.slippage+row.commission-row.swap),'Swap '+usd(row.swap));
                }
                cell(usd(row.net),null,sign(row.net));
                if (!closed) cell('—').dataset.live=row.arm+'-'+row.at;
            }
        }
        const empty = decisions ? 'Aguardando a primeira avaliação H1.' : closed ? 'Nenhuma operação encerrada.' :
            'Nenhuma posição virtual aberta. Consulte Decisões para ver os sinais e bloqueios.';
        log.replaceChildren(rows.length ? table : node('p',empty));
        el('more').hidden = rows.length<=limit;
        el('count').textContent = Math.min(rows.length,limit)+' de '+rows.length+' registros · mais recentes primeiro';
        lastTable=revision;
        markOpen();
    }

    function markOpen() {
        if(view!=='open') return;
        for(const arm of arms) for(const trade of state.arms[arm].trades) {
            if(trade.close_at) continue;
            const td=el('log').querySelector('[data-live="'+arm+'-'+trade.at+'"]');
            if(!td) continue;
            td.textContent=tick?usd(estimate(trade)):'—';
            td.className=tick?sign(estimate(trade)):'';
        }
    }

    let report, phase;
    const dayFormat=new Intl.DateTimeFormat('pt-BR',{dateStyle:'short',timeZone:'America/Manaus'});
    const dayName=d=>dayFormat.format(d.day*1000);
    const candidates=['F','E'];
    const clearReport=()=>{
        report=null;
        el('export').disabled=true;
        el('report').hidden=true;
        for (const id of ['quality','alerts','pairs','stress','daily','phase']) el(id).replaceChildren();
    };
    function reviewTable(id, headings, rows) {
        const table=node('table');
        const head=table.createTHead().insertRow();
        for(const title of headings) head.append(node('th',title));
        const body=table.createTBody();
        for (const cells of rows) {
            const row=body.insertRow();
            for(const v of cells) row.append(typeof v==='number'?node('td',usd(v),sign(v)):node('td',v));
        }
        el(id).replaceChildren(rows.length?table:node('small','Nenhuma operação encerrada.'));
    }
    function review() {
        clearReport();
        if(!state) return;
        try {
            report=btcReview(state,Number(el('top').value));
        } catch {
            el('phase').textContent='Não foi possível conciliar as decisões com as operações. Relatório indisponível.';
            return;
        }
        const r=report;
        const quality=(key,value)=>{
            const box=node('div');
            box.append(node('small',key),node('b',value));
            el('quality').append(box);
        };
        quality('Horas válidas / registradas',r.valid+' / '+r.count);
        quality('Sinais técnicos de compra',String(r.buys));
        quality('Maior atraso de leitura H1',r.valid?r.maxDelay+' s':'—');
        quality('Spread médio observado / simulado',r.valid?num(r.spread,3)+' / '+num(r.model,3):'—');
        for (const alert of r.alerts) el('alerts').append(node('p',alert));
        reviewTable('pairs',['Contra SELL','Compras','Vendas pareadas','Dif. nos pares','Sem par (dif.)','Dif. líquida'],
            candidates.map(arm=>{
                const a=r.rows[arm];
                return [arm,a.buyNet,String(a.pairs),a.paired,a.unpaired,a.delta];
            }));
        reviewTable('stress',['Carteira','Encerradas','Custos','Drawdown','Líquido','Ganhos retirados','Restante'],
            arms.map(arm=>{
                const a=r.rows[arm];
                return [arm,String(a.closed),usd(a.cost),num(a.dd)+'%',a.net,String(a.removed),a.closed?a.residual:'—'];
            }));
        reviewTable('daily',['Dia',...arms],[...r.daily].reverse().map(d=>[dayName(d),...arms.map(a=>d[a])]));
        el('report').hidden=false;
    }
    function reviewStatus() {
        if(!report) return;
        const fresh=phase==='ok'||phase==='done';
        el('phase').textContent=(fresh?'':'Última leitura confirmada · ')+report.phase+' · '+stamp(state.seen)+' · Sem seleção automática';
        el('export').disabled=!fresh || !report.count;
    }
    el('top').addEventListener('change',()=>{review();reviewStatus();});
    el('export').addEventListener('click',()=>{
        if(!report || el('export').disabled) return;
        const r=report;
        const lines=[
            ['QuantLab BTCUSD',r.phase,'Manaus',stamp(state.seen),'Início',stamp(state.start),'Fim das entradas',stamp(state.until)],
            ['Horas válidas','Perdidas','Sinais BUY','Maior atraso (s)','Spread médio','Spread simulado médio','Retirar até'],
            [r.valid,r.missed,r.buys,r.maxDelay,r.spread,r.model,el('top').value],[],
            ['Carteira','Fechadas','Compras','BUY líquido','SELL líquido','Custos incluídos','Drawdown original (%)','Líquido','Retiradas','Restante','Pares com SELL','Dif. pareada','Dif. sem par','Dif. total'],
            ...arms.map(arm=>{
                const a=r.rows[arm];
                return [arm,a.closed,a.buys,a.buyNet,a.sellNet,a.cost,a.dd,a.net,a.removed,a.closed?a.residual:null,a.pairs,a.paired,a.unpaired,a.delta];
            }),[],['Dia de saída',...arms],...r.daily.map(d=>[dayName(d),...arms.map(a=>d[a])]),
            [],...r.alerts.map(msg=>[msg])
        ];
        const encode=v=>typeof v==='number'?String(Number(v.toFixed(6))).replace('.',','):'"'+String(v??'').replaceAll('"','""')+'"';
        const content=lines.map(line=>line.map(encode).join(';')).join('\r\n');
        const url=URL.createObjectURL(new Blob(['\ufeff',content],{type:'text/csv;charset=utf-8'}));
        const a=node('a');
        a.href=url;
        a.download='QuantLab-BTC-'+state.stamp+'.csv';
        a.click();
        setTimeout(()=>URL.revokeObjectURL(url),1500);
    });

    let selector;
    function resetSelector() {
        selector=null;
        el('observer-body').hidden=true;
        for (const id of ['observer-status','observer-metrics','observer-note','matrix','choices']) el(id).replaceChildren();
    }
    function displaySelector(data) {
        if (!state || selector?.revision!==revision) resetSelector();
        if (data.selector?.revision===revision && revision && data.selector.stamp===state?.stamp) {
            selector=data.selector;
            const {log,table,first,net,cost,active,floating,closed,trend}=selector;
            const last=log.at(-1);
            const metrics=el('observer-metrics');
            metrics.replaceChildren();
            function metric(label,value,cls) {
                const box=node('div');
                box.append(node('small',label),node('b',value,cls));
                metrics.append(box);
            }
            metric('Regime H1',trend||'—');
            metric('Última decisão',last?(last.arm||'Ficar de fora'):'Aguardando');
            metric('Fração da entrada',last?last.weight+'%':'—');
            metric('Encerradas',String(closed));
            metric('Líquido simulado',closed?usd(net):'—',sign(net));
            metric('Custos incluídos',closed?usd(cost):'—');
            metric('Flutuante M15',active?usd(floating):'—',sign(floating));
            el('observer-note').textContent=last?stamp(last.at)+' · '+last.why+' · '+log.length+' avaliações desde '+stamp(first):
                'Início previsto em '+stamp(first)+'. Horas anteriores servem apenas como contexto.';
            const side=n=>n===1?'BUY':n===-1?'SELL':'—';
            reviewTable('matrix',['Regime','Lado','Carteira','Saídas','Média em R','Teto','Critério'],
                table.map(t=>[t.trend,side(t.side),t.arm,String(t.n),t.mean==null?'—':num(t.mean,3),t.weight+'%',
                    t.pause?'Pausa até '+stamp(t.pause):t.why]));
            reviewTable('choices',['Hora H1','Regime','Seleção','Fração','Motivo','Líquido'],
                [...log].reverse().map(t=>[stamp(t.at),t.trend,t.arm?t.arm+' · '+side(t.side):'Fora',t.weight+'%',t.why,
                    t.net??(t.arm?'Aberta':'—')]));
        }
        const ready=selector && (phase==='done'||phase==='ok');
        el('observer-body').hidden=!ready;
        el('observer-status').textContent=phase!=='ok' && phase!=='done'?'Coleta indisponível. Avaliação suspensa.':
            !selector?'Aguardando o relatório da mesma leitura M15.':
            phase==='done'?'Estudo encerrado · histórico final':
            state.stamp>=state.until?'Janela de entradas encerrada':'Seleção por regras · uma posição virtual por vez';
    }

    const compare = node('section',undefined,'ql-journal');
    compare.hidden=true;
    el('content').before(compare);
    function showComparison(data) {
        const v=data.comparison529;
        if (!v) { compare.hidden=true; compare.replaceChildren(); return; }
        const stale=v.failed || (!v.done && (data.now-v.stamp>1500 || v.seen>data.now+5));
        const tick529=!stale && !v.done && (data.tick || data.tick529);
        const heading=node('div',undefined,'ql-line');
        heading.append(node('h3','BTC · Gen 5.29 × 5.28 × 5.24'),
            node('span',v.done?'Encerrado':stale?'Leitura atrasada':data.now<v.start?'Aguardando primeira H1':'Em observação','ql-kicker'));
        const info=node('p',stamp(v.start)+' → '+stamp(v.until)+' · Manaus · '+v.hours+'/720 horas · '+v.missed+' perdidas · Leitura '+stamp(v.seen),'ql-sub');
        const grid=node('div');
        grid.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(min(225px,100%),1fr));gap:12px';
        const names529={'529':'Após 2 perdas','528':'Histórico de 30 dias','524':'SELL original'};
        const decisions={enter:'Entrada simulada',neutral:'Sem sinal',filtered:'Rompimento bloqueado',
            late:'Leitura atrasada',gap:'Lacuna no histórico',position:'Vaga ocupada',cooldown:'Pausa após perdas',
            budget:'Orçamento insuficiente',size:'Lote insuficiente',exposure:'Exposição máxima',
            spread:'Spread alto',killer:'Estratégia reprovada',no_quote:'Sem cotação'};
        for (const id of ['529','528','524']) {
            const a=v.views[id], p=a.active;
            const title=node('h3');
            title.append(node('span','5.'+id.slice(1)),names529[id]);
            const card=node('article',undefined,'ql-model'), stats=node('dl');
            const add=(k,x,cls)=>stats.append(node('dt',k),node('dd',x,cls));
            const fl=p && tick529 ? (p.entry-tick529.ask)*p.qty+p.swap : a.floating;
            add('Líquido realizado',usd(a.net),sign(a.net));
            add(p && tick529?'Flutuante ao vivo':'Flutuante M15',usd(fl),sign(fl));
            add('Patrimônio',usd(10000+a.net+fl));
            add('Custos encerrados',usd(a.cost));
            add('Drawdown M15',num(a.dd)+'%');
            add('Fechadas · vitórias',a.n+' · '+a.wins);
            add('Rompimentos',String(a.extra));
            if (p) {
                add('SELL · lote',num(p.entry,3)+' · '+num(p.qty));
                add('Stop atual',num(p.sl,3));
            }
            if (a.last) add('Última saída',stamp(a.last.close)+' · '+usd(a.last.net),sign(a.last.net));
            const last=a.decisions.at(-1);
            if (last) add('Última H1',decisions[last.decision]||last.decision);
            card.append(title,stats);
            grid.append(card);
        }
        const details=node('details',undefined,'ql-guide');
        details.open=!!compare.querySelector('details[open]');
        details.append(node('summary','Últimas decisões por hora'));
        for (const [i,r] of v.views['529'].decisions.entries()) {
            const lines=['529','528','524'].map(id=>{
                const item=v.views[id].decisions[i];
                return '5.'+id.slice(1)+' '+(decisions[item.decision]||item.decision);
            });
            details.append(node('p',stamp(r.at)+' · '+lines.join(' / ')));
        }
        compare.replaceChildren(heading,info,node('p','Três carteiras virtuais de US$ 10.000 · risco máximo planejado de 0,75% · sem envio de ordens','ql-sub'),grid,details);
        compare.hidden=false;
    }
    function render(data) {
        try { showComparison(data); } catch { compare.hidden=true; }
        phase=data.phase;
        if (data.study) {
            state=data.study;
            revision=data.revision;
            review();
        }
        if (!data.revision) {
            state=revision=lastTable=null;
            clearReport();
        }
        reviewStatus();
        displaySelector(data);
        tick=data.phase==='ok'?data.tick:null;
        const healthy=Boolean(tick);
        el('status').dataset.ok=String(healthy);
        el('status').textContent=data.phase==='ok'&&!tick?'Cotação indisponível':status[data.phase];
        el('error').hidden=!['stale','error','waiting'].includes(data.phase);
        el('error').textContent='Última tentativa em '+stamp(data.collector)+'. Exibindo apenas os últimos dados confirmados.';
        el('content').hidden=!state;
        if(!state) return;
        el('tick').textContent=tick ? num(tick.bid,3)+' / '+num(tick.ask,3) : '—';
        el('spread').textContent=tick ? 'US$ '+num(tick.ask-tick.bid,3) : '—';
        el('quote').textContent=tick ? clock.format(tick.time*1000) : '—';
        el('last').textContent=stamp(state.seen);
        const next=state.start+state.history.length*3600;
        el('next').textContent=next>=state.until?'Entradas encerradas':stamp(next);
        el('dates').textContent=stamp(state.start)+'  →  '+stamp(state.until);
        el('hours').textContent=state.history.length+' / 720 horas · '+state.missed+' perdidas';
        el('progress').value=state.history.length;
        cards();
        if(lastTable!==revision) journal();
        else markOpen();
    }

    function close() {
        compare.replaceChildren();
        compare.hidden=true;
        resetSelector();
        clearReport();
        el('top').value='1';
        request?.abort();
        request=token=state=tick=revision=lastTable=null;
        el('content').hidden=true;
        el('error').hidden=true;
        el('arm').value='';
        el('cards').replaceChildren();
        el('log').replaceChildren();
        for(const id of ['tick','spread','quote','last','next','dates','hours','delta','count']) el(id).textContent='';
        el('status').textContent='Aguardando leitura';
        el('status').dataset.ok='false';
        setView('open');
    }

    async function poll() {
        if(!token || request || document.hidden) return;
        const current=new AbortController();
        request=current;
        const timeout=setTimeout(()=>current.abort(),11000);
        try {
            const params=new URLSearchParams();
            if(revision) params.set('since',revision);
            if(selector) params.set('observer',selector.revision);
            const resp=await fetch('/quantlab/btc'+(revision?'?'+params:''),{
                cache:'no-store',redirect:'error',signal:current.signal,headers:{Authorization:'Bearer '+token}
            });
            if(current!==request) return;
            if(resp.status===401) return signOut('Sessão expirada. Entre novamente.');
            if(resp.status===403) {
                close();
                el('status').textContent='Acesso restrito ao titular';
                return;
            }
            if(!resp.ok) throw new Error();
            const data=await resp.json();
            if(current===request) render(data);
        } catch {
            if(current===request) {
                phase='error';
                compare.hidden=true;
                reviewStatus();
                el('error').hidden=false;
                el('error').textContent='Não foi possível atualizar. Nova tentativa em 15 segundos.';
                el('status').textContent='Dados indisponíveis';
                el('status').dataset.ok='false';
                el('content').hidden=true;
            }
        } finally {
            clearTimeout(timeout);
            if(current===request) request=null;
        }
    }
    document.addEventListener('visibilitychange',()=>{if(!document.hidden) poll();});
    return {close,poll,open(value){close();token=value;return poll();}};
};
