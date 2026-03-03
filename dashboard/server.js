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

// PUT /api/settings — Salva configurações (todo o JSON)
app.put("/api/settings", (req, res) => {
    try {
        const data = req.body;
        // Backup antes de salvar
        const backupPath = CONFIG_PATH + `.bak.${Date.now()}`;
        if (fs.existsSync(CONFIG_PATH)) {
            fs.copyFileSync(CONFIG_PATH, backupPath);
        }
        fs.writeFileSync(CONFIG_PATH, JSON.stringify(data, null, 4), "utf-8");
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
        config_exists: fs.existsSync(CONFIG_PATH),
        log_exists: logExists,
        last_activity: lastActivity,
        pid: botProcess ? botProcess.pid : null,
    });
});

// POST /api/bot/start — Inicia o bot
app.post("/api/bot/start", (req, res) => {
    if (botProcess && !botProcess.killed) {
        return res.status(400).json({ error: "Bot já está em execução." });
    }

    const mode = req.body.mode || "trade"; // "trade" | "train"
    const args = mode === "train" ? [MAIN_PY, "--train"] : [MAIN_PY];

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
        console.log(`[BOT] Processo finalizado com código ${code}`);
        botProcess = null;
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
