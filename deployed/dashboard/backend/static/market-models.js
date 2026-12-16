globalThis.createMarketModels=function(signOut) {
    const el=id=>document.getElementById('mc-'+id);
    const symbols=['XAUUSD','EURUSD','GBPUSD','USDJPY'];
    const clock=new Intl.DateTimeFormat('pt-BR',{dateStyle:'short',timeStyle:'short',timeZone:'America/Manaus'});
    const date=t=>clock.format(t*1000);
    const money=new Intl.NumberFormat('pt-BR',{style:'currency',currency:'USD'});
    const tasks={entry:'Entrada',exit:'Saída',direction:'Direção M5'};
    const states={collecting:'Em observação',gap:'Lacuna de dados',insufficient:'Amostra insuficiente',rejected:'Reprovado',review:'Revisão humana'};
    const reasons={initial:'Treino inicial',weekly:'Treino semanal',losses:'Perdas consecutivas',decline:'Queda de desempenho'};
    let token,pending,payload,key,symbol=symbols[0];
    function node(tag,txt,cls) {
        const n=document.createElement(tag);
        if(txt!==undefined) n.textContent=txt;
        if(cls) n.className=cls;
        return n;
    }
    function table(group) {
        const view=node('div',undefined,'ql-scroll'),t=node('table');
        const head=t.createTHead().insertRow();
        for(const title of ['Modelo','Custo','Casos','Decisões distintas','Ações original / candidato','Líquido original','Líquido candidato','DD original','DD candidato']) head.append(node('th',title));
        const body=t.createTBody();
        for(const [task,modes] of Object.entries(group)) for(const mode of ['base','stress']) {
            const cell=modes[mode];
            const a=cell.control,b=cell.candidate;
            const row=body.insertRow();
            for(const value of [tasks[task],mode==='base'?'Base':'Estresse',cell.cases,cell.changed,
                a.n+' / '+b.n,...[a.net,b.net,a.dd,b.dd].map(v=>cell.cases?money.format(v):'—')]) row.append(node('td',value));
        }
        view.append(t);
        return view;
    }
    function show() {
        if(!payload) return;
        const d=payload.markets[symbol],gold=symbol==='XAUUSD';
        for(const btn of el('symbols').children) btn.setAttribute('aria-pressed',String(btn.dataset.symbol===symbol));
        const panel=el('panel');
        panel.replaceChildren();
        if(d.status!=='ok') {
            panel.append(node('p','Leitura indisponível ou atrasada para '+symbol+'. Validação pendente.'));
            return;
        }
        panel.append(node('h3',symbol+' · '+(gold?'XGBoost de entrada e saída':'CNN-GRU com camada de decisão individual')),
            node('small','Última verificação '+date(d.at)+' · Manaus'),
            node('p',gold?'As avaliações futuras dependem de propostas e revisões do Automatic Gold. Entradas e saídas são testes separados e não devem ser somados.':
                'Comparação da direção prevista pela rede em velas M5 fechadas, com 0,01 lote simulado. Não reproduz todas as regras do bot.'));
        for(const [i,e] of [...d.items].reverse().entries()) {
            const part=node(i?'details':'article');
            const title=reasons[e.reason]+' · '+date(e.created)+' · '+e.id.slice(0,12);
            part.append(node(i?'summary':'h4',title));
            part.append(node('small','Dados futuros de '+date(e.first)+' a '+date(e.first+14*86400)+' · Mais 1 h para desfechos'));
            for(const [name,count] of Object.entries(e.counts)){
                const r=e.results?.[name];
                const label=r?.status||'collecting';
                const n=r?.metrics.base.cases||0, min=gold?20:500;
                const line=node('div',undefined,'mc-line');
                line.append(node('b',tasks[name]),node('span',count+' exemplos de treino'),node('span',n+' / '+min+' casos mínimos'),node('strong',states[label],label));
                part.append(line);
            }
            if(e.results) part.append(table(Object.fromEntries(Object.entries(e.results).map(([k,v])=>[k,v.metrics]))));
            else part.append(node('small','Aguardando a primeira verificação após o treino.'));
            panel.append(part);
        }
        if(d.pilot) {
            const details=node('details');
            details.append(node('summary','Teste histórico do método'),node('small','Versão anterior à janela de teste. Esses resultados não contam para aprovar os pesos novos.'),table(d.pilot));
            panel.append(details);
        }
    }
    function select(name) {
        symbol=name;
        show();
    }
    for(const name of symbols) {
        const btn=node('button',name);
        btn.type='button';
        btn.dataset.symbol=name;
        btn.addEventListener('click',()=>select(name));
        el('symbols').append(btn);
    }
    function close() {
        pending?.abort();
        pending=token=payload=key=null;
        symbol=symbols[0];
        el('panel').replaceChildren();
        el('time').textContent='';
    }
    async function poll() {
        if(!token||pending||document.hidden) return;
        const controller=new AbortController();
        pending=controller;
        const timeout=setTimeout(()=>controller.abort(),11000);
        try {
            const res=await fetch('/research/candidates',{headers:{Authorization:'Bearer '+token},
                signal:controller.signal,cache:'no-store',redirect:'error'});
            if(controller!==pending) return;
            if(res.status===401) return signOut('Sessão expirada. Entre novamente.');
            if(res.status===403){close();el('time').textContent='Acesso restrito ao titular.';return;}
            if(!res.ok) throw Error();
            const data=await res.json();
            if(controller!==pending) return;
            const signature=JSON.stringify(data.markets);
            el('time').textContent='Consulta '+date(data.now)+' · Verificação individual a cada hora';
            if(signature!==key) {payload=data;show();key=signature;}
        } catch {
            if(controller===pending){
                key=payload=null;
                el('panel').replaceChildren();
                el('time').textContent='Monitor indisponível. Nova tentativa automática.';
            }
        } finally {
            clearTimeout(timeout);
            if(controller===pending) pending=null;
        }
    }
    document.addEventListener('visibilitychange',()=>{if(!document.hidden) poll();});
    return {poll,close,open(value){close();token=value;return poll();}};
};
