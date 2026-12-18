// Offline UI with the real allocator and synthetic inputs only. Uses the same tools as dashboard-btc.cjs.
const path=require('path'),fs=require('fs'),cp=require('child_process'),assert=require('assert/strict');
const {launch}=require('puppeteer');
const root=path.resolve('deployed/dashboard/backend');
const html=cp.execFileSync('python',['-B','-c',"from jinja2 import Environment,FileSystemLoader;print(Environment(loader=FileSystemLoader('templates')).get_template('oracle_dashboard.html').render())"],{cwd:root,encoding:'utf8',env:{...process.env,PYTHONUTF8:'1'}});
const now=1797374400;
const stats={realized:-27.84,wins:0,closed:2,reviews:1,requests:1,measured:1,exit_effect:15.69,evaluated:7,approved:2,veto:5,pending:0,losses:2,profits:3,resolved:5,avoided:94.87,missed:167.56,effect:-72.69};
const prediction={n:52,correct:26,pct:50};
const arm={...stats,net:10,dd:2.56,cost:5,floating:.22,opened:1,entered:2,control:20,control_dd:2,delta:-10,blocked:0};
const fixture={now,alerts:[],gold:{at:now,models:{example:stats},rows:[
 {at:now,side:'BUY',score:-.3,version:'example',allowed:false,trial:{net:15.18,status:'closed',reason:'60 min'},real:null,
  paired:true,reference_score:.02,benchmark:{status:'closed',net:15.18}},
 {at:now,side:'SELL',score:.05,version:'example',allowed:true,filled:true,real:-1.11,review:{at:now,score:.145},confirmed:true,hold:{net:-16.80,status:'closed',reason:'60 min'}}
]},btc:{start:now,stamp:now,until:now+2592000,models:{F:arm,E:arm,SELL:{...arm,control:null,delta:null}},events:[{arm:'F',at:now,ev:.33,approved:false,net:-5,reason:'SL'}],hours:2,missed:0},networks:{at:now,models:{EURUSD:{model:prediction,paired:prediction,tech:prediction,combined:prediction,prior:prediction,recent:prediction,total:60,last:now,neutral:8,flat:0,missing:0}}}};
fixture.killer={at:now,since:now,first:now,days:0,trials:0,pending:0,total:-25.1,count:21,rows:[
 {symbol:'GBPUSD',model:'CNN-GRU',n:21,wins:8,losses:13,net:-25.1,dd:33,worst:4,streak:2,pf:.75,prior:10,recent:-25,fees:-.1,
  new_n:0,stress:-28,without:-37,status:'fail',reasons:['Prejuízo']},
 {symbol:'XAUUSD',model:'Candidato exclusivo',n:0,wins:0,losses:0,net:0,status:'watch',reasons:['Sem fechamentos']}
]};
const choice={...fixture.killer.rows[0],model:'Retomada 12 · 2R · SELL',train:21,held:21,reserved:-25.1,cost:3,fresh_n:0};
fixture.factory={at:now,cut:now,errors:[],assets:[{symbol:'EURUSD',first:now,split:now,since:now,through:now,rows:[choice],trials:[choice]}]};
fixture.alpha={at:now,cut:now,errors:[],assets:['EURUSD','BTCUSD'].map(symbol=>{
 const rows=['M5','M15','H1'].map(frame=>({...choice,frame,model:symbol+' · '+frame+' · Liquidez'}));
 return {symbol,first:now,split:now,since:now,through:now,rows,trials:rows};
})};
const debate={at:now,symbol:'EURUSD',choice:'FLAT',reason:'Conflito',ratio:.12,
 buy:{score:5,facts:['impulso +2']},sell:{score:4,facts:['rejeição +2']}};
fixture.debate={at:now,stale:false,rows:[debate],checks:[{...debate,proposed:'BUY',allowed:false}]};
const headRow={symbol:'GBPUSD',side:'SELL',debate:'SELL',n:6,net:-24.1,weak:true,minimum:6,share:.75,
  model:'CNN-GRU',group:'forex',budget:146.43,used:0,available:109.82,reason:'Risco acima do teto',at:now};
fixture.head={at:now,rows:[headRow],events:[{...headRow,proposed:'SELL',outcome:'Vetada',risk:125,allowed:false}]};
fixture.night={at:now,audit_at:now,stale:true,warnings:[],today:{n:1,net:12},labs:[],
 report:{day:'2026-12-16',total:{n:2,net:-5,wins:1,losses:1,dd:15,streak:1,gains:10,lost:-15,fees:0},prior:{n:0,net:0},
 models:[{symbol:'BTCUSD',model:'Gen F',n:2,wins:1,losses:1,net:-5,dd:15,prev:null,earlier:20,recent:-9,weak:true}],
 losses:[{symbol:'BTCUSD',model:'Gen F',end:now,seconds:95,net:-15,side:'SELL',mfe:null}],measured:0,returned:0,hints:['Revisar o BTC']}};
