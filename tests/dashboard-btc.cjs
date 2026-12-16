// Optional offline UI check. Run from repository root with Puppeteer on NODE_PATH.
// All HTTP responses are local fixtures. Set PUPPETEER_EXECUTABLE_PATH for system Chrome.
const path=require('path'),fs=require('fs'),cp=require('child_process'),assert=require('assert/strict');
const browserApi=require('puppeteer');
const root=path.resolve('deployed/dashboard/backend');
const html=cp.execFileSync('python',['-B','-c',"from jinja2 import Environment,FileSystemLoader;print(Environment(loader=FileSystemLoader('templates')).get_template('oracle_dashboard.html').render())"],{cwd:root,encoding:'utf8',env:{...process.env,PYTHONUTF8:'1'}});
const now=1797375600;
let sample=0;
const data={revision:'first',phase:'ok',now,collector:now,tick:{bid:45100,ask:45102,time:now},
    study:{seen:now,start:now-3600,until:now+2592000,missed:0,arms:{},history:[{at_s:now,side:1,decision:{F:'entrada virtual',SELL:'somente vendas',E:'EV abaixo de 0,75'},ev:{F:.91,E:.34},er:-.31,bid:45100,ask:45102,model_spread:2.4}]}};
const trade={at:now-1800,side:1,qty:.05,entry:45000,initial:44500,stop:45001,target:45750,net:4.2,carry:-.1,updates:[{at:now-900,stop:45001}]};
for(const arm of ['F','SELL','E']) data.study.arms[arm]={opened:arm==='F'?1:0,closed:1,wins:1,floating:arm==='F'?4.2:0,realized:15,cost:2.2,dd_pct:1.8,buy:0,sell:15,trades:[{...trade,side:-1,at:now-7200,close_at:now-3600,reason:'TP',price:44700,net:15,swap:0,commission:0,spread:2,slippage:.2},...(arm==='F'?[trade]:[])]};
Object.assign(data.study,{start:now-7200,until:now-7200+2592000,stamp:now,done:false});
trade.at=now-3600;
data.selector={stamp:now,revision:'first',first:now,net:0,closed:0,active:false,floating:0,cost:0,trend:'lateral',
 table:[{trend:'baixa',side:-1,arm:'SELL',mean:.25,n:12,weight:100,why:'Teste'}],
 log:[{at:now,trend:'lateral',side:0,weight:0,why:'sem sinal'}]};
data.study.history=[
 {...data.study.history[0],at_s:now-7200,seen:now-7110,side:-1,ev:{},decision:Object.fromEntries(['F','SELL','E'].map(a=>[a,'entrada virtual']))},
 {...data.study.history[0],at_s:now-3600,seen:now-3525},
 {...data.study.history[0],seen:now,side:0,ev:{},decision:{F:'sem sinal',SELL:'sem sinal',E:'sem sinal'}}
];
(async()=>{
 const b=await browserApi.launch({headless:true,executablePath:process.env.PUPPETEER_EXECUTABLE_PATH,args:['--disable-background-networking','--no-first-run']});
 try{
 const p=await b.newPage();const errors=[];
 p.on('pageerror',err=>errors.push(String(err)));
 await p.setViewport({width:1440,height:950});
 await p.setRequestInterception(true);
 p.on('request',req=>{
  const url=new URL(req.url()), route=url.pathname;
  if(route==='/')return req.respond({contentType:'text/html;charset=utf-8',headers:{'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'unsafe-inline'"},body:html});
  if(route.startsWith('/static/'))return req.respond({contentType:'application/javascript;charset=utf-8',body:fs.readFileSync(path.join(root,route))});
  if(route==='/login')return req.respond({contentType:'application/json',body:'{"access_token":"fake-test"}'});
  if(route==='/quantlab/btc'){
    assert.equal(req.method(),'GET');assert.equal(req.headers().authorization,'Bearer fake-test');
    sample++;
    if(sample>1) assert.equal(url.searchParams.get('since'),'first');
    return req.respond({contentType:'application/json',body:JSON.stringify(sample===1?data:{...data,study:undefined,phase:'stale',tick:null})});
  }
  return req.respond({status:503,contentType:'application/json',body:'{}'});
 });
 await p.goto('https://local.example/#quantlab');
 await p.type('#oracle-email','user@example.com'); await p.type('#oracle-password','test');
 await p.click('#oracle-login-form button[type=submit]');
 await p.waitForSelector('#ql-cards article',{timeout:4500});
 assert.equal(await p.$$eval('#ql-cards article',e=>e.length),3);
 assert.match(await p.$eval('#ql-log',e=>e.innerText),/4,90/);
 assert.match(await p.$eval('#ql-observer-metrics',e=>e.innerText),/Ficar de fora/);
 await p.click('.ql-observer details summary');
 assert.match(await p.$eval('#ql-matrix',e=>e.innerText),/0,250/);
 assert.match(await p.$eval('#ql-phase',e=>e.innerText),/Resultado parcial/);
 assert.match(await p.$eval('#ql-quality',e=>e.innerText),/3 \/ 3/);
 assert.equal(await p.$$eval('#ql-pairs tbody tr',e=>e.length),2);
 await p.select('#ql-top','5');
 assert.match(await p.$eval('#ql-alerts',e=>e.innerText),/saldo positivo/);
 await p.evaluate(()=>{URL.createObjectURL=b=>{window.csv=b.text();return 'about:blank'};HTMLAnchorElement.prototype.click=()=>{}});
 await p.click('#ql-export');
 assert.match(await p.evaluate(()=>window.csv),/Dif. pareada/);
 await p.click('[data-view="decisions"]');
 assert.match(await p.$eval('#ql-log',e=>e.innerText),/0,9100/);

 await p.click('[data-view="closed"]');
 await p.select('#ql-arm','F');
 assert.equal(await p.$$eval('#ql-log tbody tr',e=>e.length),1);
 await p.setViewport({width:390,height:844});

 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
 await p.click('#oracle-refresh');await p.waitForSelector('#ql-error:not([hidden])',{timeout:4000});
 assert.equal(await p.$eval('#ql-quote',e=>e.innerText),'—');
 assert.equal(await p.$eval('#ql-export',e=>e.disabled),true);
 assert.equal(await p.$eval('#ql-observer-body',e=>e.hidden),true);
 assert.match(await p.$eval('#ql-phase',e=>e.innerText),/Última leitura/);
 await p.click('#oracle-logout'); assert.equal(await p.$eval('#ql-cards',e=>e.innerText),'');
 assert.equal(await p.$eval('#ql-pairs',e=>e.textContent),'');
 assert.equal(await p.$eval('#ql-choices',e=>e.textContent),'');
 assert.deepEqual(errors,[]);
 console.log('desktop, mobile, pricing, decisions, filters, stale data, logout passed');
 } finally {await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
