// Smoke-test the existing dashboard's event handlers with a small offline DOM substitute.
const assert = require('node:assert/strict');
const test = require('node:test');
const vm = require('node:vm');
const fs = require('node:fs');
const source = fs.readFileSync(require.resolve('../deployed/dashboard/backend/static/oracle-dashboard.js'), 'utf8');

function harness(logResponse = () => ({ok:false, status:503})) {
    const nodes = new Map(), calls = [], pending = [];
    function element(id) {
        if (nodes.has(id)) return nodes.get(id);
        const classes = new Set();
        const el = {id, dataset: {}, textContent: '', value: '', style: {}, hidden: false,
            classList: { add: c => classes.add(c), remove: c => classes.delete(c), contains: c => classes.has(c), toggle() {} },
            addEventListener(type, fn) { this[type] = fn; },
            removeAttribute(name) { delete this[name]; },
            replaceChildren() {}, reset() {}, insertCell() { return {style:{}}; },
            querySelectorAll: () => [], querySelector: sel => element(id + sel)};
        nodes.set(id,el);
        return el;
    }
    async function fetch(url, options) {
        calls.push({url,options});
        if (url === '/login') return {ok:true, json:async () => ({access_token:'mock-owner'})};
        if (url === '/quantlab/risk') return new Promise(resolve => pending.push(resolve));
        if (url.startsWith('/mt5/demo/control?view=logs')) return logResponse();
        return {ok:false, status:503, json:async () => ({})};
    }
    vm.runInNewContext(source, {document:{getElementById:element, createElement:tag=>element('new-'+tag)},
        setInterval:()=>1, clearInterval:()=>{}, AbortSignal, AbortController, URLSearchParams, fetch,
        FormData:class { *[Symbol.iterator](){} }});
    return { element, calls, pending };
}

const flush = () => new Promise(resolve=>setImmediate(resolve));
const html = text => ({status:200, ok:true, headers:{get:()=> 'text/html; charset=utf-8'}, text:async()=>text});

test('risk tab only fetches the read endpoint, clears content on logout and ignores stale responses', async () => {
    const {element, calls, pending} = harness();
    await element('oracle-login-form').submit({preventDefault(){}});
    await flush();
    calls.length = 0;
    const frame = element('lab-report');
    const open = () => element('oracle-dashboard').click({target:{closest:s=>s==='[data-oracle-page]' ? {dataset:{oraclePage:'quantlab'}} : null}});
    open();
    assert.deepEqual(calls.map(x=>x.url), ['/quantlab/risk']);
    assert.equal(calls[0].options.headers.Authorization, 'Bearer mock-owner');
    assert.equal(calls[0].options.cache, 'no-store');
    assert.equal(frame.hidden, true);
    pending.shift()(html('current'));
    await flush();
    assert.equal(frame.srcdoc,'current');
    assert.equal(frame.hidden,false);
    open();
    pending.shift()({status:403});
    await flush();
    assert.equal(frame.hidden,true);
    assert.match(element('lab-status').textContent, /titular/);
    open();
    element('oracle-logout').click();
    pending.shift()(html('must not appear'));
    await flush();
    assert.equal(frame.hidden,true);
    assert.equal(frame.srcdoc,undefined);
    assert.equal(element('oracle-dashboard').hidden,true);
});

test('logs request the selected filters and show newest records first', async () => {
    const {element, calls} = harness(() => ({ok:true, status:200, json:async () => ({logs:['older','newer']})}));
    await element('oracle-login-form').submit({preventDefault(){}});
    element('logLimit').value = '1000';
    element('logKind').value = 'decision';
    element('logFilter').value = 'WARNING';
    element('logQuery').value = 'Boom 1000';
    element('oracle-dashboard').click({target:{closest:s=>s==='[data-oracle-page]' ? {dataset:{oraclePage:'logs'}} : null}});
    await flush();
    const {url, options} = calls.at(-1);
    const query = new URL(url, 'https://oracle.example').searchParams;
    assert.deepEqual(Object.fromEntries(query), {view:'logs', limit:'1000', kind:'decision', level:'WARNING', query:'Boom 1000'});
    assert.equal(options.headers.Authorization, 'Bearer mock-owner');
    assert.equal(element('logViewer').textContent,'newer\nolder');
    assert.match(element('logsStatus').textContent,/2 registros/);
    element('oracle-logout').click();
    assert.equal(element('logViewer').textContent,'Aguardando logs da VPS.');
});
