/**
 * Oracle Pro — Dashboard API Server
 * Express server que serve o frontend e expõe API REST para configuração.
 */

const express = require("express");
const cors = require("cors");
const fs = require("fs");
const path = require("path");
const { exec, spawn } = require("child_process");

const app = express();
const PORT = 3000;

// Caminhos
const CONFIG_PATH = path.join(__dirname, "..", "config", "settings.json");
const LOG_PATH = path.join(__dirname, "..", "logs", "oracle_pro.log");
const MAIN_PY = path.join(__dirname, "..", "main.py");

// Middlewares
app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, "public")));

// ═══════════════════════════ API: Configuração ══════════════════════════════

// GET /api/settings — Retorna configurações atuais
app.get("/api/settings", (req, res) => {
    try {
        const raw = fs.readFileSync(CONFIG_PATH, "utf-8");
        res.json(JSON.parse(raw));
    } catch (err) {
        res.status(500).json({ error: "Falha ao ler settings.json", detail: err.message });
    }
});

// PUT /api/settings — Salva configurações (merge com existente para não perder campos desconhecidos pelo frontend)
app.put("/api/settings", (req, res) => {
    try {
        const incoming = req.body;

        // Lê o arquivo atual para preservar campos que o frontend não conhece (ex: simulation)
        let existing = {};
        if (fs.existsSync(CONFIG_PATH)) {
            existing = JSON.parse(fs.readFileSync(CONFIG_PATH, "utf-8"));
        }

        // Backup antes de salvar
        const backupPath = CONFIG_PATH + `.bak.${Date.now()}`;
        if (fs.existsSync(CONFIG_PATH)) {
            fs.copyFileSync(CONFIG_PATH, backupPath);
        }

        // Merge profundo: campos do frontend atualizam, campos desconhecidos pelo frontend são preservados
        const merged = deepMerge(existing, incoming);

        // Garante que simulation nunca é removido (proteção extra)
        if (existing.simulation && !merged.simulation) {
            merged.simulation = existing.simulation;
        }

        fs.writeFileSync(CONFIG_PATH, JSON.stringify(merged, null, 4), "utf-8");
        res.json({ success: true, message: "Configurações salvas com sucesso." });
    } catch (err) {
        res.status(500).json({ error: "Falha ao salvar settings.json", detail: err.message });
    }
});

// PATCH /api/settings/:section — Atualiza uma seção específica
app.patch("/api/settings/:section", (req, res) => {
    try {
        const raw = fs.readFileSync(CONFIG_PATH, "utf-8");
        const config = JSON.parse(raw);
        const section = req.params.section;

        if (!(section in config)) {
            return res.status(400).json({ error: `Seção '${section}' não existe.` });
        }

        config[section] = deepMerge(config[section], req.body);
        fs.writeFileSync(CONFIG_PATH, JSON.stringify(config, null, 4), "utf-8");
        res.json({ success: true, section, data: config[section] });
    } catch (err) {
        res.status(500).json({ error: "Falha ao atualizar seção", detail: err.message });
    }
});

// ═══════════════════════════ API: Test Connection ═══════════════════════════

// POST /api/test-broker-connection — Testa conexão com um perfil de broker específico
app.post("/api/test-broker-connection", (req, res) => {
    const profile = req.body && req.body.profile ? req.body.profile : null;
    if (!profile) {
        return res.status(400).json({ success: false, error: "Informe o perfil do broker." });
    }

    const testScript = path.join(__dirname, "..", "test_connection.py");
    const proc = spawn("python", [testScript, "--broker", profile], {
        cwd: path.join(__dirname, ".."),
        timeout: 30000,
    });

    let stdout = "";
    let stderr = "";

    proc.stdout.on("data", (data) => { stdout += data.toString(); });
    proc.stderr.on("data", (data) => { stderr += data.toString(); });

    proc.on("close", (code) => {
        try {
            const result = JSON.parse(stdout);
            res.json(result);
        } catch (e) {
            res.status(500).json({
                success: false,
                error: stderr || stdout || "Falha ao executar teste de conexão.",
            });
        }
    });

    proc.on("error", (err) => {
        res.status(500).json({
            success: false,
            error: "Não foi possível executar o Python: " + err.message,
        });
    });
});

