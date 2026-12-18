(() => {
    const form = document.getElementById('oracle-login-form');
    const login = document.getElementById('oracle-login');
    const dashboard = document.getElementById('oracle-dashboard');
    const loginStatus = document.getElementById('oracle-login-status');
    const preferences = document.getElementById('quickConfig');
    const engineForm = document.getElementById('engine-settings');
    const get = (id) => document.getElementById(id);
    const currency = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'USD' });
    const amount = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 5 });
    const percent = new Intl.NumberFormat('pt-BR', { style: 'percent', maximumFractionDigits: 1 });
    const clock = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Manaus' });
    let accessToken = null;
    const paper = globalThis.createBtcLab?.(signOut);
    const capital = globalThis.createCapital?.(signOut);
    const performanceView = globalThis.createAiMonitor?.(signOut);
    const alerts = globalThis.createStrategyAlerts?.(signOut);
    const candidates = globalThis.createMarketModels?.(signOut);
    let mt5Poll = null;
    let controlState = null;
    let controlPending = false;
    let controlReading = false;
    let controlRevision = 0;
    let settingsDirty = false;
    let logsRequest = null;
    const profileName = { classic: 'Forex, Metais e Cripto', gold: 'Automatic Gold', forex: 'Forex', crypto: 'Cripto', synthetic: 'Sintéticos' };
    const markets = { gold: ['XAUUSD'], forex: ['EURUSD', 'GBPUSD', 'USDJPY'], crypto: ['BTCUSD'] };

    let goldRequest = null;
    async function refreshGold114() {
        const token = accessToken;
        if (!token || document.hidden || goldRequest || !get('page-autogold')?.classList.contains('active')) return;
        const controller = new AbortController();
        goldRequest = controller;
        const timeout = setTimeout(() => controller.abort(), 12000);
        const title = get('gold114-title'), reason = get('gold114-decision'), result = get('gold114-result');
        try {
            const res = await fetch('/ai/monitor?days=30', {cache:'no-store', redirect:'error',
                headers:{Authorization:'Bearer '+token}, signal:controller.signal});
            if (!res.ok) throw new Error();
            const {head} = await res.json();
            if (token !== accessToken) return;
            const row = head?.rows.find(r => r.symbol === 'XAUUSD');
            if (!row || head.stale) throw new Error();
            const gen = row.model === 'Individual Gen1.14-F30-075';
            title.textContent = gen ? 'Gen 1.14 · 1.5 F · XGBoost' : row.model || 'Modelo sem identificação';
            const detail = [row.source, row.reason].filter(Boolean).join(' · ');
            reason.textContent = clock.format(new Date(row.at * 1000)) + ' · ' +
                (row.expired ? 'Aguardando novo ciclo M5' : [row.side || 'Sem sinal', detail].filter(Boolean).join(' · '));
            const stats = row.n == null ? 'Histórico em conciliação' :
                [row.n + ' fechadas em 30 dias', currency.format(row.net) + ' líquidos'].join(' · ');
            result.textContent = (gen ? 'SELL acima de 0,75 ATR da mínima de 30 M5 · BUY por rompimento · ' : '') + stats;
        } catch {
            if (token === accessToken) {
                title.textContent = 'Modelo do motor';
                reason.textContent = 'Sem leitura recente do ouro. Confira o controle da demo e os logs.';
                result.textContent = '';
            }
        } finally {
            clearTimeout(timeout);
            goldRequest = null;
        }
    }
    function showPage(pageId) {
        const page = document.getElementById(`page-${pageId}`);
        const nav = dashboard.querySelector(`.nav-item[data-page="${pageId}"]`);
        if (!page || !nav) return;
        dashboard.querySelector('.page.active')?.classList.remove('active');
        dashboard.querySelector('.nav-item.active')?.classList.remove('active');
        page.classList.add('active');
        nav.classList.add('active');
        document.getElementById('pageTitle').textContent = nav.textContent.trim();
        get('mt5-demo-notice').hidden = ['btc-lab','capital','ai-monitor','alerts','candidates'].includes(pageId);
        if(pageId!=='candidates') candidates?.close();
        if (pageId !== 'ai-monitor') performanceView?.close();
        if (pageId !== 'capital') capital?.close();
        if (pageId === 'btc-lab') return paper?.open(accessToken);
        paper?.close();
        if (pageId === 'alerts') return alerts?.poll();
        if (pageId === 'candidates') return candidates?.open(accessToken);
        if (pageId === 'capital') return capital?.open(accessToken);
        if (pageId === 'ai-monitor') return performanceView?.open(accessToken);
        if (pageId === 'quantlab') return refreshLab();
        if (pageId !== 'logs' && pageId !== 'positions') refreshControl();
        if (pageId === 'autogold') refreshGold114();
        if (pageId === 'logs' || pageId === 'dashboard') refreshLogs();
        if (pageId === 'positions') refreshMt5();
    }

    function showTab(button) {
        const tab = document.getElementById(button.dataset.oracleTab);
        const card = button.closest('.card-body') || button.closest('.card');
        if (!tab || !card) return;
        button.closest('.tabs').querySelector('.tab.active')?.classList.remove('active');
        card.querySelector('.tab-content.active')?.classList.remove('active');
        button.classList.add('active');
        tab.classList.add('active');
    }

    let labRevision = 0;
    function clearLab() {
        labRevision++;
        get('lab-report').hidden = true;
        get('lab-report').removeAttribute('srcdoc');
        get('lab-status').textContent = '';
    }

    async function refreshLab() {
        clearLab();
        const revision = labRevision;
        const token = accessToken;
        if (!token) return;
        get('lab-status').textContent = 'Carregando estudo de risco…';
        try {
            const response = await fetch('/quantlab/risk', {
                headers: { Authorization: `Bearer ${token}` }, cache: 'no-store', redirect: 'error'
            });
            if (revision !== labRevision || token !== accessToken) return;
            if (response.status === 401) return signOut('Sessão expirada. Entre novamente.');
            if (response.status === 403) {
                get('lab-status').textContent = 'Relatório disponível apenas para o titular da conta demo.';
                return;
            }
            if (!response.ok || !response.headers.get('content-type')?.includes('text/html')) throw new Error();
            const html = await response.text();
            if (revision !== labRevision || token !== accessToken) return;
            get('lab-status').textContent = '';
            get('lab-report').srcdoc = html;
            get('lab-report').hidden = false;
        } catch {
            if (revision === labRevision && token === accessToken) {
                get('lab-status').textContent = 'Relatório indisponível. Confira a publicação do QuantLab e use Recarregar.';
            }
        }
    }

    function signOut(message = '') {
        goldRequest?.abort();
        for (const id of ['gold114-title','gold114-decision','gold114-result']) {
            if (get(id)) get(id).textContent = '';
        }
        accessToken = null;
        alerts?.close();
        candidates?.close();
        performanceView?.close();
        capital?.close();
        paper?.close();
        clearLab();
        clearInterval(mt5Poll);
        controlPending = false;
        controlReading = false;
        controlRevision++;
        settingsDirty = false;
        logsRequest?.controller.abort();
        logsRequest = null;
        get('logViewer').textContent = 'Aguardando logs da VPS.';
        get('logsStatus').textContent = '';
        get('dashboardLogs').textContent = 'Logs do motor indisponíveis.';
        setControl(null);
        get('bot-control-message').textContent = '';
        showMt5Status(false);
        preferences.replaceChildren();
        dashboard.hidden = true;
        login.hidden = false;
        loginStatus.textContent = message;
        form.reset();
    }

    function renderTrades(id, data, width, emptyMessage, unavailableMessage, columns) {
        const body = get(id);
        if (!Array.isArray(data) || data.length === 0) {
            const row = document.createElement('tr');
            const cell = row.insertCell();
            cell.colSpan = width;
            cell.style.cssText = 'padding:30px;text-align:center;color:var(--text-muted)';
            cell.textContent = Array.isArray(data) ? emptyMessage : unavailableMessage;
            body.replaceChildren(row);
            return;
        }
        body.replaceChildren(...data.map((trade) => {
            const row = document.createElement('tr');
            for (const value of columns(trade)) {
                const cell = row.insertCell();
                cell.style.padding = '10px 14px';
                if (value instanceof Node) cell.append(value);
                else cell.textContent = value;
            }
            return row;
        }));
    }

    function closeButton(position) {
        if (!position.managed) return '—';
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'btn btn-outline btn-sm';
        button.textContent = 'Fechar';
        button.dataset.closePosition = position.ticket;
        button.dataset.symbol = position.symbol;
        return button;
    }

    function showMt5Status(connected, data = {}) {
        const status = connected ? 'MT5 Demo conectado' : 'MT5 desconectado';
        get('statusText').textContent = status;
        get('statusDot').classList.toggle('online', connected);
        get('statStatus').textContent = status;
        get('statStatus').classList.toggle('text-success', connected);
        get('statStatus').classList.toggle('text-danger', !connected);
        const mode = data.execution_enabled ? 'Execução demo habilitada' : 'Monitoramento em modo de leitura';
        get('mt5-demo-notice').textContent = connected
            ? `Deriv-Demo · ${mode}. Saldo virtual ${currency.format(data.balance)}.`
            : 'Aguardando a conexão do MetaTrader 5.';
        get('mt5_server').value = connected ? data.server : '';
        get('connTestStatus').textContent = connected ? 'Deriv-Demo conectado.' : 'Terminal indisponível.';
        for (const [id, metric] of Object.entries({
            posBalance: 'balance', posEquity: 'equity', posProfit: 'profit', posFreeMargin: 'free_margin'
        })) {
            get(id).textContent = connected ? currency.format(data[metric]) : '—';
        }
        get('posCount').textContent = Array.isArray(data.positions) ? String(data.positions.length) : '';
        renderTrades('positionsBody', data.positions, 11, 'Nenhuma posição aberta.',
                     'Posições indisponíveis.', (position) => [
            position.ticket, position.symbol, position.type === 0 ? 'Compra' : 'Venda',
            amount.format(position.volume), amount.format(position.price_open), amount.format(position.price_current),
            amount.format(position.sl), amount.format(position.tp), currency.format(position.profit),
            clock.format(new Date(position.time * 1000)), closeButton(position)
        ]);
        renderTrades('dealsBody', data.deals, 12, 'Nenhuma operação recente.',
                     'Histórico indisponível.', (deal) => {
            const cashflows = [deal.profit, deal.swap, deal.commission, deal.fee];
            const net = cashflows.every(Number.isFinite) ? cashflows.reduce((total, value) => total + value, 0) : null;
            const amounts = [...cashflows, net].map((value) => Number.isFinite(value) ? currency.format(value) : '—');
            return [deal.ticket, deal.symbol, deal.type === 0 ? 'Compra' : 'Venda', amount.format(deal.volume),
                amount.format(deal.price), ...amounts, clock.format(new Date(deal.time * 1000)),
                ['Entrada', 'Saída', 'Reversão', 'Saída'][deal.entry] ?? '—'];
        });
    }

    function selectable(field, available, selected, match) {
        const options = [...new Set([...selected, ...available.filter(match)])];
        field.replaceChildren(...options.map((symbol) => new Option(
            available.includes(symbol) ? symbol : `${symbol} · indisponível`, symbol, false, selected.includes(symbol)
        )));
    }

    function renderSettings(config, available) {
        for (const key of ['mode', 'timeframe', 'lot', 'daily_loss', 'risk', 'gold_risk', 'synthetic_risk', 'per_symbol', 'total', 'start', 'end']) {
            engineForm.elements.namedItem(key).value = config[key];
        }
        for (const key of ['breakeven', 'trailing', 'gold_mode']) {
            engineForm.elements.namedItem(key).checked = config[key];
        }
        selectable(engineForm.elements.namedItem('symbols'), available, config.symbols, (s) => !s.endsWith(' Index'));
        selectable(engineForm.elements.namedItem('synthetics'), available, config.synthetics, (s) => s.endsWith(' Index'));
    }

    function renderForexTraining(report, training) {
        const state = get('forex-training-state');
        let message = report
            ? `${report.candles.toLocaleString('pt-BR')} velas M5 · acurácia balanceada fora do treino · candidato ${report.job}.`
            : 'Aguardando o primeiro treino conjunto de EURUSD, GBPUSD e USDJPY.';
        if (training?.symbol === 'FOREX' && training.state === 'running') {
            message = training.working_symbol ? `Processando ${training.working_symbol} no treino conjunto…`
                                             : 'Treinando o modelo conjunto de Forex…';
        } else if (training?.symbol === 'FOREX' && training.state === 'failed') {
            message = 'O último treino de Forex falhou. Você pode tentar novamente.';
        }
        if (state.textContent !== message) state.textContent = message;
        get('forex-training-table').hidden = !report?.pairs;
        if (report?.pairs && get('forex-training-results').dataset.job !== report.job) {
            const results = get('forex-training-results');
            results.replaceChildren(...Object.entries(report.pairs).map(([symbol, pair]) => {
                const row = document.createElement('tr');
                for (const value of [symbol, pair.test_samples.toLocaleString('pt-BR'),
                    percent.format(pair.baseline.balanced_accuracy), percent.format(pair.candidate.balanced_accuracy)]) {
                    const cell = row.insertCell();
                    cell.textContent = value;
                    cell.style.padding = '7px 0';
                }
                return row;
            }));
            results.dataset.job = report.job;
        }
    }

    async function refreshMt5() {
        refreshGold114();
        const token = accessToken;
        if (!token) return;
        try {
            const response = await fetch('/mt5/demo/status', {
                headers: { Authorization: `Bearer ${token}` },
                cache: 'no-store',
                signal: AbortSignal.timeout(8000)
            });
            if (accessToken !== token) return;
            if (response.status === 401) return signOut('Sua sessão expirou. Entre novamente.');
            if (!response.ok) throw new Error();
            const data = await response.json();
            if (accessToken === token) showMt5Status(data.connected === true, data);
        } catch {
            if (accessToken === token) showMt5Status(false);
        }
    }

    function setControl(data) {
        controlState = data;
        const training = data?.training;
        const busy = training?.state === 'running';
        const config = data?.settings;
        const available = data?.available || [];
        get('btnStop').disabled = controlPending || !data || data.paused;
        get('btnStartTrade').disabled = controlPending || !data?.connected || !data.paused || busy;
        get('btnStartTrain').disabled = controlPending || !data?.connected || !available.includes('BTCUSD') || busy;
        get('engine-fields').disabled = controlPending || !config;
        get('bot-running-state').textContent = !data ? 'Controle da VPS indisponível.'
            : data.paused ? 'Bot pausado · novas ordens bloqueadas.'
            : data.execution_enabled && data.running ? 'Motor original ativo na Deriv Demo.'
            : data.execution_enabled ? 'Iniciando o motor na VPS…'
            : data.connected ? 'MT5 conectado · execução demo indisponível.' : 'Aguardando o MT5 remoto.';
        if (config) {
            if (!settingsDirty) renderSettings(config, available);
            get('statSymbol').textContent = (data.active_symbols || []).join(' · ') || '—';
            get('statTimeframe').textContent = config.timeframe;
            get('statRisk').textContent = percent.format(config.risk / 100);
            renderPreferences(config);
        }
        for (const button of dashboard.querySelectorAll('[data-market-start]')) {
            const market = button.dataset.marketStart;
            const symbols = (markets[market] || config?.synthetics || []).filter((symbol) => available.includes(symbol));
            const selected = Boolean(data && !data.paused && (config?.mode === market ||
                (market === 'gold' && config?.mode === 'classic' && config.gold_mode && data.active_symbols?.includes('XAUUSD'))));
            const active = Boolean(selected && data.connected && data.execution_enabled && data.running);
            button.disabled = controlPending || !data?.connected || !symbols.length || busy || selected;
            get(`page-${market === 'gold' ? 'autogold' : market === 'synthetic' ? 'synthetics' : market}`)
                .querySelector('[data-market-status]').textContent = active
                    ? `Ativo · ${symbols.join(' · ')}` : selected && !data.connected
                    ? 'Perfil selecionado · MT5 desconectado.' : selected && !data.execution_enabled
                    ? 'Perfil selecionado · execução demo indisponível no MT5.' : selected
                    ? 'Iniciando o motor na VPS…' : symbols.length
                    ? `Disponíveis na Deriv Demo · ${symbols.join(' · ')}` : 'Aguardando ativos da Deriv Demo.';
        }
        for (const button of dashboard.querySelectorAll('[data-market-pause]')) button.disabled = get('btnStop').disabled;
        for (const button of dashboard.querySelectorAll('[data-market-train]')) {
            const action = button.dataset.marketTrain;
            const eligible = action === 'train_forex' ? markets.forex.every((symbol) => available.includes(symbol))
                : action === 'train' ? available.includes(button.dataset.marketSymbol || 'BTCUSD')
                : config?.synthetics.some((symbol) => available.includes(symbol));
            button.disabled = controlPending || !data?.connected || busy || !eligible;
        }
        renderForexTraining(data?.forex_training, training);
        for (const market of ['gold', 'forex']) {
            const model = data?.[`${market}_model`];
            const selectedJob = model?.selected_job;
            const found = model?.candidate;
            get(`${market}-model-state`).textContent = !model ? 'Aguardando a seleção da VPS.' : selectedJob
                ? `Modelo selecionado · candidato ${selectedJob}` : 'Modelo selecionado · original';
            dashboard.querySelector(`[data-model-market="${market}"][data-model-choice="candidate"]`).disabled =
                controlPending || busy || !found || selectedJob === found.job;
            dashboard.querySelector(`[data-model-market="${market}"][data-model-choice="original"]`).disabled =
                controlPending || busy || !selectedJob;
        }
        const candidate = data?.gold_model?.candidate;
        get('gold-model-validation').textContent = candidate
            ? `Validação em ${candidate.test_samples} amostras · original ${percent.format(candidate.baseline.balanced_accuracy)}, candidato ${percent.format(candidate.candidate.balanced_accuracy)} de acurácia balanceada.`
            : 'Nenhum candidato de XAUUSD disponível.';

        let message = '';
        if (busy) {
            const symbol = training.symbol || 'BTCUSD';
            message = training.stage === 'training' ? `Treinando o modelo de ${symbol}…` : `Coletando o histórico de ${symbol}…`;
        } else if (training?.state === 'complete') {
            message = `Modelo candidato salvo. Acurácia balanceada em ${training.test_samples} amostras de teste — ` +
                `ativo ${percent.format(training.baseline.balanced_accuracy)}, candidato ${percent.format(training.candidate.balanced_accuracy)}.`;
        } else if (training?.state === 'failed') {
            message = 'O último treino falhou. Você pode iniciar outro treino.';
        }
        get('bot-training-state').textContent = message;
    }

    async function refreshControl(action, payload = {}, messageNode = get('bot-control-message')) {
        const token = accessToken;
        if (!token || controlPending || (!action && controlReading)) return;
        const revision = action ? ++controlRevision : controlRevision;
        if (action) {
            controlPending = true;
            setControl(controlState);
            messageNode.textContent = 'Enviando comando à VPS…';
        } else {
            controlReading = true;
        }
        let next = controlState;
        try {
            const headers = { Authorization: `Bearer ${token}` };
            const options = { headers, cache: 'no-store', signal: AbortSignal.timeout(18000) };
            if (action) {
                headers['Content-Type'] = 'application/json';
                options.method = 'POST';
                options.body = JSON.stringify({ action, ...payload });
            }
            const response = await fetch('/mt5/demo/control', options);
            if (accessToken !== token || revision !== controlRevision) return;
            if (response.status === 401) return signOut('Sua sessão expirou. Entre novamente.');
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || 'Controle da VPS indisponível.');
            if (action !== 'close') next = data;
            if (action === 'save') {
                settingsDirty = false;
                messageNode.textContent = 'Configurações salvas no motor.';
            } else if (action === 'close') {
                messageNode.textContent = data.closed ? 'Posição demo encerrada.' : 'Fechamento parcial confirmado.';
            } else if (action === 'gold_model' || action === 'forex_model') {
                const nextStep = action === 'gold_model' ? 'Use Iniciar Ouro.' : 'Use Iniciar Forex ou, se já estiver no perfil combinado, Retomar Demo.';
                const selected = payload.choice === 'candidate' ? 'Candidato selecionado.' : 'Modelo original selecionado.';
                messageNode.textContent = `${selected} ${nextStep}`;
            } else if (action) {
                messageNode.textContent = action === 'pause' ? 'Bot pausado.' : action === 'resume' ? 'Retomada solicitada.' : 'Treinamento solicitado. O bot fica pausado durante o treino.';
            }
        } catch (error) {
            if (accessToken !== token || revision !== controlRevision) return;
            if (!action) next = null;
            if (action || error.message.includes('titular')) messageNode.textContent = error.message;
        } finally {
            if (accessToken === token) {
                if (action) controlPending = false;
                else controlReading = false;
                if (revision === controlRevision) setControl(next);
            }
        }
        if (action && accessToken === token) {
            refreshMt5();
            if (action === 'close') setTimeout(refreshMt5, 16000);
        }
    }

    function refreshVisibleControl() {
        if (get('page-logs').classList.contains('active')) return get('logsLive').checked ? refreshLogs() : undefined;
        if (get('page-dashboard').classList.contains('active')) return Promise.all([refreshControl(), refreshLogs()]);
        return refreshControl();
    }

    function renderPreferences(data) {
        const title = document.createElement('p');
        title.className = 'oracle-pref-title';
        title.textContent = 'Configuração ativa na VPS';
        preferences.replaceChildren(title);
        for (const [label, value] of [
            ['Perfil', profileName[data.mode]],
            ['Janela de negociação', `${data.start}–${data.end} (Manaus)`],
            ['Limite de perda diária', percent.format(data.daily_loss / 100)]
        ]) {
            const row = document.createElement('p');
            row.className = 'oracle-pref';
            const name = document.createElement('span');
            name.textContent = label;
            const displayed = document.createElement('strong');
            displayed.textContent = value ?? '—';
            row.append(name, displayed);
            preferences.append(row);
        }
    }

    async function refreshLogs() {
        const token = accessToken;
        const full = get('page-logs').classList.contains('active');
        if (!token || (!full && !get('page-dashboard').classList.contains('active'))) return;
        const query = new URLSearchParams({ view: 'logs', limit: full ? get('logLimit').value : '8' });
        if (full) {
            query.set('kind', get('logKind').value);
            query.set('level', get('logFilter').value);
            query.set('query', get('logQuery').value.trim());
        }
        const key = query.toString();
        if (logsRequest?.key === key) return;
        logsRequest?.controller.abort();
        const pending = { key, controller: new AbortController() };
        logsRequest = pending;
        try {
            const response = await fetch(`/mt5/demo/control?${key}`, {
                headers: { Authorization: `Bearer ${token}` },
                cache: 'no-store', signal: pending.controller.signal
            });
            if (accessToken !== token || logsRequest !== pending) return;
            if (response.status === 401) return signOut('Sua sessão expirou. Entre novamente.');
            if (!response.ok) throw new Error();
            const data = await response.json();
            if (accessToken !== token || logsRequest !== pending) return;
            if (!Array.isArray(data.logs)) throw new Error();
            const viewer = get(full ? 'logViewer' : 'dashboardLogs');
            const text = data.logs.slice().reverse().join('\n') || 'Nenhum registro para os filtros selecionados.';
            if (viewer.textContent !== text) viewer.textContent = text;
            if (full) get('logsStatus').textContent = `${data.logs.length} registros · mais recentes primeiro`;
            else viewer.style.whiteSpace = 'pre-wrap';
        } catch {
            if (accessToken === token && logsRequest === pending) {
                get(full ? 'logsStatus' : 'dashboardLogs').textContent = 'Logs indisponíveis. Use Atualizar para tentar novamente.';
            }
        } finally {
            if (logsRequest === pending) logsRequest = null;
        }
    }

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const submit = form.querySelector('button[type="submit"]');
        submit.disabled = true;
        loginStatus.textContent = '';
        try {
            const response = await fetch('/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(Object.fromEntries(new FormData(form)))
            });
            const result = await response.json();
            if (!response.ok || !result.access_token) {
                throw new Error(result.error || 'Não foi possível entrar.');
            }
            accessToken = result.access_token;
            form.reset();
            const hash=globalThis.location?.hash;
            alerts?.open(accessToken);
            showPage(({'#ia':'ai-monitor','#capital':'capital','#quantlab':'btc-lab','#alertas':'alerts','#modelos':'candidates'})[hash]||'dashboard');
            login.hidden = true;
            dashboard.hidden = false;
            mt5Poll = setInterval(() => {
                if (get('page-alerts').classList.contains('active')) return;
                if (get('page-candidates').classList.contains('active')) return candidates?.poll();
                if (get('page-ai-monitor').classList.contains('active')) return performanceView?.poll();
                if (get('page-capital').classList.contains('active')) return capital?.poll();
                if (get('page-btc-lab').classList.contains('active')) return paper?.poll();
                return Promise.all([refreshMt5(), refreshVisibleControl()]);
            },15000);
            await refreshMt5();
        } catch (error) {
            loginStatus.textContent = error.message || 'Não foi possível entrar.';
        } finally {
            submit.disabled = false;
        }
    });

    dashboard.addEventListener('click', (event) => {
        const page = event.target.closest('[data-oracle-page]');
        if (page) showPage(page.dataset.oraclePage);
        const tab = event.target.closest('[data-oracle-tab]');
        if (tab) showTab(tab);
        const start = event.target.closest('[data-market-start]');
        const pause = event.target.closest('[data-market-pause]');
        const train = event.target.closest('[data-market-train]');
        const model = event.target.closest('[data-model-market]');
        if (start || pause || train) {
            const button = start || pause || train;
            const payload = start ? { mode: start.dataset.marketStart } : train?.dataset.marketSymbol ? { symbol: train.dataset.marketSymbol } : {};
            refreshControl(start ? 'resume' : train ? train.dataset.marketTrain : 'pause', payload,
                           button.closest('.card-body').querySelector('[data-market-message]'));
        }
        if (model) {
            refreshControl(`${model.dataset.modelMarket}_model`, { choice: model.dataset.modelChoice },
                           model.closest('.card-body').querySelector('[data-market-message]'));
        }
        const close = event.target.closest('[data-close-position]');
        if (close && window.confirm(`Fechar a posição demo de ${close.dataset.symbol} pelo preço de mercado?`)) {
            refreshControl('close', { ticket: Number(close.dataset.closePosition) }, get('position-message'));
        }
    });
    engineForm.addEventListener('input', () => { settingsDirty = true; });
    engineForm.addEventListener('submit', (event) => {
        event.preventDefault();
        const data = new FormData(engineForm);
        const settings = Object.fromEntries(data);
        for (const key of ['lot', 'daily_loss', 'risk', 'gold_risk', 'synthetic_risk', 'per_symbol', 'total']) settings[key] = Number(data.get(key));
        for (const key of ['symbols', 'synthetics']) settings[key] = data.getAll(key);
        for (const key of ['breakeven', 'trailing', 'gold_mode']) settings[key] = data.has(key);
        refreshControl('save', { settings }, get('engine-settings-message'));
    });
    document.getElementById('oracle-logout').addEventListener('click', () => signOut());
    get('btnTestConn').addEventListener('click', refreshMt5);
    get('refreshPositions').addEventListener('click', refreshMt5);
    get('btnStop').addEventListener('click', () => refreshControl('pause'));
    get('btnStartTrade').addEventListener('click', () => refreshControl('resume'));
    get('btnStartTrain').addEventListener('click', () => refreshControl('train'));
    get('logsFilters').addEventListener('submit', (event) => { event.preventDefault(); refreshLogs(); });
    for (const id of ['logFilter', 'logKind', 'logLimit']) get(id).addEventListener('change', refreshLogs);
    get('logsLive').addEventListener('change', (event) => { if (event.target.checked) refreshLogs(); });
    get('oracle-refresh').addEventListener('click', () => {
        alerts?.poll();
        if (get('page-alerts').classList.contains('active')) return;
        if (get('page-candidates').classList.contains('active')) return candidates?.poll();
        if (get('page-ai-monitor').classList.contains('active')) return performanceView?.poll(true);
        if (get('page-capital').classList.contains('active')) return capital?.poll();
        if (get('page-btc-lab').classList.contains('active')) return paper?.poll();
        if (get('page-quantlab').classList.contains('active')) return refreshLab();
        return Promise.all([refreshMt5(), refreshControl(), refreshLogs()]);
    });
})();
