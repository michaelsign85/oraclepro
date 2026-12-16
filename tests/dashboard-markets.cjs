const assert=require('assert/strict'),cp=require('child_process'),path=require('path'),fs=require('fs');
const root=path.resolve('deployed/dashboard/backend');
const html=cp.execFileSync('python',['-B','-c',"from jinja2 import Environment,FileSystemLoader;print(Environment(loader=FileSystemLoader('templates')).get_template('oracle_dashboard.html').render())"],{cwd:root,encoding:'utf8',env:{...process.env,PYTHONUTF8:'1'}});
const now=1797393600;
const stats={net:-3,n:6,dd:3};
const pair={cases:12,changed:2,control:stats,candidate:stats};
const modes={base:pair,stress:pair};
function market(symbol){
 const tasks=symbol==='XAUUSD'?['entry','exit']:['direction'];
 const from=fn=>Object.fromEntries(tasks.map(t=>[t,fn(t)]));
 return {symbol,status:'ok',at:now,pilot:from(()=>modes),items:[{id:symbol+'0123',symbol,reason:'initial',created:now,first:now+300,
 counts:from(t=>t==='entry'?950:678),results:from(()=>({status:'collecting',metrics:modes}))}]};
}
const markets=Object.fromEntries(['XAUUSD','EURUSD','GBPUSD','USDJPY'].map(t=>[t,market(t)]));
const sample={now,markets};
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
  if(route==='/research/candidates'){
   requests++;
   assert.equal(req.headers().authorization,'Bearer test');
   return req.respond({contentType:'application/json',body:JSON.stringify(sample)});
  }
  return req.respond({status:503,contentType:'application/json',body:'{}'});
 });
 await p.goto('https://local.example/#modelos');
 await p.type('#oracle-email','user@example.com');await p.type('#oracle-password','test');
 await p.click('#oracle-login-form button[type=submit]');
 await p.waitForSelector('#mc-panel article',{timeout:6000});
 const panel=()=>p.$eval('#mc-panel',e=>e.innerText);
 assert.match(await panel(),/950 exemplos/);
 assert.equal(await p.$$eval('#mc-panel article tbody tr',e=>e.length),4);
 await p.click('#mc-panel details summary');
 assert.match(await panel(),/Estresse/);
 await p.setViewport({width:390,height:844});
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
 await p.click('#mc-symbols [data-symbol=GBPUSD]');
 assert.match(await panel(),/GBPUSD0123/);
 assert.match(await panel(),/12 \/ 500/);
 assert.doesNotMatch(await panel(),/950 exemplos/);
 markets.GBPUSD={status:'waiting'};
 await p.click('#oracle-refresh');
 await p.waitForFunction(()=>document.querySelector('#mc-panel').innerText.includes('atrasada'),{timeout:5000});
 await p.click('#mc-symbols [data-symbol=EURUSD]');
 assert.match(await panel(),/EURUSD0123/);
 await p.click('#oracle-logout');
 assert.equal(await p.$eval('#mc-panel',e=>e.textContent),'');
 assert.ok(requests>=2);
 assert.deepEqual(errors,[]);
 console.log('Market models passed');
 } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
