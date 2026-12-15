globalThis.createCapital = function(signOut) {
    const el=id=>document.getElementById('rc-'+id);
    const date=new Intl.DateTimeFormat('pt-BR',{timeStyle:'medium',timeZone:'America/Manaus'});
    const money=new Intl.NumberFormat('pt-BR',{style:'currency',currency:'USD'});
    const cash=c=>c===null?'Indeterminado':money.format(c/100);
    const sign=c=>c>0?'ql-pos':c<0?'ql-neg':'';
    const node=(tag,text,cls)=>{
        const n=document.createElement(tag);
        if(text!==undefined) n.textContent=text;
        if(cls) n.className=cls;
        return n;
    };
    function fact(name,val,cls) {
        const item=node('div');
        item.append(node('small',name),node('strong',val,cls));
        return item;
    }
    let auth,request,query='',dirty=false;
    function render(d) {
        el('status').textContent=(d.execution?'Execução demo habilitada':'Execução demo desativada')+' · '+date.format(d.at*1000)+' Manaus';
        el('alert').hidden=!d.issues.length;
        el('alert').textContent=d.issues.join(' ');
        el('facts').replaceChildren(fact('Saldo',cash(d.balance)),fact('Patrimônio',cash(d.equity)),
            fact('Resultado diário líquido',cash(d.pnl),sign(d.pnl)),fact('Margem livre',cash(d.free)));
        el('limit').textContent=d.limit_pct+'% · '+cash(d.limit);
        const parts=[['Perda do dia',Math.max(0,-d.pnl),'#f5868b'],['Até os stops',d.risk,'#f5b552'],
            ['Reserva',d.buffer,'#9584f4'],['Disponível',d.budget,'#36cfb0']];
        el('bar').replaceChildren();
        el('parts').replaceChildren();
        let room=d.limit;
        for(const [label,n,color] of parts) {
            const segment=node('span');
            segment.style.background=color;
            segment.style.width=(100*Math.min(n||0,room)/Math.max(1,d.limit))+'%';
            room=Math.max(0,room-(n||0));
            el('bar').append(segment);
            const key=node('span',label+' '+cash(n));
            key.style.setProperty('--dot',color);
            el('parts').append(key);
        }
        el('available').replaceChildren(node('small','Verba de risco antes das novas entradas'),node('strong',cash(d.budget)));
        el('base').textContent='Base do dia '+cash(d.reference)+' · Realizado '+cash(d.realized)+' · Flutuante '+cash(d.floating);
        el('usage').replaceChildren();
        for(const [key,v] of [['Exposição bruta',cash(d.gross)],['Margem utilizada',cash(d.margin)],
            ['Posições abertas',d.positions.length+' / '+d.total_slots],['Vagas livres',d.slots],
            ['Ordens pendentes',d.pending],['Risco adicional até os stops',cash(d.risk)]]) {
            el('usage').append(node('dt',key),node('dd',v));
        }
        el('positions').replaceChildren();
        if(!d.positions.length) el('positions').append(node('p','Nenhuma posição aberta nesta leitura.'));
        else {
            const wrap=node('div',undefined,'rc-wrap');
            const table=node('table');
            const head=table.createTHead().insertRow();
            for(const t of ['Ativo','Origem','Lado','Lotes','Stop','Flutuante','Exposição','Risco']) head.append(node('th',t));
            const body=table.createTBody();
            for(const p of d.positions) {
                const tr=body.insertRow();
                for(const v of [p.symbol,p.bot?'Oracle':'Externa',p.side===0?'BUY':'SELL',p.qty,p.stop||'—',cash(p.floating),cash(p.gross),p.issue||cash(p.risk)]) tr.append(node('td',v));
            }
            wrap.append(table);
            el('positions').append(wrap);
        }
        if(!dirty) {
            el('buffer').value=(d.buffer/100).toFixed(2);
            el('rows').replaceChildren(...d.rows.map(r=>{
                const tr=node('tr');
                const label=node('td',r.symbol);
                label.append(node('small',r.group+(r.gold_left===null?'':' · limite restante '+cash(r.gold_left))));
                const count=node('input');
                Object.assign(count,{type:'number',required:true,min:0,max:50,step:1,value:r.count,name:'n.'+r.symbol});
                count.setAttribute('aria-label','Novas entradas em '+r.symbol);
                const td=node('td');td.append(count);
                const nominal=node('td',cash(r.unit));
                nominal.append(node('small',r.rate.toLocaleString('pt-BR')+'% por entrada'));
                tr.append(label,node('td',r.open),td,nominal,node('td',cash(r.per_entry)),node('td',cash(r.assigned)));
                return tr;
            }));
        }
        el('plan').hidden=dirty;
        el('plan').replaceChildren(fact('Risco solicitado',cash(d.requested)),
            fact('Risco distribuído',cash(d.allocated)),fact('Saldo do orçamento',cash(d.remaining)));
        const cut=d.requested-d.allocated;
        el('explain').dataset.warn=String(dirty||cut>0||!!d.issues.length);
        el('explain').textContent=dirty?'Alterações pendentes. Simule para recalcular os tetos.':
            d.issues.length?'Distribuição suspensa. Confira os avisos no topo da tela.':
            cut>0?'Redução simulada de '+cash(cut)+' para respeitar os limites.':'Cenário dentro do orçamento simulado.';
        el('paper').replaceChildren(...(d.paper?['F','SELL','E'].map(k=>{
            const a=d.paper[k];
            const box=fact(k+' · Patrimônio M15',cash(a.equity));
            box.append(node('small',a.opened+' abertas · risco inicial '+cash(a.risk)));
            return box;
        }):[node('p','Leitura do QuantLab indisponível.')]));
        el('view').hidden=false;
    }
    function close() {
        request?.abort();
        request=auth=null;
        query='';dirty=false;
        el('alert').hidden=el('view').hidden=true;
        el('buffer').value='0';
        for(const id of ['status','alert','rows','plan','facts','parts','usage','positions','available','base','limit','bar','paper','explain']) el(id).replaceChildren();
    }
    async function poll(force=false) {
        if(!auth||document.hidden||(!force&&request))return;
        request?.abort();
        const active=new AbortController();
        request=active;
        const timer=setTimeout(()=>active.abort(),10000);
        try {
            const res=await fetch('/risk/capital'+query,{cache:'no-store',redirect:'error',
                signal:active.signal,headers:{Authorization:'Bearer '+auth}});
            if(request!==active)return;
            if(res.status===401)return signOut('Sessão expirada. Entre novamente.');
            if(res.status===403){close();el('status').textContent='Acesso restrito ao titular';return;}
            if(!res.ok)throw new Error();
            const data=await res.json();
            if(request===active)render(data);
        } catch {
            if(request===active){
                el('view').hidden=el('alert').hidden=true;
                el('status').textContent='Leitura indisponível ou vencida. Nova tentativa em 15 segundos.';
                query='';dirty=false;
            }
        } finally {
            clearTimeout(timer);
            if(request===active)request=null;
        }
    }
    el('form').addEventListener('input',()=>{
        dirty=true;
        el('plan').hidden=true;
        for(const tr of el('rows').rows) {
            tr.cells[4].textContent=tr.cells[5].textContent='—';
        }
        el('explain').textContent='Simule para recalcular os tetos.';
    });
    el('form').addEventListener('submit',e=>{
        e.preventDefault();
        const params=new URLSearchParams(new FormData(el('form')));
        params.set('buffer',String(Math.round(Number(el('buffer').value)*100)));
        query='?'+params;
        dirty=false;
        poll(true);
    });
    el('reset').addEventListener('click',()=>{dirty=false;query='';poll(true);});
    document.addEventListener('visibilitychange',()=>{if(!document.hidden)poll();});
    return {open(token){close();auth=token;el('status').textContent='Atualizando…';return poll();},close,poll};
};
