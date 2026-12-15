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

    function render(data) {
        if (data.study) {
            state=data.study;
            revision=data.revision;
        }
        if (!data.revision) state=revision=null;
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
            const resp=await fetch('/quantlab/btc'+(revision?'?since='+encodeURIComponent(revision):''),{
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
