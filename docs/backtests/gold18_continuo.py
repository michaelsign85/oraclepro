"""Standalone supplement to the Gen 1.8 annual report."""
from gold18 import OUT, CAP, fmt, utc, DAY, pd, np, Path
from zipfile import ZipFile,ZIP_DEFLATED

def recover(pool,book,year):
    # Reconstruct the entire marked path for the drawdown still open in December.
    signals={(r['t'],r['sg']):r for r in pool}
    ts=[utc('2025-01-08')]
    values=[CAP]
    for trade in book.itertuples():
        t=utc(trade.entry)
        r=signals[t,1 if trade.side=='BUY' else -1]
        count=(utc(trade.exit_m1)-t)//60-int(trade.reason!='XGB')
        ts.extend(t+i*60 for i in range(1,count+1))
        values.extend(values[-1]+round(trade.lot*100)*r['marks'][:count])
        ts.append(utc(trade.exit_m1))
        values.append(trade.equity)
    t,v=np.array(ts),np.array(values)
    cut=np.searchsorted(t,utc('2026-01-01'))
    peak=v[:cut].max()
    j=np.flatnonzero(v[:cut]==peak)[-1]
    assert fmt(t[j])==year.peak
    assert abs(100*(1-v[cut-1]/peak)-year.end_dd)<1e-6
    k=cut+np.flatnonzero(v[cut:]>=peak)[0]
    return dict(model=year.model,risk_pct=year.risk_pct,peak=year.peak,recovered_at=fmt(t[k]),
                days=(t[k]-t[j])/DAY)

def num(v):return f'{v:,.2f}'.replace(',','@').replace('.',',').replace('@','.')
def pct(v):return num(v)+'%'
def table(cols,rows):
    return '<div><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in cols.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'

