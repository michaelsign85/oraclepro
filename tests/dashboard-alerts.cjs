const assert=require('assert/strict'),cp=require('child_process'),path=require('path'),fs=require('fs');
const root=path.resolve('deployed/dashboard/backend');
const html=cp.execFileSync('python',['-B','-c',"from jinja2 import Environment,FileSystemLoader;print(Environment(loader=FileSystemLoader('templates')).get_template('oracle_dashboard.html').render())"],{cwd:root,encoding:'utf8',env:{...process.env,PYTHONUTF8:'1'}});
const now=1797393600;
const row={arm:'F',level:2,closed:15,streak:0,dd:1.3,prior:.4,recent:-.2};
const event={...row,rule:'decline',start:now-3600,maximum:2};
const figures={buys:4,buy_net:-3,net:23,cost:3,dd:2.5};
const paired={control:figures,candidate:figures,changed:2};
const results={base:{F:paired,E:paired},stress:{F:paired,E:paired}};
const sample={now,stamp:now,issues:[],pending:false,minimum:15,done:false,
    adaptive:{at:now,status:'ok',remaining:true,items:[{id:'fixture',created:now,first:now,training:3200,calibration:280,cutoff:now,
        cause:'initial',verdicts:{F:'collecting',E:'collecting'},trial:{stamp:now,results,hours:10,signals:3}}],pilot:{start:now-86400,end:now,results}},
    rows:[row,...['SELL','E','Orquestrador'].map(arm=>({...row,arm,closed:0,level:0,prior:null,recent:null,dd:0}))],
    alerts:[event],history:[{...event,arm:'SELL',resolved:now}]};
(async()=>{
 const browser=await require('puppeteer').launch({headless:true,executablePath:process.env.PUPPETEER_EXECUTABLE_PATH,args:['--disable-background-networking','--no-first-run']});
 try {
 const p=await browser.newPage(),errors=[];
 p.on('pageerror',err=>errors.push(String(err)));
 let requests=0;
 await p.setViewport({width:1440,height:1000});
 await p.setRequestInterception(true);
 p.on('request',req=>{
  const route=new URL(req.url()).pathname;
  if(route==='/') return req.respond({contentType:'text/html;charset=utf-8',headers:{'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'unsafe-inline'"},body:html});
  if(route.startsWith('/static/'))return req.respond({contentType:'application/javascript;charset=utf-8',body:fs.readFileSync(path.join(root,route))});
  if(route==='/login')return req.respond({contentType:'application/json',body:'{"access_token":"test"}'});
  assert.equal(req.method(),'GET');
  if(route==='/quantlab/alerts'){
   requests++;
   assert.equal(req.headers().authorization,'Bearer test');
   return req.respond({contentType:'application/json',body:JSON.stringify(sample)});
  }
  return req.respond({status:503,contentType:'application/json',body:'{}'});
 });
 await p.goto('https://local.example/');
 await p.type('#oracle-email','user@example.com');await p.type('#oracle-password','test');
 await p.click('#oracle-login-form button[type=submit]');
 await p.waitForSelector('#watch-banner:not([hidden])',{timeout:5000});
 assert.match(await p.$eval('#watch-link',e=>e.textContent),/Crítico/);
 await p.click('#watch-link');
 await p.waitForSelector('#page-alerts.active');
 assert.match(await p.$eval('#watch-models',e=>e.innerText),/3200 exemplos/);
 await p.click('#watch-models summary');
 assert.equal(await p.$$eval('#watch-models tbody tr',e=>e.length),8);
 await p.click('#watch-pilot summary');
 assert.match(await p.$eval('#watch-backtest',e=>e.innerText),/Estresse/);
 assert.equal(await p.$$eval('#watch-cards article',els=>els.length),4);
 assert.match(await p.$eval('#watch-active',e=>e.innerText),/0,40 R → -0,20 R/);
 assert.equal(await p.$$eval('#watch-history tbody tr',els=>els.length),1);
 await p.select('#watch-filter','F');
 assert.equal(await p.$$eval('#watch-history tbody tr',els=>els.length),0);
 await p.setViewport({width:390,height:844});
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
 sample.rows=[];sample.alerts=[];sample.history=[];sample.issues=['Leitura atrasada'];
 await p.click('#oracle-refresh');
 await p.waitForSelector('#watch-body[hidden]',{timeout:4500});
 assert.match(await p.$eval('#watch-issues',e=>e.innerText),/atrasada/);
 assert.equal(await p.$eval('#watch-active',e=>e.textContent),'');
 await p.click('#oracle-logout');
 assert.equal(await p.$eval('#watch-models',e=>e.textContent),'');
 assert.equal(await p.$eval('#watch-link',e=>e.textContent),'');
 assert.equal(await p.$eval('#watch-issues',e=>e.textContent),'');
 assert.ok(requests>=2);
 assert.deepEqual(errors,[]);
 console.log('Alerts: global banner, details, history, mobile, refresh, stale data and logout passed');
 } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