// POST /api/test-connection — Testa conexão com o MT5 usando credenciais salvas
app.post("/api/test-connection", (req, res) => {
    // Primeiro salva as configurações atuais (caso tenham sido editadas)
    if (req.body && Object.keys(req.body).length > 0) {
        try {
            const raw = fs.readFileSync(CONFIG_PATH, "utf-8");
            const config = JSON.parse(raw);
            config.mt5 = deepMerge(config.mt5, req.body);
            fs.writeFileSync(CONFIG_PATH, JSON.stringify(config, null, 4), "utf-8");
        } catch (e) { /* ignora erro de merge */ }
    }

    const testScript = path.join(__dirname, "..", "test_connection.py");
    const proc = spawn("python", [testScript], {
        cwd: path.join(__dirname, ".."),
        timeout: 30000,
    });

    let stdout = "";
    let stderr = "";

    proc.stdout.on("data", (data) => { stdout += data.toString(); });
    proc.stderr.on("data", (data) => { stderr += data.toString(); });

    proc.on("close", (code) => {
        try {
            const result = JSON.parse(stdout);
            res.json(result);
        } catch (e) {
            res.status(500).json({
                success: false,
                error: stderr || stdout || "Falha ao executar teste de conexão.",
            });
        }
    });

    proc.on("error", (err) => {
        res.status(500).json({
            success: false,
            error: "Não foi possível executar o Python: " + err.message,
        });
    });
});

// ═══════════════════════════ API: Logs ═══════════════════════════════════════

// GET /api/logs?lines=100 — Retorna últimas N linhas do log
app.get("/api/logs", (req, res) => {
    const maxLines = parseInt(req.query.lines) || 200;
    try {
        if (!fs.existsSync(LOG_PATH)) {
            return res.json({ lines: [], total: 0 });
        }
        const content = fs.readFileSync(LOG_PATH, "utf-8");
        const allLines = content.split("\n").filter(Boolean);
        const lines = allLines.slice(-maxLines);
        res.json({ lines, total: allLines.length });
    } catch (err) {
        res.status(500).json({ error: "Falha ao ler logs", detail: err.message });
    }
});

// DELETE /api/logs — Limpa o arquivo de log
app.delete("/api/logs", (req, res) => {
    try {
        fs.writeFileSync(LOG_PATH, "", "utf-8");
        res.json({ success: true, message: "Logs limpos." });
    } catch (err) {
        res.status(500).json({ error: "Falha ao limpar logs", detail: err.message });
    }
});

// ═══════════════════════════ API: Status do Bot ═════════════════════════════

let botProcess = null;
let currentMode = null; // "trade" | "train" | null

// Mata todos os processos python em execução (inclusive iniciados fora do dashboard)
function killAllPythonProcesses() {
    return new Promise((resolve) => {
        if (botProcess && !botProcess.killed) {
            botProcess.kill("SIGTERM");
            botProcess = null;
        }
        // Windows: força encerramento de todos python.exe rodando main.py
        exec('taskkill /F /IM python.exe /T 2>nul', () => {
            setTimeout(resolve, 1500); // aguarda MT5 liberar conexão
        });
    });
}

// GET /api/status — Status do sistema
app.get("/api/status", (req, res) => {
    const logExists = fs.existsSync(LOG_PATH);
    let lastActivity = null;
    if (logExists) {
        const stat = fs.statSync(LOG_PATH);
        lastActivity = stat.mtime.toISOString();
    }

    res.json({
        bot_running: botProcess !== null && !botProcess.killed,
        mode: currentMode,
        config_exists: fs.existsSync(CONFIG_PATH),
        log_exists: logExists,
        last_activity: lastActivity,
        pid: botProcess ? botProcess.pid : null,
    });
});

