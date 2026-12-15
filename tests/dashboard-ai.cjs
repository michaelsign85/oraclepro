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
 {at:now,side:'BUY',score:-.3,version:'example',allowed:false,trial:{net:15.18,status:'closed',reason:'60 min'},real:null},
 {at:now,side:'SELL',score:.05,version:'example',allowed:true,filled:true,real:-1.11,review:{at:now,score:.145},confirmed:true,hold:{net:-16.80,status:'closed',reason:'60 min'}}
]},btc:{start:now,stamp:now,until:now+2592000,models:{F:arm,E:arm,SELL:{...arm,control:null,delta:null}},events:[{arm:'F',at:now,ev:.33,approved:false,net:-5,reason:'SL'}],hours:2,missed:0},networks:{at:now,models:{EURUSD:{model:prediction,paired:prediction,tech:prediction,combined:prediction,prior:prediction,recent:prediction,total:60,last:now,neutral:8,flat:0,missing:0}}}};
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
 if(process.env.CAP_PREVIEW)await p.screenshot({path:'../quantlab-results/ai-monitor-preview.png',fullPage:true});
 await p.click('[data-ai=btc]');
 assert.match(await text(),/XGBoost original/);
 await p.click('[data-ai=networks]');
 assert.match(await text(),/EURUSD/);
 await p.select('#ai-days','7');
 await p.waitForSelector('#ai-body table',{timeout:4500});
 assert.equal(calls.at(-1).searchParams.get('days'),'7');
 await p.setViewport({width:390,height:844});
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
 await p.click('#oracle-logout');
 assert.equal(await text(),'');
 assert.deepEqual(errors,[]);
 console.log('AI desktop, mobile, decisions, virtual control, network, period and logout passed');
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
