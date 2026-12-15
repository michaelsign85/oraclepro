"""Fetch private study over SSH and render a standalone snapshot."""
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import subprocess
import sys


def utc(t):
    return datetime.fromtimestamp(t,timezone.utc).strftime('%d/%m/%Y %H:%M')


def fmt(x):
    return f'{x:,.2f}'.translate(str.maketrans(',.','.,'))


def table(header, rows):
    def cells(row, tag):
        return '<tr>'+''.join(f'<{tag}>{escape(str(v))}</{tag}>' for v in row)+'</tr>'
    data=''.join(cells(row,'td') for row in rows)
    return '<div><table><thead>'+cells(header.split('|'),'th')+'</thead><tbody>'+(
        data or '<tr><td colspan="10">Aguardando o primeiro registro</td></tr>')+'</tbody></table></div>'


def render(s, health=None):
    banner=''
    if health:
        stale = datetime.now(timezone.utc).timestamp()-health['now']>1500 and health['phase']!='done'
        message = {'waiting':'Aguardando cotação recente', 'error':'Falha na coleta',
                   'ok':'Leitura válida','done':'Encerrado'}[health['phase']]
        if stale:
            message='Leitura atrasada'
        banner=f"<p>{message} em {utc(health['now'])} UTC."
        if health['tick']:
            banner+=f" Último tick lido em {utc(health['tick'])} UTC."
        banner+='</p>'
    if not s:
        return ('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>BTCUSD</title>'
                '<body style="background:#08121e;color:#e6edf6;padding:5%;font:18px system-ui">'
                '<h1>Oracle Pro · BTCUSD</h1>'+banner+'A janela de 30 dias começa na primeira hora elegível. '
                'Nenhuma ordem enviada. Atualize o relatório para consultar a VPS.</body></html>')
    arms=['F','SELL','E']
    stats=s['summaries']
    score=table('Modelo|Encerradas|Abertas|Ganhos|Custos|BUY líq.|SELL líq.|Realizado|Flutuante|DD máx.',[
        [arm,stats[arm]['closed'],stats[arm]['opened'],stats[arm]['wins'],
         *[fmt(stats[arm][k]) for k in ('cost','buy','sell','realized','floating')],
         fmt(stats[arm]['dd_pct'])+'%'] for arm in arms])
    trades=[]
    for arm in arms:
        for t in s['books'][arm]:
            leg=t['legs'][0] if t['legs'] else None
            trades.append([t['at'],arm,'BUY' if t['side']==1 else 'SELL',fmt(t['qty']),fmt(t['entry']),
                          fmt(t['stop']),fmt(t['target']),utc(t['close_at']) if leg else 'Aberta',
                          leg['reason'] if leg else 'Em curso',fmt(t['net'])])
    positions=table('Hora UTC|Modelo|Lado|Lotes|Entrada|Stop|Alvo|Saída UTC|Motivo|Resultado',
        [[utc(t),*row] for t,*row in sorted(trades,reverse=True)])
    decisions=[]
    for r in reversed(s['history']):
        spread=fmt(r['ask']-r['bid']) if 'ask' in r else '—'
        ev=[f"{r['ev'][a]:.3f}" if a in r['ev'] else '—' for a in ('F','E')]
        decisions.append([utc(r['at_s']),r['reason'],*ev,*[r['decision'][a] for a in arms],spread,
                          fmt(r['model_spread']) if 'model_spread' in r else '—'])
    journal=table('Hora UTC|Sinal|EV F|EV E|F|SELL|E|Spread observado|Spread simulado',decisions)
    status='Concluído' if s['done'] else 'Coleta prospectiva'
    advantage=stats['F']['realized']-stats['SELL']['realized']
    return f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTCUSD · Oracle Pro</title>
<style>
body{{color:#e6edf6;background:#08121e;font:15px/1.5 system-ui;max-width:1240px;margin:auto;padding:4vw}}
strong{{color:#4ce0c1}} h1{{font-size:clamp(28px,5vw,48px);margin:12px 0}} h2{{margin-top:36px}}
p,small{{color:#a9bdd2}} div{{overflow:auto;max-height:440px;border:1px solid #2a3a4d;border-radius:12px}}
table{{border-collapse:collapse;width:100%;font:14px system-ui;font-variant-numeric:tabular-nums}}
th,td{{padding:13px;text-align:right;white-space:nowrap;border-bottom:1px solid #243245}}
th{{position:sticky;top:0;background:#18293d;color:#bccde4}}td:first-child,th:first-child{{text-align:left}}
tr:hover{{background:#132537}}footer{{margin-top:30px;color:#a9bdd2}}
</style><strong>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.18 &nbsp; · &nbsp; {status.upper()}</strong>
<h1>BTCUSD · três carteiras virtuais</h1>
{banner}
<p>Leitura de {utc(s['seen'])} UTC · sem envio de ordens · valores em US$ · saldo inicial de 10.000 por carteira</p>
<p>Janela de entradas de {utc(s['start'])} até {utc(s['until'])} UTC, fim exclusivo.
{len(s['history'])} de 720 horas registradas · {s['missed']} perdidas.</p>
<h2>Resultado por estratégia</h2>{score}
<p>Diferença realizada de F sobre SELL <strong>US$ {fmt(advantage)}</strong>.
Inclui o efeito das compras sobre o tamanho e a disponibilidade das posições seguintes.</p>
<p>F usa a calibração de outubro de 2026 e filtra compras por volatilidade. SELL só vende. E usa o modelo original.
Os custos de operações encerradas já estão descontados. O drawdown inclui a parcela flutuante.</p>
<h2>Operações simuladas</h2>{positions}
<h2>Decisões por hora</h2>{journal}
<footer>O spread observado é uma amostra do momento da coleta. A simulação usa o spread anterior do M15 e a abertura da vela.
O valor esperado (EV) só é calculado quando há sinal técnico de compra. Esta página é uma fotografia da coleta na VPS.</footer></html>"""


if __name__=='__main__':
    output=Path(sys.argv[1])
    health=None
    if len(sys.argv)>2:
        state=json.loads(Path(sys.argv[2]).read_bytes())
    else:
        raw=subprocess.check_output(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=12',
            'root@72.61.36.31','cd /opt/oracle-btc-shadow && cat health.json && echo && '
            'if test -f state/study.json; then cat state/study.json; fi'],timeout=30)
        info,_,book=raw.partition(b'\n')
        health=json.loads(info)
        state=json.loads(book) if book.strip() else None
    page=render(state,health)
    output.write_text(page,encoding='utf-8')
    print(health)
    if state:
        output.with_suffix('.json').write_text(json.dumps(state),encoding='utf-8')
        print(utc(state['seen']),utc(state['start']),utc(state['until']),state['summaries'])
