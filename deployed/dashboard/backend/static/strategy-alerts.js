globalThis.createStrategyAlerts = function(signOut) {
    const el=id=>document.getElementById('watch-'+id);
    const nav=document.getElementById('alerts-nav');
    const date=new Intl.DateTimeFormat('pt-BR',{dateStyle:'short',timeStyle:'short',timeZone:'America/Manaus'});
    const time=t=>date.format(t*1000);
    const decimal=new Intl.NumberFormat('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
    const ratio=v=>v==null?'—':decimal.format(v)+' R';
    const titles={decline:'Queda de desempenho',streak:'Perdas consecutivas',drawdown:'Drawdown realizado'};
    const states=['Sem alerta','Atenção','Crítico'];
    let token,request,timer,history=[];
    function node(tag,text,level) {
        const item=document.createElement(tag);
        if(text!=null) item.textContent=text;
        if(level!=null) item.dataset.level=String(level);
        return item;
    }
    function evidence(a) {
        if(a.rule==='streak') return a.streak+' perdas seguidas';
        if(a.rule==='drawdown') return decimal.format(a.dd)+'% abaixo do pico';
        return ratio(a.prior)+' → '+ratio(a.recent)+' por operação';
    }
    function banner(count,level,message) {
        el('banner').hidden=!count;
        el('banner').dataset.level=level;
        nav.dataset.level=level;
        if(count) nav.dataset.count=count;
        else delete nav.dataset.count;
        const next=count?'BTC · '+message+'  ·  Ver alertas →':'';
        if(el('link').textContent!==next) el('link').textContent=next;
    }
    function card(a,minimum) {
        const box=node('article');
        const title=node('div');
        title.className='ql-line';
        const early=a.closed<minimum;
        title.append(node('h3',a.arm),node('small',a.level||!early?states[a.level]:'Amostra curta',
            early&&!a.level?'pending':a.level));
        const progress=node('progress');
        progress.max=minimum;
        progress.value=Math.min(a.closed,minimum);
        progress.setAttribute('aria-label','Amostra para comparar médias de '+a.arm);
        const metrics=node('dl');
        const add=(name,value)=>metrics.append(node('dt',name),node('dd',value));
        add('Média · últimas 5',ratio(a.recent));
        add('Média · 10 anteriores',ratio(a.prior));
        add('Perdas seguidas',a.streak);
        add('Drawdown atual',decimal.format(a.dd)+'%');
        box.append(title,progress,node('small',early?a.closed+' de '+minimum+' saídas para comparar':a.closed+' saídas confirmadas'),metrics);
        return box;
    }
    function renderHistory() {
        const filter=el('filter').value;
        const selected=history.filter(a=>!filter||a.arm===filter);
        if(!selected.length) return el('history').replaceChildren(node('p','Nenhum alerta encerrado neste estudo para a seleção.'));
        const table=node('table');
        const head=table.createTHead().insertRow();
        for(const name of ['Carteira','Critério','Início','Fim','Maior nível','Última leitura em alerta']) head.append(node('th',name));
        const body=table.createTBody();
        for(const a of selected) {
            const row=body.insertRow();
            for(const v of [a.arm,titles[a.rule],time(a.start),time(a.resolved),states[a.maximum],evidence(a)]) row.append(node('td',v));
        }
        el('history').replaceChildren(table);
    }
    function comparison(results) {
        const table=node('table');
        const head=table.createTHead().insertRow();
        for(const title of ['Carteira','Custos','Versão','Compras','Líquido BUY','Líquido total','Custo incluído','Drawdown','Entradas distintas']) head.append(node('th',title));
        const body=table.createTBody();
        for(const mode of ['base','stress']) for(const arm of ['F','E']) {
            const pair=results[mode][arm];
            for(const key of ['control','candidate']) {
                const s=pair[key],tr=body.insertRow();
                for(const value of [arm,mode==='base'?'Base':'Estresse',key==='control'?'Original':'Candidato',s.buys,
                    ...[s.buy_net,s.net,s.cost].map(v=>'US$ '+decimal.format(v)),decimal.format(s.dd)+'%',key==='control'?'—':pair.changed]) tr.append(node('td',value));
            }
        }
        return table;
    }
    let trainedAt;
    function training(d) {
        if(d?.status==='ok' && d.at && d.at===trainedAt) return;
        trainedAt=null;
        el('adaptive').hidden=true;
        for(const key of ['models','training','period','backtest']) el(key).replaceChildren();
        if(!d || d.status!=='ok') return;
        const labels={collecting:'Em observação',insufficient:'Amostra insuficiente',gaps:'Lacunas',rejected:'Reprovado',review:'Aguardando revisão'};
        const reason={initial:'Treino inicial',weekly:'Treino semanal'};
        el('training').textContent='Última verificação '+time(d.at)+' · '+
            (d.done?'Estudo encerrado':d.remaining?'Novo treino semanal ou por alerta de compras, com intervalo mínimo de 72 h.':'Janela restante insuficiente para iniciar outra validação.');
        for(const e of [...d.items].reverse()) {
            const box=node('article'), t=e.trial;
            const hours=t?.hours||0;
            box.append(node('b',(reason[e.cause]||'Alerta '+e.cause)+' · '+e.id),
                node('small',time(e.created)+' · '+e.training+' exemplos de treino · '+e.calibration+' de calibração'),
                node('small','Dados até '+time(e.cutoff)+' · Avaliação desde '+time(e.first)));
            const progress=node('progress');
            progress.max=336;
            progress.value=hours;
            progress.setAttribute('aria-label','Horas de validação');
            box.append(progress,node('small',hours+' / 336 horas · '+(t?.signals||0)+' sinais de compra · '+(t?.missed||0)+' horas perdidas'));
            box.append(node('p',['F','E'].map(a=>a+' · '+labels[e.verdicts[a]]).join('   /   ')));
            if(t) {
                const details=node('details'), view=node('div');
                details.className='ql-guide';
                view.className='ql-scroll';
                view.append(comparison(t.results));
                details.append(node('summary','Comparar com os originais · '+time(t.stamp)),view);
                box.append(details);
            }
            el('models').append(box);
        }
        el('pilot').hidden=!d.pilot;
        if(d.pilot) {
            el('period').textContent=time(d.pilot.start)+' até '+time(d.pilot.end)+' · Manaus. Este teste usa um modelo anterior treinado para a época. Só a validação futura mede o novo candidato.';
            el('backtest').append(comparison(d.pilot.results));
        }
        el('adaptive').hidden=false;
        trainedAt=d.at;
    }
    function render(d) {
        training(d.adaptive);
        const first=d.alerts[0];
        const count=d.alerts.length+d.issues.length;
        banner(count,first?.level||1,first?states[first.level]+' · '+first.arm+' · '+titles[first.rule]:d.issues[0]);
        el('time').textContent='Consulta '+time(d.now)+(d.stamp?' · M15 até '+time(d.stamp):'')+' · Manaus'+(d.done?' · Estudo encerrado':'');
        el('issues').replaceChildren(...d.issues.map(msg=>node('p',msg,1)));
        if(d.pending) el('issues').append(node('p','Aguardando sincronização do orquestrador.','pending'));
        el('body').hidden=!d.rows.length;
        const ready=d.rows.filter(a=>a.closed>=d.minimum).length;
        el('summary').textContent=(first?d.alerts.length+' alerta(s) de desempenho':'Nenhum alerta de desempenho nas séries disponíveis')+
            ' · '+(ready?ready+' de '+d.rows.length+' com médias comparáveis':'Amostra insuficiente para comparar médias');
        el('cards').replaceChildren(...d.rows.map(a=>card(a,d.minimum)));
        el('active').replaceChildren(...d.alerts.map(a=>{
            const box=node('article',null,a.level);
            box.append(node('b',states[a.level]+' · '+a.arm+' · '+titles[a.rule]),node('p',evidence(a)),node('small','Desde '+time(a.start)));
            return box;
        }));
        history=d.history;
        renderHistory();
    }
    function clear() {
        training(null);
        el('body').hidden=true;
        history=[];
        for(const id of ['issues','time','active','summary','cards','history']) el(id).replaceChildren();
        banner(0,0,'');
    }
    function close() {
        clearInterval(timer);
        request?.abort();
        request=token=null;
        clear();
        el('filter').value='';
    }
    async function poll() {
        if(!token||request||document.hidden) return;
        const current=new AbortController();
        request=current;
        const timeout=setTimeout(()=>current.abort(),11000);
        try {
            const res=await fetch('/quantlab/alerts',{cache:'no-store',redirect:'error',signal:current.signal,
                headers:{Authorization:'Bearer '+token}});
            if(request!==current) return;
            if(res.status===401) return signOut('Sessão expirada. Entre novamente.');
            if(res.status===403) {
                close();
                el('time').textContent='Acesso restrito ao titular.';
                return;
            }
            if(!res.ok) throw Error();
            const data=await res.json();
            if(request===current) render(data);
        } catch {
            if(request===current) {
                clear();
                banner(1,1,'Monitor de estratégias indisponível');
                el('time').textContent='Leitura indisponível. Nova tentativa em até um minuto.';
            }
        } finally {
            clearTimeout(timeout);
            if(request===current) request=null;
        }
    }
    el('filter').addEventListener('change',renderHistory);
    document.addEventListener('visibilitychange',()=>{if(!document.hidden) poll();});
    return {poll,close,open(value){
        close();
        token=value;
        el('time').textContent='Aguardando leitura…';
        timer=setInterval(poll,60000);
        poll();
    }};
};
