globalThis.createAiMonitor=function(signOut){
    const get=id=>document.getElementById('ai-'+id);
    const tabs=Array.from(document.querySelectorAll('#page-ai-monitor [data-ai]'));
    const body=get('body');
    const stamp=t=>new Date(t*1000).toLocaleString('pt-BR',{dateStyle:'short',timeStyle:'short',timeZone:'America/Manaus'});
    const cash=n=>n==null?'—':n.toLocaleString('pt-BR',{style:'currency',currency:'USD'});
    const num=(n,d=1)=>n.toLocaleString('pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d});
    const color=n=>n>0?'ql-pos':n<0?'ql-neg':'';
    const money=n=>node('span',cash(n),color(n));
    const count=(n,one,many)=>n+' '+(n===1?one:many);
    const score=a=>a.n?num(a.pct)+'% · '+a.correct+'/'+a.n:'—';
    let token,req,data,last=0,tab='gold',fingerprint;
    function node(tag,text,cls){
        const n=document.createElement(tag);
        if(text!==undefined)n.textContent=text;
        if(cls)n.className=cls;
        return n;
    }
    function box(title){
        const n=node('section',undefined,'ai-box');
        n.append(node('h3',title));
        body.append(n);
        return n;
    }
    function grid(parent,items){
        const list=node('div',undefined,'ai-grid');
        for(const [label,value,detail,style] of items){
            const item=node('article');
            item.append(node('small',label),node('strong',value,style),node('small',detail));
            list.append(item);
        }
        parent.append(list);
    }
    function table(parent,headers,rows){
        if(!rows.length){parent.append(node('p','Ainda não há avaliações neste período.'));return;}
        const scroller=node('div',undefined,'ai-table');
        const t=node('table'),head=t.createTHead().insertRow(),tb=t.createTBody();
        for(const col of headers.split('|'))head.append(node('th',col));
        for(const row of rows){
            const tr=tb.insertRow();
            for(const v of row)tr.insertCell().append(v);
        }
        scroller.append(t);parent.append(scroller);
    }
    function details(p,title,text){
        const d=node('details');
        d.append(node('summary',title),node('p',text));
        p.append(d);
    }
    function impact(p,a){
        grid(p,[
          ['Perdas evitadas · estimativa',a.resolved?cash(a.avoided):'—',count(a.losses,'perda simulada','perdas simuladas'),'ql-pos'],
          ['Ganhos não capturados',a.resolved?cash(a.missed):'—',count(a.profits,'ganho simulado','ganhos simulados'),'ql-neg'],
          ['Efeito estimado dos vetos',a.resolved?cash(a.effect):'—','Vetos avaliados · '+a.resolved+' de '+a.veto,color(a.effect)]
        ]);
        if(a.resolved<10)p.append(node('p','Poucos casos avaliados. A estimativa ainda pode mudar bastante.','ai-warn'));
    }
    function gold(d){
        if(!Object.keys(d.models).length)box('XAUUSD · Automatic Gold').append(node('p','Nenhuma proposta avaliada pelo XGBoost no período.'));
        const explain={pending:'Aguardando velas',ambiguous:'Ordem dos preços incerta',gap:'Lacuna M1',invalid:'Dados inválidos',rollover:'Virada de swap'};
        for(const [version,a] of Object.entries(d.models)){
            const p=box('XAUUSD · XGBoost de entrada');
            p.append(node('p',count(a.evaluated,'proposta','propostas')+' · '+count(a.approved,'aprovada','aprovadas')+' · '+count(a.veto,'vetada','vetadas')+' · '+a.pending+' em avaliação'));
            impact(p,a);
            p.append(node('p','Simulação de cada entrada vetada por até 60 minutos com stop e alvo fixos. Os valores não fazem parte do saldo da demo.'));
            details(p,'Como estimamos o resultado','Usamos o preço e o lote registrados, spread da proposta e US$ 0,02 por unidade de derrapagem na entrada e na saída a mercado ou stop. Sem comissão. Excluímos casos sem velas, com virada de swap ou com sequência de preços incerta. Não reproduzimos trailing, breakeven, saídas do motor nem competição por capital. Cada proposta é independente.');
            const out=box('Deriv Demo · resultado das operações executadas');
            grid(out,[
                ['Líquido registrado',a.closed?cash(a.realized):'—','Com lucro · '+a.wins+' de '+a.closed,color(a.realized)],
                ['XGBoost de saída',count(a.reviews,'revisão','revisões'),count(a.requests,'fechamento confirmado','fechamentos confirmados')],
                ['Efeito estimado das saídas',a.measured?cash(a.exit_effect):'—',count(a.measured,'saída avaliada','saídas avaliadas'),color(a.exit_effect)]
            ]);
            out.append(node('p','A saída compara o líquido da demo com manter a posição sob stop e alvo originais até 60 minutos da entrada. Não some esta estimativa à dos vetos.'));
            const audit=box('Decisões de ouro · '+version);
            const rows=d.rows.filter(r=>r.version===version);
            table(audit,'Hora da proposta|Lado|Previsão em R|Entrada|Líquido demo|Sem intervenção¹|Efeito estimado|Referência',
                rows.map(r=>{
                    const alt=r.trial||r.hold;
                    const diff=alt?.status==='closed'?(r.allowed?r.real:0)-alt.net:null;
                    return [stamp(r.at),r.side,num(r.score,4),!r.allowed?'Vetada':r.filled?'Executada':'Aprovada sem execução',
                        money(r.real),money(alt?.net),money(diff),alt?alt.reason||explain[alt.status]:'—'];
                }));
            audit.append(node('p','¹ Nas recusas, simula a entrada. Nas saídas antecipadas, simula manter a posição. R representa o risco inicial.'));
            table(audit,'Hora da revisão|Previsão em R|Indicação|Fechamento confirmado|Resultado demo',
                rows.filter(r=>r.review).map(r=>[stamp(r.review.at),num(r.review.score,4),r.review.score>0?'Sair':'Manter',r.confirmed?'Sim':'Não',money(r.real)]));
        }
    }
    function btc(d){
        const p=box('BTCUSD · comparação de carteiras virtuais');
        p.append(node('p',stamp(d.start)+' a '+stamp(d.until)+' · '+d.hours+' de 720 horas · '+d.missed+' perdidas'));
        table(p,'Carteira|Encerradas|Abertas|Realizado|Flutuante|Custos|DD máx.|Realizado sem IA|DD sem IA|Diferença realizada',
            ['F','E','SELL'].map(key=>{
                const a=d.models[key];
                return [key,a.closed,a.opened,money(a.net),money(a.floating),cash(a.cost),num(a.dd,2)+'%',money(a.control),
                    key==='SELL'?'—':num(a.control_dd,2)+'%',money(a.delta)];
            }));
        p.append(node('p','O controle de F e E remove apenas o limite de valor esperado e recalcula vagas, saldo e lotes. SELL é a carteira técnica de vendas. A diferença realizada pode mudar enquanto houver posições abertas.'));
        for(const key of ['F','E']){
            const a=d.models[key];
            const card=box(key==='F'?'F · XGBoost com filtro de volatilidade':'E · XGBoost original');
            card.append(node('p',a.evaluated+' compras avaliadas · '+a.approved+' aprovadas · '+a.entered+' entradas · '+a.blocked+' vetos também barrados por outras regras · '+a.pending+' pendentes'));
            if(a.evaluated)impact(card,a);
            else card.append(node('p','Aguardando propostas de compra H4. As vendas técnicas não medem o desempenho do XGBoost.'));
        }
        const j=box('Propostas de compra · limite de US$ 0,75');
        table(j,'Hora|Modelo|Valor esperado|Decisão|Resultado da compra|Efeito do veto|Desfecho',
            d.events.map(e=>[stamp(e.at),e.arm,'US$ '+num(e.ev,5),e.approved?'Aprovar':'Vetar',money(e.net),money(e.approved||e.net==null?null:-e.net),e.reason]));
        j.append(node('p','Cada veto é testado isoladamente com os mesmos custos e regras M15. A soma dos efeitos isolados pode diferir da comparação de carteiras. Não some os modelos, pois podem avaliar o mesmo sinal.'));
    }
    function networks(d){
        const p=box('Rede direcional · primeiro voto por intervalo de 5 minutos');
        p.append(node('p','O acerto compara a direção prevista com a próxima vela M5 completa. Valores em percentual e acertos sobre o total avaliado.'));
        const rows=Object.entries(d.models);
        table(p,'Ativo|Votos|Rede|Sinal combinado|Neutros da rede|Empates|Sem desfecho|Último voto',rows.map(([k,a])=>
            [k,a.total,score(a.model),score(a.combined),a.neutral,a.flat,a.missing,a.last?stamp(a.last):'—']));
        p.append(node('p','Sinais neutros e velas sem variação ficam fora da taxa de acerto. O histórico disponível pode ser menor que a janela selecionada.'));
        const paired=box('Rede e técnica nas mesmas oportunidades');
        table(paired,'Ativo|Rede|Técnica|Diferença em pontos percentuais',rows.map(([k,a])=>
            [k,score(a.paired),score(a.tech),a.paired.n?num(a.paired.pct-a.tech.pct):'—']));
        const trend=box('Evolução · janelas fixas de 24 horas');
        table(trend,'Ativo|24 h anteriores|Últimas 24 h|Variação em pontos percentuais',rows.map(([k,a])=>
            [k,score(a.prior),score(a.recent),a.recent.n&&a.prior.n?num(a.recent.pct-a.prior.pct):'—']));
        trend.append(node('p','As previsões são agrupadas por ativo. Os logs não identificam cada versão dos pesos ou quais ordens ocorreriam sem a rede. Não calculamos economia em dólares a partir desses votos.'));
    }
    function render(){
        for(const btn of tabs)btn.setAttribute('aria-pressed',String(tab===btn.dataset.ai));
        get('days').hidden=tab==='btc';
        body.replaceChildren();
        if(!data)return;
        get('warning').hidden=!data.alerts.length;
        get('warning').textContent=data.alerts.join(' · ');
        const d=data[tab];
        get('status').textContent=d?'Última leitura · '+stamp(d.at||d.stamp):'Leitura indisponível';
        if(d)({gold,networks,btc})[tab](d);
        else body.append(node('p','Sem leitura disponível. O painel tentará novamente.'));
    }
    async function poll(force=false){
        if(!token||document.hidden||(!force&&(req||Date.now()-last<50000)))return;
        req?.abort();
        const current=new AbortController();req=current;
        const timeout=setTimeout(()=>current.abort(),10000);
        try{
            const res=await fetch('/ai/monitor?days='+get('days').value,{cache:'no-store',redirect:'error',signal:current.signal,headers:{Authorization:'Bearer '+token}});
            if(req!==current)return;
            if(res.status===401)return signOut('Sessão expirada. Entre novamente.');
            if(res.status===403){close();get('status').textContent='Acesso restrito ao titular';return;}
            if(!res.ok)throw new Error();
            const payload=await res.json();
            if(req!==current)return;
            last=Date.now();
            const hash=JSON.stringify({...payload,now:0});
            data=payload;
            if(fingerprint!==hash){render();fingerprint=hash;}
        }catch{
            if(req===current){
                data=fingerprint=null;
                body.replaceChildren();
                get('status').textContent='Leitura indisponível. Nova tentativa automática.';
            }
        }finally{clearTimeout(timeout);if(req===current)req=null;}
    }
    for(const btn of tabs)btn.addEventListener('click',()=>{tab=btn.dataset.ai;render();});
    get('days').addEventListener('change',()=>{data=fingerprint=null;body.replaceChildren();get('status').textContent='Atualizando…';poll(true);});
    document.addEventListener('visibilitychange',()=>{if(!document.hidden)poll();});
    function close(){
        req?.abort();req=token=data=fingerprint=null;last=0;tab='gold';
        get('days').value='30';get('status').textContent='';get('warning').textContent='';get('warning').hidden=true;
        render();
    }
    return {open(auth){close();token=auth;get('status').textContent='Atualizando…';return poll(true);},close,poll};
};