// POST /api/bot/start — Inicia o bot (trade) ou treinamento (train)
app.post("/api/bot/start", async (req, res) => {
    const mode = req.body.mode || "trade";

    // Modo treino: para TUDO antes de iniciar (evita bot operar durante treino)
    if (mode === "train" || mode === "train-synthetics") {
        console.log(`[DASHBOARD] Modo TREINO (${mode}): encerrando todos os processos python...`);
        await killAllPythonProcesses();
        console.log("[DASHBOARD] Processos encerrados. Iniciando treinamento em 1.5s...");
    } else {
        // Modo trade: só verifica processo gerenciado
        if (botProcess && !botProcess.killed) {
            return res.status(400).json({ error: "Bot já está operando. Pare-o primeiro." });
        }
    }

    const modeArgs = {
        "train": [MAIN_PY, "--train"],
        "train-synthetics": [MAIN_PY, "--train-synthetics"],
        "trade": [MAIN_PY],
    };
    const args = modeArgs[mode] || [MAIN_PY];
    currentMode = mode;

    botProcess = spawn("python", args, {
        cwd: path.join(__dirname, ".."),
        stdio: ["ignore", "pipe", "pipe"],
    });

    botProcess.stdout.on("data", (data) => {
        console.log(`[BOT] ${data.toString().trim()}`);
    });

    botProcess.stderr.on("data", (data) => {
        console.error(`[BOT ERR] ${data.toString().trim()}`);
    });

    botProcess.on("close", (code) => {
        if (currentMode === "train" || currentMode === "train-synthetics") {
            console.log(`[TREINO] ${currentMode} concluido (code=${code}). Clique em "Iniciar Trading" para operar.`);
        } else {
            console.log(`[BOT] Processo finalizado com código ${code}`);
        }
        botProcess = null;
        currentMode = null;
    });

    res.json({ success: true, message: `Bot iniciado em modo: ${mode}`, pid: botProcess.pid });
});

// POST /api/bot/stop — Para o bot
app.post("/api/bot/stop", (req, res) => {
    if (!botProcess || botProcess.killed) {
        return res.status(400).json({ error: "Bot não está em execução." });
    }
    botProcess.kill("SIGTERM");
    botProcess = null;
    res.json({ success: true, message: "Bot encerrado." });
});

// POST /api/switch-profile — Troca o perfil de trading
app.post("/api/switch-profile", async (req, res) => {
    const newProfile = req.body.profile;
    if (!newProfile) {
        return res.status(400).json({ error: "Informe o perfil (forex_metal_crypto ou synthetic)." });
    }

    try {
        const raw = fs.readFileSync(CONFIG_PATH, "utf-8");
        const config = JSON.parse(raw);

        // Verificar se perfil existe
        const profiles = config.trading_profiles?.profiles || {};
        if (!profiles[newProfile]) {
            return res.status(400).json({
                error: `Perfil '${newProfile}' não encontrado.`,
                available: Object.keys(profiles),
            });
        }

        // Parar bot se estiver rodando
        if (botProcess && !botProcess.killed) {
            console.log("[SWITCH PROFILE] Encerrando bot para trocar perfil...");
            botProcess.kill("SIGTERM");
            botProcess = null;
            await new Promise(r => setTimeout(r, 2000));
        }

        // Atualizar perfil ativo
        config.trading_profiles.active_profile = newProfile;
        fs.writeFileSync(CONFIG_PATH, JSON.stringify(config, null, 4), "utf-8");

        const profile = profiles[newProfile];
        console.log(`[SWITCH PROFILE] Perfil alterado para: ${newProfile}`);
        console.log(`[SWITCH PROFILE] Símbolos: ${profile.symbols.join(", ")}`);
        console.log(`[SWITCH PROFILE] Sintéticos: ${profile.enable_synthetics ? profile.symbols_synthetics.join(", ") : "desativados"}`);

        res.json({
            success: true,
            message: `Perfil alterado para ${newProfile}`,
            profile: newProfile,
            symbols: profile.symbols,
            synthetics_enabled: profile.enable_synthetics,
        });
    } catch (err) {
        res.status(500).json({ error: "Falha ao trocar perfil", detail: err.message });
    }
});

// ═══════════════════════════ API: Test Webhook n8n ═══════════════════════

