// Offline UI with the real allocator and synthetic inputs only. Uses the same tools as dashboard-btc.cjs.
const path=require('path'),fs=require('fs'),cp=require('child_process'),assert=require('assert/strict');
const {launch}=require('puppeteer');
const root=path.resolve('deployed/dashboard/backend');
const html=cp.execFileSync('python',['-B','-c',"from jinja2 import Environment,FileSystemLoader;print(Environment(loader=FileSystemLoader('templates')).get_template('oracle_dashboard.html').render())"],{cwd:root,encoding:'utf8',env:{...process.env,PYTHONUTF8:'1'}});
const sim=JSON.parse(cp.execFileSync('python',['-B','-c',`import sys,json
sys.path.insert(0,'tests')
from test_capital import demo,capital
s=demo()
s['at']=1797373980
print(json.dumps([capital.allocate(s),capital.allocate(s,{'EURUSD':1,'GBPUSD':2,'USDJPY':2},5000)]))`]));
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
  if(route==='/risk/capital'){
    calls.push(url);
    assert.equal(req.headers().authorization,'Bearer fake-test');
    return req.respond({contentType:'application/json',body:JSON.stringify({...sim[url.search?1:0],paper:Object.fromEntries(['F','E','SELL'].map(k=>[k,{opened:0,equity:1000000,risk:0}]))})});
  }
  return req.respond({status:503,contentType:'application/json',body:'{}'});
 });
 await p.goto('https://local.example/#capital');
 await p.type('#oracle-email','user@example.com');await p.type('#oracle-password','test');
 await p.click('#oracle-login-form button[type=submit]');
 await p.waitForSelector('#rc-rows input',{timeout:4500});
 assert.match(await p.$eval('#rc-rows',e=>e.innerText),/82,04/);
 if(process.env.CAP_PREVIEW)await p.screenshot({path:'../quantlab-results/capital-preview.png',fullPage:true});
 for(const [sel,n] of [['#rc-rows input','1'],['#rc-buffer','50']]){
  await p.click(sel,{clickCount:3});await p.keyboard.press('Backspace');await p.type(sel,n);
 }
 await p.click('#rc-form button[type=submit]');
 await p.waitForFunction(()=>document.getElementById('rc-rows').innerText.includes('88,44'),{timeout:5000});
 assert.equal(calls.at(-1).searchParams.get('buffer'),'5000');
 assert.equal(calls.at(-1).searchParams.get('n.EURUSD'),'1');
 await p.setViewport({width:390,height:844});
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
 await p.click('#rc-reset');
 await p.waitForFunction(()=>document.getElementById('rc-rows').innerText.includes('82,04'),{timeout:5000});
 await p.click('#oracle-logout');
 assert.equal(await p.$eval('#rc-facts',e=>e.innerText),'');
 assert.deepEqual(errors,[]);
 console.log('Capital desktop, mobile, joint simulation, costs, reset and logout passed');
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