fixture.vetos={at:now,errors:[],rows:[
 {at:now-4000,symbol:'USDJPY',side:'BUY',model:'CNN',reason:'Spread alto',sl:161,tp:162,lot:.1,values:{15:-10,30:-8,60:3}},
 {at:now-3900,symbol:'EURUSD',side:'SELL',model:'CNN',reason:'Força baixa',sl:1.20,tp:1.19,lot:.1,values:{15:4,30:2,60:null}},
 {at:now,symbol:'BTCUSD',side:'SELL',model:'Gen 5.29',reason:'Spread alto',sl:49000,tp:46000,lot:.05,values:{}}
]};
(async()=>{
 const b=await launch({headless:true,executablePath:process.env.PUPPETEER_EXECUTABLE_PATH,args:['--disable-background-networking','--no-first-run']});
 try{
 const p=await b.newPage(),errors=[],calls=[];
 p.on('pageerror',e=>errors.push(String(e)));
 await p.setViewport({width:1440,height:1024});
 await p.setRequestInterception(true);
 p.on('request',req=>{
  const url=new URL(req.url()),route=url.pathname;
  if(route==='/')return req.respond({contentType:'text/html;charset=utf-8',headers:{'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'unsafe-inline'"},body:html});
  if(route.startsWith('/static/'))return req.respond({contentType:'application/javascript;charset=utf-8',body:fs.readFileSync(path.join(root,route))});
  if(route==='/login')return req.respond({contentType:'application/json',body:'{"access_token":"fake-test"}'});
  assert.equal(req.method(),'GET');
  if(route==='/ai/monitor'){
    calls.push(url);
    assert.equal(req.headers().authorization,'Bearer fake-test');
    return req.respond({contentType:'application/json',body:JSON.stringify(fixture)});
  }
  return req.respond({status:503,contentType:'application/json',body:'{}'});
 });
 await p.goto('https://local.example/#ia');
 await p.type('#oracle-email','user@example.com');await p.type('#oracle-password','test');
 await p.click('#oracle-login-form button[type=submit]');
 await p.waitForSelector('#ai-body article',{timeout:5000});
 const text=()=>p.$eval('#ai-body',e=>e.innerText);
 assert.match(await text(),/72,69/);
 assert.match(await text(),/15,69/);
 assert.match(await text(),/comparação independente/);
 assert.match(await text(),/1 divergência/);
 if(process.env.CAP_PREVIEW)await p.screenshot({path:'../quantlab-results/ai-monitor-preview.png',fullPage:true});
 await p.click('[data-ai=btc]');
 assert.match(await text(),/XGBoost original/);
 await p.click('[data-ai=networks]');
 assert.match(await text(),/EURUSD/);
 await p.click('[data-ai=killer]');
 assert.match(await text(),/Reprovada/);
 assert.match(await text(),/25,10/);
 assert.match(await text(),/Sem fechamentos/);
 assert.match(await text(),/QuantLab em simulação/);
 await p.click('[data-ai=head]');
 assert.match(await text(),/Restritivo/);
 assert.match(await text(),/109,82/);
 assert.match(await text(),/Vetada/);
 await p.click('[data-ai=night]');
 assert.match(await text(),/Revisar o BTC/);
 assert.match(await text(),/Relatório atrasado/);
 assert.match(await text(),/Deterioração/);
 await p.click('[data-ai=alpha]');
 assert.match(await text(),/EURUSD · M15 · Liquidez/);
 await p.click('#ai-body [aria-label="Ativo"] button:last-child');
 await p.click('#ai-body [aria-label="Temporalidade"] button:last-child');
 assert.match(await text(),/BTCUSD · H1 · Liquidez/);
 assert.doesNotMatch(await text(),/BTCUSD · M5 · Liquidez/);
 await p.click('[data-ai=killer]');
 await p.select('#ai-days','7');
 await p.waitForSelector('#ai-body table',{timeout:4500});
 assert.equal(calls.at(-1).searchParams.get('days'),'7');
 await p.setViewport({width:390,height:844});
 assert.match(await text(),/GBPUSD/);
 await p.click('[data-ai=factory]');
 assert.match(await text(),/Retomada 12/);
 assert.match(await text(),/Reprovada/);
 assert.equal(await p.$eval('#ai-days',e=>e.hidden),true);
 await p.click('#ai-body details:last-child summary');
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
 await p.click('[data-ai=alpha]');
 assert.match(await text(),/BTCUSD · H1 · Liquidez/);
 await p.click('#ai-body > div:last-child section details summary');
 assert.match(await text(),/Líquido seleção/);
 await p.click('[data-ai=debate]');
 assert.match(await text(),/Ficar fora/);
 assert.match(await text(),/Vetada/);
 assert.match(await text(),/rejeição/);
 await p.click('[data-ai=head]');
 assert.match(await text(),/Risco acima do teto/);
 await p.click('[data-ai=night]');
 assert.match(await text(),/Sem dados/);
 assert.match(await text(),/Parcial da demo/);
 assert.equal(await p.$eval('#ai-days',e=>e.hidden),true);
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
 await p.click('[data-ai=vetos]');
 assert.match(await text(),/6,00/);
 assert.match(await text(),/Aguardando/);
 await p.select('[aria-label="Prazo"]','60');
 assert.match(await text(),/Sem dados/);
 await p.select('[aria-label="Ativo vetado"]','USDJPY');
 assert.match(await text(),/3,00/);
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
 await p.click('#oracle-logout');
 assert.equal(await text(),'');
 assert.deepEqual(errors,[]);
 console.log('AI desktop, mobile, decisions, virtual control, network, period and logout passed');
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