// GET /api/positions — Consulta posições abertas e info da conta MT5
app.get("/api/positions", (req, res) => {
    const posScript = path.join(__dirname, "..", "get_positions.py");
    const proc = spawn("python", [posScript], {
        cwd: path.join(__dirname, ".."),
        timeout: 15000,
    });

    let stdout = "";
    let stderr = "";

    proc.stdout.on("data", (data) => { stdout += data.toString(); });
    proc.stderr.on("data", (data) => { stderr += data.toString(); });

    proc.on("close", (code) => {
        try {
            const result = JSON.parse(stdout);
            res.json(result);
        } catch (e) {
            res.status(500).json({
                success: false,
                error: stderr || stdout || "Falha ao consultar posições.",
            });
        }
    });

    proc.on("error", (err) => {
        res.status(500).json({
            success: false,
            error: "Não foi possível executar get_positions.py: " + err.message,
        });
    });
});

// POST /api/positions/:ticket/close — Fecha uma posição pelo ticket
app.post("/api/positions/:ticket/close", (req, res) => {
    const ticket = req.params.ticket;
    const closeScript = `
import json, sys, MetaTrader5 as mt5
sys.path.insert(0, '${path.join(__dirname, "..").replace(/\\/g, "/")}')
from config.config import load_settings
s = load_settings()
mt5.initialize(path=s.mt5.path, login=s.mt5.account, password=s.mt5.password, server=s.mt5.server, timeout=s.mt5.timeout_ms)
positions = mt5.positions_get(ticket=${ticket})
if not positions:
    print(json.dumps({"success": False, "error": "Posição não encontrada"}))
    mt5.shutdown()
    sys.exit()
p = positions[0]
close_type = mt5.ORDER_TYPE_SELL if p.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
tick = mt5.symbol_info_tick(p.symbol)
price = tick.bid if close_type == mt5.ORDER_TYPE_SELL else tick.ask
info = mt5.symbol_info(p.symbol)
fm = info.filling_mode if info else 0
fill = mt5.ORDER_FILLING_FOK if fm & 1 else (mt5.ORDER_FILLING_IOC if fm & 2 else mt5.ORDER_FILLING_RETURN)
req = {"action": mt5.TRADE_ACTION_DEAL, "symbol": p.symbol, "volume": p.volume, "type": close_type, "position": ${ticket}, "price": price, "deviation": s.trading.deviation, "magic": s.trading.magic_number, "comment": "Dashboard_Close", "type_time": mt5.ORDER_TIME_GTC, "type_filling": fill}
result = mt5.order_send(req)
ok = result and result.retcode == mt5.TRADE_RETCODE_DONE
print(json.dumps({"success": ok, "ticket": ${ticket}, "retcode": result.retcode if result else -1, "comment": result.comment if result else "Erro"}))
mt5.shutdown()
`;

    const proc = spawn("python", ["-c", closeScript], {
        cwd: path.join(__dirname, ".."),
        timeout: 15000,
    });

    let stdout = "";
    let stderr = "";

    proc.stdout.on("data", (data) => { stdout += data.toString(); });
    proc.stderr.on("data", (data) => { stderr += data.toString(); });

    proc.on("close", () => {
        try {
            res.json(JSON.parse(stdout));
        } catch (e) {
            res.status(500).json({ success: false, error: stderr || stdout || "Falha ao fechar posição." });
        }
    });
});