def main():
    s=pd.read_csv(OUT/'continuo.csv')
    mc=pd.read_csv(OUT/'comparacao_pareada.csv')
    annual=pd.read_csv(OUT/'resumo.csv')
    d=pd.read_csv(OUT/'operacoes_continuo.csv')
    pool=pd.read_pickle(OUT/'candidatos.pkl')['Extremo']
    cross=[]
    for r in annual.query("scenario=='Extremo' and year==2025").itertuples():
        assert not r.recovered
        z=d[(d.scenario=='Extremo')&(d.risk_pct==r.risk_pct)&(d.model==r.model)]
        cross.append(recover(pool,z,r))
    dates=pd.DataFrame(cross)
    print(dates.to_string(index=False))
    dates.to_csv(OUT/'recuperacao_2025.csv',index=False,encoding='utf-8-sig')
    page=(OUT/'Ouro-1.8.html').read_text(encoding='utf8').split('<header>')[0]+"""<header><small>ORACLE PRO · XAUUSD · GEN 1.8</small><h1>Risco com saldo contínuo</h1>
    <p>08/01/2025 até 18/12/2026 às 04h UTC · US$ 10.000 iniciais · sem saque ou reinício em janeiro</p>
    <nav><a href="#curva">Saldo contínuo</a><a href="#volta">Recuperação</a><a href="#mc">Monte Carlo</a><a href="#anual">Anos separados</a></nav></header>
    <section><h2>O que mudou ao manter o saldo</h2>
    <p>Com risco de 0,75%, a 1.5 F somou US$ 10.314,83 líquidos no cenário base. A 1.6 E ficou com US$ 9.078,25 e menor queda máxima. Sob custos extremos, a 1.6 E superou a 1.5 F em lucro e teve queda máxima de 9,91%, frente a 14,40%.</p>
    <p class="note">A 1.6 E recuperou o pico de junho de 2025 apenas em fevereiro de 2026 com custos extremos. Uma perda percentual menor pode levar mais tempo para ser recuperada.</p>
    <p>Os sinais e as previsões trimestrais são os da Gen 1.8. Recalculei os 36 testes anuais e conferi os 16.779 registros. Recalculei os percentis e frequências das 1.080.000 trajetórias originais por um segundo método de agregação com os mesmos sorteios. Esta é uma verificação de reprodução sobre a mesma amostra.</p></section>
    <section id="curva"><h2>01 · Saldo contínuo</h2><p>Valores em US$. DD inclui o patrimônio marcado a cada minuto. Dias indicam a duração da maior queda percentual, do pico até sua recuperação. A coluna final retira as dez maiores vencedoras do período inteiro, preservando os outros lotes e operações.</p>"""
    for sc in ['Base','Alto','Extremo']:
        page+='<h3>'+sc+'</h3>'+table('Modelo|Risco|Ordens|Custos|Líquido 2025|Líquido 2026|Líquido total|DD|Dias|Perdas seguidas|Sem as dez',
         [[r.model,pct(r.risk_pct),r.n,num(r.cost),num(r.net_2025),num(r.net_2026),num(r.net),pct(r.dd_pct),num(r.dd_days),r.strict,num(r.ex10)] for r in s[s.scenario==sc].itertuples()])
    page+='</section><section id="volta"><h2>02 · Quedas em aberto ao fim de 2025</h2><p>Cenário extremo. Datas em UTC. Esta tabela acompanha especificamente a recuperação do pico de 2025, mesmo quando outra queda foi maior em 2026.</p>'
    page+=table('Modelo|Risco|Pico|Recuperação|Dias corridos',[[r.model,pct(r.risk_pct),r.peak,r.recovered_at,num(r.days)] for r in dates.itertuples()])
    page+='</section><section id="mc"><h2>03 · Monte Carlo pareado</h2><p>O mesmo sorteio de blocos para as duas estratégias permite comparar trajetórias de 365 dias duas a duas. Cada linha usa 10 mil simulações com dados dos dois anos. Estas frequências descrevem o histórico e dependem dos regimes observados.</p>'
    for block in [7,28]:
        page+=f'<h3>Blocos de {block} dias</h3>'+table('Custo|Risco|1.6 E lucrou mais|1.6 E teve DD menor|1.6 E venceu nos dois critérios',
         [[r.scenario,pct(r.risk_pct),pct(r.E_higher_net),pct(r.E_lower_dd),pct(r.E_both)] for r in mc[(mc.year==0)&(mc.block==block)].itertuples()])
    page+='</section><section id="anual"><h2>04 · Anos separados</h2><p>Os testes abaixo reiniciam o saldo em US$ 10.000 a cada janeiro e retiram as dez melhores operações por ano. Os custos altos usam spread de 1,5 vez e deslizamento de US$ 0,05. Os extremos dobram o spread e usam US$ 0,10 por onça. Ano 0 nos arquivos de Monte Carlo indica uma trajetória de 365 dias formada com os dois anos.</p>'
    for sc in ['Base','Alto','Extremo']:
        page+='<h3>'+sc+'</h3>'+table('Ano|Modelo|Risco|Custos|Líquido|DD|Recuperação (dias)|Perdas seguidas|Sem as dez',
          [[r.year,r.model,pct(r.risk_pct),num(r.cost),num(r.net),pct(r.dd_pct),num(r.dd_days) if r.recovered else 'Pendente',r.strict,num(r.ex10)] for r in annual[annual.scenario==sc].sort_values(['year','model','risk_pct']).itertuples()])
    page+='</section></main></body></html>'
    assert page.count('<table>')==page.count('</table>')==9 and 'nan<' not in page
    name='Ouro-1.8-continuo'
    (OUT/(name+'.html')).write_text(page,encoding='utf8')
    with ZipFile(OUT/(name+'.zip'),'w',ZIP_DEFLATED) as z:
        with ZipFile(OUT/'Ouro-1.8.zip') as orig:
            for item in orig.namelist():
                if item.endswith('.csv'):assert orig.read(item)==(OUT/item).read_bytes()
                z.writestr(item,orig.read(item))
        for item in [name+'.html','continuo.csv','operacoes_continuo.csv','comparacao_pareada.csv','recuperacao_2025.csv']:
            z.write(OUT/item,item)
        for item in ['gold18_audit.py','gold18_continuo.py']:
            z.write(Path(__file__).with_name(item),'scripts/'+item)
    with ZipFile(OUT/(name+'.zip')) as z:assert z.testzip() is None
    print('Report verified')
if __name__=='__main__':main()
