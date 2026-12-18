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
    function compareGold(rows){
        const p=box('Ouro · comparação independente das entradas');
        p.append(node('p','Só o candidato pode autorizar ordens de ouro na demo. A referência avalia as mesmas oportunidades em simulação.'));
        if(!rows.length){
            p.append(node('p','Aguardando propostas da fase 2.0 neste período. Os registros anteriores ficam separados abaixo.'));
            return;
        }
        const resolved=rows.filter(r=>r.benchmark?.status==='closed');
        const pending=rows.filter(r=>r.benchmark?.status==='pending').length;
        const models=[['Candidato','score'],['Referência','reference_score']];
        table(p,'Modelo|Aprovações|Com resultado|Ganhos|Perdas|Líquido simulado',models.map(([name,key])=>{
            const trades=resolved.filter(r=>r[key]>0).map(r=>r.benchmark.net);
            return [name,rows.filter(r=>r[key]>0).length,trades.length,trades.filter(x=>x>0).length,
                trades.filter(x=>x<0).length,money(trades.length?trades.reduce((a,b)=>a+b,0):null)];
        }));
        p.append(node('p',count(rows.length,'proposta','propostas')+' · '+
            count(rows.filter(r=>r.allowed!==(r.reference_score>0)).length,'divergência','divergências')+
            ' · '+count(pending,'pendente','pendentes')+' · '+(rows.length-pending-resolved.length)+' sem desfecho confiável.'));
        p.append(node('p','Os dois modelos usam o mesmo lote, spread e stop e alvo fixos por até 60 minutos, sem trailing. Esta estimativa por proposta não compõe o saldo da demo.'));
        table(p,'Proposta|Lado|Candidato (R)|Referência (R)|Se entrasse|Líquido demo',rows.map(r=>[
            stamp(r.at),r.side,num(r.score,4),num(r.reference_score,4),money(r.benchmark?.net),money(r.real)]));
    }
    function night(d){
        const r=d.report, t=r.total, a=box('Demo · fechamento de '+r.day.split('-').reverse().join('/'));
        if(d.stale)a.append(node('p','Relatório atrasado. Os números abaixo são do último processamento disponível.','ai-warn'));
        a.append(node('p','Publicação diária às 07h30 de Manaus · Somente posições fechadas com entrada do robô.'));
        for(const w of d.warnings)a.append(node('p',w,'ai-warn'));
        grid(a,[
          ['Líquido do dia',cash(t.net),t.n+' posições · '+t.wins+' ganhos · '+t.losses+' perdas',color(t.net)],
          ['Drawdown realizado',cash(t.dd),'Maior sequência de perdas · '+t.streak],
          ['Véspera',r.prior.n?cash(r.prior.net):'—',r.prior.n+' posições encerradas',color(r.prior.net)]
        ]);
        a.append(node('p','Ganhos '+cash(t.gains)+' · Perdas '+cash(t.lost)+' · Comissões, swap e taxas já incluídos '+cash(t.fees)+'. O spread está nos preços de execução.'));
        if(r.losses.length){
            const worst=r.losses[0];
            a.append(node('p','Maior perda em '+worst.symbol+' de '+cash(worst.net)+' ('+num(100*worst.net/t.lost)+'% das perdas). As demais posições somaram '+cash(t.net-worst.net)+'.'));
        }
        const todo=box('O que revisar');
        const list=node('ul');
        for(const hint of r.hints)list.append(node('li',hint));
        todo.append(list);
        const b=box('Estratégias da demo · por versão');
        table(b,'Ativo|Modelo|Posições|Ganhos / perdas|Líquido|Drawdown|Véspera|5 anteriores|5 recentes|Sinal',r.models.map(m=>[
          m.symbol,m.model,m.n,m.wins+' / '+m.losses,money(m.net),cash(m.dd),money(m.prev),money(m.earlier),money(m.recent),
          m.weak?node('span','Deterioração','ql-neg'):m.recent==null?'Sem amostra':'Sem virada negativa'
        ]));
        details(b,'Como ler a comparação','O alerta aparece quando as últimas cinco posições da mesma versão fecham em prejuízo após cinco com soma positiva ou zero. Os blocos podem incluir dias anteriores. É uma triagem. O drawdown mede a maior queda do saldo realizado no dia, sem posições abertas.');
        const c=box('Perdas · avanço a favor antes do fechamento');
        c.append(node('p',r.measured+' de '+t.losses+' perdas com dados suficientes.'+(r.measured?' Em '+r.returned+' delas, o preço avançou pelo menos 0,5R antes da perda.':'')));
        if(t.losses)table(c,'Fechamento|Ativo|Lado|Modelo|Minutos|Líquido|Avanço M5',r.losses.map(x=>[
          stamp(x.end),x.symbol,x.side||'—',x.model,num(x.seconds/60),money(x.net),x.mfe==null?'Sem dados':num(x.mfe,3)+'R'
        ]));
        details(c,'Limites da estimativa','1R é a distância entre entrada e stop inicial. Usamos somente velas M5 inteiras dentro da posição e estimamos o spread nas vendas. Sem stop ou com lacunas, o avanço fica sem dados. Movimentos curtos podem ficar de fora. Isso não comprova que a perda era evitável.');
        const part=box('Parcial da demo até '+stamp(d.audit_at));
        part.append(node('p',d.today.n+' posições fechadas desde a meia-noite · '+cash(d.today.net)+' líquidos · Foto do momento da auditoria, separada do dia fechado.'));
        const lab=box('Pesquisa noturna · simulações');
        lab.append(node('p','Contagem de testes e decisão do Strategy Killer sobre as finalistas. Os resultados ficam fora do saldo da demo.'));
        table(lab,'Laboratório|Atualização|Testes|Aprovadas|Em observação|Reprovadas',d.labs.map(x=>[x.name,stamp(x.at),x.trials,x.passed,x.watch,x.failed]));
    }
    function head(d){
        const p=box('Head Trader · Deriv Demo');
        if(d.stale)p.append(node('p','Leitura atrasada. Aguarde a atualização do motor antes de interpretar o risco.','ai-warn'));
        const mode=r=>r.grade==='fail'?'Reprovada':r.weak?'Restritivo':r.n==null?'Indisponível':r.n<5?'Amostra pequena':'Normal';
        const side=s=>({BUY:'Compra',SELL:'Venda',FLAT:'Fora',NEUTRAL:'Neutro'})[s]||'—';
        const group=g=>({forex:'Forex',gold:'Ouro',btc:'BTC'})[g]||'—';
        grid(p,[
            ['Ativos acompanhados',d.rows.length,'Histórico da versão em uso · até 30 dias'],
            ['Modo restritivo',d.stale?'—':d.rows.filter(r=>r.weak&&!r.expired).length,'Exige 6 pontos e usa até 75% do teto'],
            ['Vetos registrados',d.events.filter(r=>!r.allowed).length+' de '+d.events.length,'Últimas 60 propostas avaliadas']
        ]);
        p.append(node('p','O modelo propõe a direção. O Head Trader confere a leitura do Bull vs Bear, o histórico e o risco até o stop. Uma decisão favorável ainda depende do Risk Wall e do MT5.'));
        table(p,'Ativo|Sinal|Bull vs Bear|Histórico|Risco livre¹|Motivo|Origem do sinal',d.rows.map(r=>[
            r.symbol,r.expired?'—':side(r.side),r.expired?'—':side(r.debate),mode(r),cash(r.expired?null:r.available),
            r.expired?'Aguardando novo ciclo':r.reason,r.expired?'—':r.source||'—'
        ]));
        const b=box('Risco por grupo e desempenho por versão');
        table(b,'Ativo|Grupo|Teto do grupo|Em uso|Fração do teto|Mínimo|Fechadas|Líquido|Versão|Histórico atualizado',d.rows.map(r=>[
            r.symbol,group(r.group),cash(r.expired?null:r.budget),cash(r.expired?null:r.used),r.share==null?'—':num(r.share*100,0)+'%',
            r.minimum==null?'—':r.minimum+'/10',r.n??'—',money(r.n?r.net:null),r.model||'—',r.history_at?stamp(r.history_at):'—'
        ]));
        b.append(node('p','¹ Risco livre estimado até o stop, após o ajuste do histórico. Os pares de Forex compartilham o mesmo orçamento. Não some os valores. O motor refaz a conta para cada proposta e verifica exposição ao dólar e pausas por perdas.'));
        details(b,'Como o histórico afeta as entradas','Saldo negativo com pelo menos 5 fechamentos ou virada para prejuízo entre dois grupos de 5 operações exige 6 pontos em vez de 5 e limita o risco a 75% do teto do grupo. Amostra menor mantém os limites originais. Versão reprovada, não identificada ou sem histórico atualizado bloqueia entradas. As regras não aumentam o lote nem afetam saídas.');
        const events=box('Decisões e retorno do MT5');
        if(!d.events.length)events.append(node('p','Ainda não chegou nenhuma proposta ao Head Trader. Sinais neutros e vetos anteriores do modelo não contam como ordens.'));
        else table(events,'Hora|Ativo|Proposta|Bull vs Bear|Decisão|Risco|Livre¹|Retorno|Motivo|Versão',d.events.map(r=>[
            stamp(r.at),r.symbol,side(r.proposed),side(r.debate),r.allowed?'Autorizada':'Vetada',cash(r.risk),cash(r.available),r.outcome,r.reason,r.model||'—'
        ]));
    }
    function debate(d){
        const p=box('Bull vs Bear · Deriv Demo');
        const sides={BUY:'Compra',SELL:'Venda',FLAT:'Ficar fora'};
        const tone=s=>s==='BUY'?'ql-pos':s==='SELL'?'ql-neg':'ai-warn';
        const verdict=s=>node('strong',sides[s],tone(s));
        const rating=v=>v.score==null?'—':v.score+'/10';
        const latest=d.rows.filter(r=>!r.expired);
        const votes=s=>latest.filter(r=>r.choice===s).length;
        if(d.stale||latest.length<d.rows.length)p.append(node('p','Leituras vencidas são retiradas da contagem até a próxima análise do motor.','ai-warn'));
        grid(p,[
            ['Compra',votes('BUY'),'Leituras desta vela','ql-pos'],
            ['Venda',votes('SELL'),'Leituras desta vela','ql-neg'],
            ['Ficar fora',votes('FLAT'),'Sem direção autorizada','ai-warn']
        ]);
        p.append(node('p','O filtro confere propostas da estratégia original. Uma leitura favorável não abre uma ordem. O Risk Wall e os limites do motor continuam valendo.'));
        table(p,'Ativo|Leitura|Compra|Venda|Spread / ATR|Motivo|Hora',d.rows.map(r=>[
            r.symbol,r.expired?'Aguardando atualização':verdict(r.choice),rating(r.buy),rating(r.sell),
            r.ratio==null?'—':num(r.ratio*100)+'%',r.reason,stamp(r.at)
        ]));
        details(p,'Quando o filtro veta uma entrada','Cada lado pontua de forma independente com as mesmas velas fechadas. Exigimos pelo menos 5 pontos, vantagem de 2 ou mais e menos de 4 pontos no lado oposto. Spread acima de 30% do ATR, cotação inválida ou histórico insuficiente também impedem a entrada. Pontos não são probabilidades.');
        const facts=box('Evidências da última leitura');
        const list=v=>v.score==null?'Sem leitura':v.facts.join(' · ')||'Nenhuma';
        table(facts,'Ativo|A favor da compra|A favor da venda',d.rows.map(r=>[r.symbol,list(r.buy),list(r.sell)]));
        const checks=box('Propostas do bot · últimas 60 avaliações');
        const veto=d.checks.filter(r=>!r.allowed).length;
        checks.append(node('p',veto+' vetos em '+d.checks.length+' avaliações registradas. Aprovação pelo filtro não confirma execução no MT5.'));
        table(checks,'Hora|Ativo|Proposta|Leitura|Compra|Venda|Filtro|Motivo',d.checks.map(r=>[
            stamp(r.at),r.symbol,sides[r.proposed],verdict(r.choice),rating(r.buy),rating(r.sell),
            r.allowed?'Aprovada':'Vetada',r.reason
        ]));
    }
    let alphaSymbol='',alphaFrame='';
    function alpha(d){
        const p=box('Alpha Hunter · pesquisa por ativo');
        if(d.stale)p.append(node('p','Leitura atrasada. Vereditos suspensos.','ai-warn'));
        if(d.errors.length)p.append(node('p','Dados indisponíveis · '+d.errors.join(', ')+'. Estes ativos foram excluídos desta rodada.','ai-warn'));
        const all=d.assets.flatMap(a=>a.rows);
        grid(p,[
          ['Variações testadas',d.assets.reduce((n,a)=>n+a.trials.length,0),d.assets.length+' ativos · M5, M15 e H1'],
          ['Finalistas',all.length,d.stale?'Aguardando atualização':all.filter(r=>r.status==='watch').length+' em observação'],
          ['Aprovadas',d.stale?'—':all.filter(r=>r.status==='pass').length,'Simulação · sem envio de ordens']
        ]);
        p.append(node('p','Pesquisa diária às 02h21 de Manaus · dados até '+stamp(d.cut)+'. Cada variação é independente. Não some os resultados.'));
        details(p,'Como procuramos sinais','Tendência exige impulso na direção da média. Liquidez procura uma máxima ou mínima rompida e rejeitada pelo preço, sem leitura do livro de ordens. Volatilidade procura expansão após compressão. Janelas de 8 e 16 velas e alvos de 1,5R e 2R, em ambas as direções.');
        details(p,'Seleção e validação','Usamos 70% do histórico para selecionar por lucro menos drawdown, com pelo menos 20 posições em cada variante elegível. A reserva de 30% e as operações posteriores à seleção ficam separadas. O Strategy Killer testa custos dobrados, dependência do melhor ganho, estabilidade e Sharpe ajustado (DSR mínimo de 95%). Para aprovação também exigimos reserva positiva com pelo menos 20 operações, ao menos metade do lucro por vela da seleção e 10 operações novas com saldo positivo.');
        details(p,'Execução simulada','Sinal em vela fechada e entrada na abertura seguinte. Lote de 0,01, stop de 1,5 ATR da temporalidade escolhida, execução em M5 por até uma hora. O stop tem prioridade em velas ambíguas. Mesmos custos da Factory com spread e derrapagem estimados, sem comissão ou swap.');
        if(!d.assets.length)return;
        if(!d.assets.some(a=>a.symbol===alphaSymbol))alphaSymbol=d.assets[0].symbol;
        const controls=node('div',undefined,'ql-line ai-menu');
        const results=node('div');
        body.append(controls,results);
        function buttons(label,entries,current,choose){
            const group=node('div',undefined,'ql-tabs');
            group.setAttribute('role','group');group.setAttribute('aria-label',label);
            for(const [key,title] of entries){
                const btn=node('button',title);btn.type='button';
                btn.setAttribute('aria-pressed',String(key===current));
                btn.onclick=()=>{
                    for(const e of group.children)e.setAttribute('aria-pressed',String(e===btn));
                    choose(key);draw();
                };
                group.append(btn);
            }
            controls.append(group);
        }
        function draw(){
            results.replaceChildren();
            const a=d.assets.find(a=>a.symbol===alphaSymbol);
            const matches=r=>!alphaFrame||r.frame===alphaFrame;
            const rows=a.rows.filter(matches).sort((x,y)=>y.net-x.net);
            const trials=a.trials.filter(matches);
            const panel=node('section',undefined,'ai-box');
            results.append(panel);
            panel.append(node('h3',a.symbol+' · '+(alphaFrame||'Todas as temporalidades')),
                node('p','Seleção desde '+stamp(a.first)+' · reserva desde '+stamp(a.split)+' · acompanhamento desde '+stamp(a.since)+' · última vela encerrada em '+stamp(a.through)));
            const labels={watch:'Em observação',fail:'Reprovada',pass:'Aprovada',stale:'Desatualizada'};
            table(panel,'Candidata|Strategy Killer|Líquido¹|Drawdown|Custos|Fechadas|Seleção|Reserva|Novas|Líquido novo|Custo 2×|Sem maior ganho|DSR|Motivo',rows.map(r=>[
                r.model,node('strong',labels[r.status],r.status==='fail'?'ql-neg':r.status==='pass'?'ql-pos':''),
                money(r.n?r.net:null),cash(r.dd),cash(r.cost),r.n,money(r.train),money(r.held?r.reserved:null),r.new_n,
                money(r.new_n?r.new_net:null),money(r.stress),money(r.without),r.dsr==null?'—':num(r.dsr*100)+'%',r.reasons.join(' · ')||'—'
            ]));
            panel.append(node('p','¹ Reserva e operações novas, com custos descontados. Drawdown calculado pelos fechamentos em dólares.'));
            const fold=node('details');
            fold.append(node('summary','Ver as '+trials.length+' variações testadas'));
            panel.append(fold);
            table(fold,'Variação|Finalista|Fechadas|Líquido seleção|Custos|Drawdown|Novas|Líquido novo',trials.map(r=>[
              r.model,r.selected?'Sim':'—',r.n,money(r.n?r.net:null),cash(r.cost),cash(r.dd),r.fresh_n,money(r.fresh_n?r.fresh_net:null)
            ]));
        }
        buttons('Ativo',d.assets.map(a=>[a.symbol,a.symbol]),alphaSymbol,key=>{alphaSymbol=key;});
        buttons('Temporalidade',[['','Todas'],['M5','M5'],['M15','M15'],['H1','H1']],alphaFrame,key=>{alphaFrame=key;});
        draw();
    }
    function factory(d){
        const all=d.assets.flatMap(a=>a.rows);
        const p=box('Backtest Factory · laboratório M5');
        if(d.stale)p.append(node('p','Rodada atrasada. Vereditos suspensos até a atualização.','ai-warn'));
        if(d.errors.length)p.append(node('p','Falha na rodada · '+d.errors.join(', ')+'. Os resultados destes ativos foram omitidos.','ai-warn'));
        grid(p,[
            ['Variações testadas',d.assets.reduce((n,a)=>n+a.trials.length,0),d.assets.length+' ativos · 0,01 lote'],
            ['Finalistas',all.length,'Uma por família e direção, se elegível'],
            ['Aprovadas pelo Strategy Killer',d.stale?'—':all.filter(r=>r.status==='pass').length,'Simulações sem envio de ordens']
        ]);
        p.append(node('p','Rotina diária às 02h04 de Manaus · dados até '+stamp(d.cut)+' · apenas dias UTC concluídos. Cada ativo usa 18 mil velas fechadas. Não some os resultados das variantes.'));
        details(p,'Como as candidatas são avaliadas','A seleção usa os primeiros 70% e prioriza líquido menos drawdown, com pelo menos 20 operações. Os parâmetros ficam fixos por no mínimo 30 dias. A reserva final de 30% e os novos dias são avaliados à parte. O Strategy Killer exige lucro sob custos dobrados, lucro sem o maior ganho, DSR da seleção de pelo menos 95%, pelo menos 10 operações novas com saldo positivo e estabilidade recente. A reserva deve ter 20 operações e manter ao menos metade do lucro por vela da seleção.');
        details(p,'Premissas e custos','Compra ou venda na próxima abertura, stop de 1,5 ATR e alvo de 1,5R ou 2R. Saída em até 12 velas, stop primeiro se houver ambiguidade. Spread histórico aproximado e derrapagem por execução de 3 pontos no Forex, 2 no ouro e 1.000 no BTC. Sem comissão ou swap modelados. Entradas das 02h às 19h UTC. O drawdown usa os fechamentos em dólares. O DSR compara as variações da seleção de cada ativo.');
        for(const a of d.assets){
            const panel=box(a.symbol+' · '+a.rows.length+' finalistas');
            panel.append(node('p','Seleção desde '+stamp(a.first)+' · reserva desde '+stamp(a.split)+' · acompanhamento desde '+stamp(a.since)+' · última vela encerrada em '+stamp(a.through)));
            const labels={watch:'Em observação',fail:'Reprovada',pass:'Aprovada',stale:'Desatualizada'};
            const sorted=[...a.rows].sort((x,y)=>y.net-x.net);
            table(panel,'Estratégia|Veredito|Líquido¹|Drawdown|Custos|Fechadas|Seleção|Reserva|Novas|Líquido novo|Custo 2×|Sem maior ganho|DSR|Motivo',sorted.map(r=>[
                r.model,node('strong',labels[r.status],r.status==='pass'?'ql-pos':r.status==='fail'?'ql-neg':''),
                money(r.n?r.net:null),cash(r.dd),cash(r.cost),r.n,money(r.train),money(r.held?r.reserved:null),r.new_n,
                money(r.new_n?r.new_net:null),money(r.stress),money(r.without),r.dsr==null?'—':num(r.dsr*100)+'%',r.reasons.join(' · ')||'—'
            ]));
            panel.append(node('p','¹ Líquido da reserva e das operações novas, já descontados os custos estimados. O número após o nome é a janela de cálculo em velas.'));
            const fold=node('details');
            fold.append(node('summary','Abrir as '+a.trials.length+' variações da seleção e seus resultados novos'));
            panel.append(fold);
            table(fold,'Estratégia|Finalista|Fechadas|Líquido seleção|Custos|Drawdown|Novas|Líquido novo',a.trials.map(r=>[
                r.model,r.selected?'Sim':'—',r.n,money(r.n?r.net:null),cash(r.cost),cash(r.dd),r.fresh_n,money(r.fresh_n?r.fresh_net:null)
            ]));
        }
    }
    function killer(d){
        const rows=d.rows, losers=rows.filter(r=>r.net<0), active=rows.filter(r=>r.n);
        const p=box('Strategy Killer · Deriv Demo');
        if(d.stale)p.append(node('p','Leitura atrasada. Classificações suspensas até a próxima atualização.','ai-warn'));
        if(d.pending)p.append(node('p','Conciliação em andamento · '+d.pending+' posições pendentes. Resultado parcial.','ai-warn'));
        grid(p,[
            ['Líquido do bot',d.count?cash(d.total):'—',count(d.count,'posição fechada','posições fechadas'),color(d.total)],
            ['Em prejuízo',losers.length+' de '+active.length,'Estratégias e históricos com fechamentos',losers.length?'ql-neg':''],
            ['Maior perda acumulada',losers.length?cash(losers[0].net):'—',losers.length?losers[0].symbol+' · '+losers[0].model:'Nenhuma linha negativa',losers.length?'ql-neg':''],
            ['Reprovadas',d.stale||d.pending?'—':rows.filter(r=>r.status==='fail').length,'A avaliação não interrompe ordens']
        ]);
        p.append(node('p',(d.first?'Primeiro fechamento recuperado · '+stamp(d.first)+'. ':'')+
            'A janela selecionada pode ter cobertura parcial. Posições abertas e entradas manuais ficam de fora. Históricos sem versão não recebem aprovação ou reprovação.'));
        const name=r=>r.symbol+' · '+r.model;
        const labels={watch:'Em observação',pass:'Aprovada',fail:'Reprovada',stale:'Desatualizada'};
        const verdict=r=>node('strong',labels[r.status],r.status==='fail'?'ql-neg':r.status==='pass'?'ql-pos':'');
        table(p,'Ativo e versão|Líquido|Avaliação|Motivo|Fechadas|Ganhos / perdas|Acerto|Fator de lucro|Drawdown',rows.map(r=>[
            name(r),money(r.n?r.net:null),verdict(r),r.reasons.join(' · ')||(d.pending?'Conciliando':'—'),r.n,
            r.wins+' / '+r.losses,r.n?num(100*r.wins/r.n)+'%':'—',r.pf==null?'—':num(r.pf,2),r.n?cash(r.dd):'—'
        ]));
        details(p,'Como ler a tabela','Cada posição conta uma vez após a saída integral. O líquido inclui comissão, taxas e swap. O spread já está nos preços do MT5. O fator de lucro divide a soma dos ganhos líquidos pelo valor absoluto das perdas. Drawdown mede a maior queda do resultado acumulado em dólares entre fechamentos. Uma linha sem versão pode reunir modelos antigos.');
        const tests=box('Consistência e risco de perda');
        tests.append(node('p','Validação com entradas desde '+stamp(d.since)+' · '+d.days+' dias completos · '+d.trials+' séries no cálculo de Sharpe ajustado (DSR).'));
        table(tests,'Ativo e versão|5 anteriores|Últimas 5|Perdas seguidas atual / máx.|Taxas e swap|Custo 2× estimado¹|Sem maior ganho|Novas|Líquido novo|DSR',active.map(r=>[
            name(r),money(r.prior),money(r.recent),r.streak+' / '+r.worst,money(r.fees),money(r.stress),money(r.without),r.new_n,
            money(r.new_n?r.new_net:null),r.dsr==null?'—':num(100*r.dsr)+'%'
        ]));
        tests.append(node('p','¹ Líquido com mais um spread de entrada estimado e repetição dos débitos de comissão, taxas e swap. Traço indica dados insuficientes. As duas colunas de 5 mostram a soma de cada grupo de fechamentos.'));
        details(tests,'Critérios de avaliação','Com versão conhecida e ao menos 20 posições, reprovamos se o líquido for zero ou negativo, inclusive sob estresse ou sem o maior ganho. Também reprovamos se 10 ou mais novas entradas fechadas tiverem saldo não positivo no conjunto. Para aprovar exigimos todos os testes positivos, DSR de pelo menos 95% e ausência de virada negativa entre os dois últimos grupos de cinco. Os demais casos ficam em observação. O DSR é exploratório e compara apenas as séries visíveis com 14 dias completos de acompanhamento ou mais e variação diária. Não cobre todos os testes do laboratório.');
        if(data.btc?.models){
            const lab=box('BTC · QuantLab em simulação');
            lab.append(node('p','Estudo separado desde '+stamp(data.btc.start)+' · leitura de '+stamp(data.btc.stamp)+'. Período próprio, fora dos totais da demo.'));
            table(lab,'Variante|Fechadas|Líquido|Drawdown|Resultado',Object.entries(data.btc.models).map(([key,a])=>[
                key,a.closed,money(a.closed?a.net:null),num(a.dd,2)+'%',!a.closed?'Sem fechamentos':a.net<0?'Prejuízo':a.net>0?'Lucro':'Neutro'
            ]));
        }
    }
    function gold(d){
        compareGold(d.rows.filter(r=>r.paired));
        if(!Object.keys(d.models).length)box('XAUUSD · Automatic Gold').append(node('p','Nenhuma proposta avaliada pelo XGBoost no período.'));
        const explain={pending:'Aguardando velas',ambiguous:'Ordem dos preços incerta',gap:'Lacuna M1',invalid:'Dados inválidos',rollover:'Virada de swap'};
        for(const [version,a] of Object.entries(d.models)){
            const p=box('XAUUSD · XGBoost de entrada · '+version);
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
            table(audit,'Hora da proposta|Lado|Previsão em R|Decisão de|Entrada|Líquido demo|Sem intervenção¹|Efeito estimado|Referência',
                rows.map(r=>{
                    const alt=r.trial||r.hold;
                    const diff=alt?.status==='closed'?(r.allowed?r.real:0)-alt.net:null;
                    return [stamp(r.at),r.side,num(r.score,4),r.source||'—',!r.allowed?'Vetada':r.filled?'Executada':'Aprovada sem execução',
                        money(r.real),money(alt?.net),money(diff),alt?alt.reason||explain[alt.status]:'—'];
                }));
            audit.append(node('p','¹ Nas recusas, simula a entrada. Nas saídas antecipadas, simula manter a posição. R representa o risco inicial.'));
            table(audit,'Hora da revisão|Previsão em R|Indicação|Referência simulada|Fechamento confirmado|Resultado demo',
                rows.filter(r=>r.review).map(r=>[stamp(r.review.at),num(r.review.score,4),r.review.score>0?'Sair':'Manter',
                    r.review.reference_score==null?'—':r.review.reference_score>0?'Sair':'Manter',r.confirmed?'Sim':'Não',money(r.real)]));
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
    let horizon='30',asset='',cause='';
    function vetos(d){
        const p=box('Operações bloqueadas · simulação');
        p.append(node('p','Se as propostas vetadas tivessem entrado no minuto seguinte, qual seria o resultado? Ganhos perdidos e perdas evitadas são estimativas em US$. Não entram no saldo da demo.'));
        if(d.stale||d.errors.length)p.append(node('p',d.stale?'Coleta atrasada. Confira o horário da última leitura.':'Velas indisponíveis em '+d.errors.join(', '),'ql-neg'));
        const controls=node('div',undefined,'ql-line');
        p.append(controls);
        function select(title,options,value,onchange){
            const label=node('label',title+' ');
            const field=node('select');
            field.setAttribute('aria-label',title);
            field.style.maxWidth='100%';
            label.style.maxWidth='100%';
            for(const [k,v] of options){
                const op=node('option',v);op.value=k;field.append(op);
            }
            field.value=value;
            field.onchange=()=>{onchange(field.value);render();};
            label.append(field);controls.append(label);
        }
        const options=(key,label)=>[['',label],...Array.from(new Set(d.rows.map(r=>r[key]))).sort().map(v=>[v,v])];
        const symbols=options('symbol','Todos'),reasons=options('reason','Todos');
        if(!symbols.some(([k])=>k===asset))asset='';
        if(!reasons.some(([k])=>k===cause))cause='';
        select('Prazo',[['15','15 min'],['30','30 min'],['60','60 min']],horizon,v=>horizon=v);
        select('Ativo vetado',symbols,asset,v=>asset=v);
        select('Motivo do veto',reasons,cause,v=>cause=v);
        const rows=d.rows.filter(r=>(!asset||asset===r.symbol)&&(!cause||cause===r.reason));
        function calc(items){
            const vals=items.map(r=>r.values[horizon]),done=vals.filter(Number.isFinite);
            const loss=done.filter(n=>n<0),win=done.filter(n=>n>0);
            const sum=a=>a.reduce((s,x)=>s+x,0);
            return {n:done.length,l:loss.length,w:win.length,saved:-sum(loss),lost:sum(win),
                net:-sum(done),pending:vals.filter(v=>v===undefined).length,missing:vals.filter(v=>v===null).length};
        }
        const a=calc(rows);
        grid(p,[
            ['Propostas avaliadas',a.n+' / '+rows.length,a.pending+' aguardando · '+a.missing+' sem dados'],
            ['Perdas evitadas',a.n?cash(a.saved):'—',count(a.l,'perda','perdas'),'ql-pos'],
            ['Ganhos perdidos',a.n?cash(a.lost):'—',count(a.w,'ganho','ganhos'),'ql-neg'],
            ['Efeito líquido dos vetos',a.n?cash(a.net):'—','Perdas evitadas menos ganhos perdidos',color(a.net)]
        ]);
        const groups=box('Resultado por ativo e motivo');
        const buckets=new Map();
        for(const r of rows){
            const k=r.symbol+' · '+r.reason;
            if(!buckets.has(k))buckets.set(k,[]);
            buckets.get(k).push(r);
        }
        table(groups,'Ativo · motivo|Avaliadas|Perdas evitadas|Ganhos perdidos|Efeito dos vetos',
            [...buckets].map(([k,items])=>{
                const v=calc(items);
                return [k,v.n+' / '+items.length,v.n?cash(v.saved):'—',v.n?cash(v.lost):'—',v.n?money(v.net):'—'];
            }));
        const hist=box('Histórico · mais recentes primeiro');
        table(hist,'Hora|Ativo|Lado|Resultado se entrasse|Efeito do veto|Motivo|Modelo|Lote|SL inicial|TP inicial',
            rows.slice(0,200).map(r=>{
                const v=r.values[horizon];
                return [stamp(r.at),r.symbol,r.side,Number.isFinite(v)?cash(v):v===null?'Sem dados':'Aguardando',
                    Number.isFinite(v)?money(-v):'—',r.reason,r.model,r.lot??'—',r.sl??'—',r.tp??'—'];
            }));
        if(rows.length>200)hist.append(node('p','Exibindo as 200 mais recentes. Os totais incluem todas as propostas filtradas.'));
        hist.append(node('p','Inclui propostas barradas pelo Head Trader, Bull vs Bear ou Risk Wall na pré-validação. Sinais neutros e descartes anteriores não entram. Cada simulação usa velas M1, spread anterior, deslizamento estimado de um ponto e SL e TP iniciais fixos. Em empate, o stop vem primeiro. Não há trailing, swap ou comissão separada. Propostas podem se sobrepor. A cobertura começa nos registros disponíveis em 17/12/2026.'));
    }
    function render(){
        for(const btn of tabs)btn.setAttribute('aria-pressed',String(tab===btn.dataset.ai));
        const nightly=tab==='factory'||tab==='alpha'||tab==='night';
        get('days').hidden=tab==='btc'||tab==='debate'||tab==='head'||nightly;
        get('note').textContent=nightly?'Horário de Manaus · Pesquisa noturna · Somente leitura':'Horário de Manaus · Avaliações a cada 5 minutos · Somente leitura';
        body.replaceChildren();
        if(!data)return;
        get('warning').hidden=!data.alerts.length;
        get('warning').textContent=data.alerts.join(' · ');
        const d=data[tab];
        get('status').textContent=d?'Última leitura · '+stamp(d.at||d.stamp):'Leitura indisponível';
        if(d)({gold,networks,btc,killer,factory,alpha,debate,head,vetos,night})[tab](d);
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
        req?.abort();req=token=data=fingerprint=null;last=0;tab='gold';alphaSymbol=alphaFrame=asset=cause='';horizon='30';
        get('days').value='30';get('status').textContent='';get('warning').textContent='';get('warning').hidden=true;
        render();
    }
    return {open(auth){close();token=auth;get('status').textContent='Atualizando…';return poll(true);},close,poll};
};