// POST /api/test-webhook — Dispara um evento de teste para o webhook do n8n
app.post("/api/test-webhook", async (req, res) => {
    try {
        const raw = fs.readFileSync(CONFIG_PATH, "utf-8");
        const config = JSON.parse(raw);
        const webhookUrl = req.body.url || config.orchestration.n8n_webhook_url;

        if (!webhookUrl) {
            return res.status(400).json({ success: false, error: "URL do webhook não configurada." });
        }

        const testPayload = {
            event: "HEARTBEAT",
            timestamp: new Date().toISOString(),
            data: {
                status: "online",
                test: true,
                message: "Teste de conectividade do Oracle Pro Dashboard",
                uptime: "00:00:00",
                open_positions: 0,
                balance: 0,
                has_alert: true
            }
        };

        const http = webhookUrl.startsWith("https") ? require("https") : require("http");
        const urlObj = new URL(webhookUrl);

        const result = await new Promise((resolve, reject) => {
            const postData = JSON.stringify(testPayload);
            const options = {
                hostname: urlObj.hostname,
                port: urlObj.port || (urlObj.protocol === "https:" ? 443 : 80),
                path: urlObj.pathname + urlObj.search,
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Content-Length": Buffer.byteLength(postData),
                },
                timeout: 10000,
            };

            const request = http.request(options, (response) => {
                let body = "";
                response.on("data", (chunk) => body += chunk);
                response.on("end", () => {
                    resolve({
                        status: response.statusCode,
                        statusMessage: response.statusMessage,
                        body: body.substring(0, 500),
                    });
                });
            });

            request.on("error", (err) => reject(err));
            request.on("timeout", () => {
                request.destroy();
                reject(new Error("Timeout: n8n não respondeu em 10s."));
            });

            request.write(postData);
            request.end();
        });

        const ok = result.status >= 200 && result.status < 300;
        res.json({
            success: ok,
            status: result.status,
            statusMessage: result.statusMessage,
            webhook_url: webhookUrl,
            payload_sent: testPayload.event,
            response_body: result.body,
            message: ok
                ? "n8n recebeu o webhook com sucesso!"
                : `n8n respondeu com status ${result.status}.`,
        });
    } catch (err) {
        res.json({
            success: false,
            error: err.message,
            hint: err.code === "ECONNREFUSED"
                ? "n8n não está rodando. Inicie-o com: n8n start"
                : err.code === "ENOTFOUND"
                    ? "URL do webhook inválida."
                    : "Verifique se o workflow está ativo no n8n."
        });
    }
});

// ═══════════════════════════ API: Validação ═════════════════════════════════

// POST /api/validate — Valida o JSON de configuração
app.post("/api/validate", (req, res) => {
    const config = req.body;
    const errors = [];

    // Validações básicas
    if (!config.mt5) errors.push("Seção 'mt5' ausente.");
    if (config.mt5 && !config.mt5.account) errors.push("Conta MT5 não configurada.");
    if (config.mt5 && !config.mt5.password) errors.push("Senha MT5 não configurada.");
    if (config.mt5 && !config.mt5.server) errors.push("Servidor MT5 não configurado.");
    if (!config.trading) errors.push("Seção 'trading' ausente.");
    if (!config.ai) errors.push("Seção 'ai' ausente.");
    if (!config.risk) errors.push("Seção 'risk' ausente.");
    if (config.risk && config.risk.max_risk_per_trade_pct > 5)
        errors.push("Risco por trade muito alto (>5%).");
    if (config.risk && config.risk.max_daily_loss_pct > 10)
        errors.push("Perda diária máxima muito alta (>10%).");

    res.json({
        valid: errors.length === 0,
        errors,
        warnings: config.mt5 && !config.mt5.path
            ? ["Caminho do MT5 não definido, usando padrão."]
            : [],
    });
});

// ═══════════════════════════ Fallback SPA ═══════════════════════════════════

app.get("*", (req, res) => {
    res.sendFile(path.join(__dirname, "public", "index.html"));
});

// ═══════════════════════════ Utils ═══════════════════════════════════════════

function deepMerge(target, source) {
    const output = { ...target };
    for (const key of Object.keys(source)) {
        if (
            source[key] &&
            typeof source[key] === "object" &&
            !Array.isArray(source[key]) &&
            target[key] &&
            typeof target[key] === "object"
        ) {
            output[key] = deepMerge(target[key], source[key]);
        } else {
            output[key] = source[key];
        }
    }
    return output;
}

// ═══════════════════════════ Start ═══════════════════════════════════════════

app.listen(PORT, () => {
    console.log("");
    console.log("  ╔══════════════════════════════════════════════╗");
    console.log("  ║     ORACLE PRO — Dashboard de Controle      ║");
    console.log(`  ║     http://localhost:${PORT}                    ║`);
    console.log("  ╚══════════════════════════════════════════════╝");
    console.log("");
    console.log(`  Config: ${CONFIG_PATH}`);
    console.log(`  Logs:   ${LOG_PATH}`);
    console.log("");
});
