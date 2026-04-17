/**
 * Oracle Pro — Dashboard Frontend Application
 * Lógica de UI, comunicação com API e gerenciamento de estado.
 */

// ═══════════════════════════ State ═══════════════════════════════════════════

let currentSettings = null;
let allLogLines = [];

// ═══════════════════════════ Init ════════════════════════════════════════════

document.addEventListener("DOMContentLoaded", async () => {
    await loadSettings();
    await loadLogs();
    await checkStatus();
    // Carregar perfil ativo
    const activeProfile = currentSettings?.trading_profiles?.active_profile || "forex_metal_crypto";
    document.getElementById("activeProfileName").textContent = activeProfile;
    updateProfileButtons(activeProfile);
    setInterval(checkStatus, 15000);
    setInterval(loadLogs, 30000);
});

function updateProfileButtons(profileId) {
    const btnForex = document.getElementById("btnProfileForex");
    const btnSynth = document.getElementById("btnProfileSynthetic");
    if (btnForex && btnSynth) {
        btnForex.style.borderColor = profileId === "forex_metal_crypto" ? "#3b82f6" : "#1e293b";
        btnForex.style.color = profileId === "forex_metal_crypto" ? "#3b82f6" : "#94a3b8";
        btnSynth.style.borderColor = profileId === "synthetic" ? "#8b5cf6" : "#1e293b";
        btnSynth.style.color = profileId === "synthetic" ? "#8b5cf6" : "#94a3b8";
    }
}

// ═══════════════════════════ Navigation ══════════════════════════════════════

function showPage(pageId) {
    // Desativa todas as páginas
    document.querySelectorAll(".page").forEach((p) => p.classList.remove("active"));
    document.querySelectorAll(".nav-item").forEach((n) => n.classList.remove("active"));

    // Ativa a página selecionada
    const page = document.getElementById("page-" + pageId);
    if (page) page.classList.add("active");

    const navItem = document.querySelector(`.nav-item[data-page="${pageId}"]`);
    if (navItem) navItem.classList.add("active");

    // Atualiza título no header
    const titles = {
        dashboard: "Dashboard",
        settings: "Configurações",
        logs: "Logs do Sistema",
        positions: "Posições & Ordens",
        control: "Controle do Bot",
        synthetics: "Sintéticos (Boom/Crash & Volatility)",
    };
    document.getElementById("pageTitle").textContent = titles[pageId] || pageId;

    // Recarrega logs ao acessar
    if (pageId === "logs") loadLogs();
    if (pageId === "control") runChecklist();
    if (pageId === "positions") loadPositions();
}

// ═══════════════════════════ Tabs ════════════════════════════════════════════

function switchTab(tabEl, contentId) {
    tabEl.closest(".tabs").querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    tabEl.classList.add("active");

    const parent = tabEl.closest(".card-body") || tabEl.closest(".card");
    parent.querySelectorAll(".tab-content").forEach((c) => c.classList.remove("active"));
    document.getElementById(contentId).classList.add("active");
}

// ═══════════════════════════ Presets de Estratégia ═══════════════════════════

let activeProfile = "pro"; // perfil ativo (persistido em settings.json)
let presetMacroTimeframe = null; // macro_timeframe do preset ativo

const PRESETS = {
    conservador: {
        label: "🛡️ Conservador",
        badgeClass: "badge-success",
        description: "Trend Following em H1. Poucos trades de altíssima qualidade, SL 1.5× ATR, R:R 2:1. Máx 3 posições. Para preservação de capital.",
        symbols: ["XAUUSD", "EURUSD", "GBPUSD", "USDJPY", "BTCUSD"],
        trading: {
            timeframe: "H1",
            lot_size: 0.10,
            deviation: 10,
            max_positions_per_symbol: 1,
            max_positions_total: 3,
            allowed_hours: { start: "09:00", end: "17:00" },
        },
        ai: { adaptive: { trend_threshold: 0.50, macro_timeframe: "H4", macro_trend_filter: true } },
        risk: {
            max_risk_per_trade_pct: 1.0,
            max_daily_loss_pct: 3,
            atr_sl_multiplier: 1.5,
            atr_tp_multiplier: 3.0,
            breakeven_enabled: true,
            breakeven_activation_pct: 1.0,
            trailing_stop: { enabled: true, activation_pct: 1.5, step_pct: 0.4 },
        },
        thresholds: { prob_offset: 0.06, min_confidence: 0.40, ranging_confidence: 0.50, min_rr: 2.0 },
    },
    moderado: {
        label: "⚖️ Moderado",
        badgeClass: "badge-warning",
        description: "Swing Trading em M15. Equilíbrio entre frequência e qualidade. SL 1.8× ATR, R:R 1.7:1. Máx 5 posições. Cooldown automático de 45min.",
        symbols: ["XAUUSD", "EURUSD", "GBPUSD", "USDJPY", "BTCUSD"],
        trading: {
            timeframe: "M15",
            lot_size: 0.10,
            deviation: 10,
            max_positions_per_symbol: 1,
            max_positions_total: 5,
            allowed_hours: { start: "08:00", end: "22:00" },
        },
        ai: { adaptive: { trend_threshold: 0.25, macro_timeframe: "H1", macro_trend_filter: true } },
        risk: {
            max_risk_per_trade_pct: 1.5,
            max_daily_loss_pct: 4,
            atr_sl_multiplier: 1.8,
            atr_tp_multiplier: 3.0,
            breakeven_enabled: true,
            breakeven_activation_pct: 1.0,
            trailing_stop: { enabled: true, activation_pct: 1.2, step_pct: 0.3 },
        },
        thresholds: { prob_offset: 0.04, min_confidence: 0.25, ranging_confidence: 0.32, min_rr: 1.5 },
    },
    agressivo: {
        label: "🔥 Agressivo",
        badgeClass: "badge-danger",
        description: "Scalping em M5. Trades frequentes com filtros de qualidade. SL 1.8× ATR, R:R 1.2:1. 2 posições/símbolo, máx 8. Configuração otimizada e testada.",
        symbols: ["XAUUSD", "EURUSD", "GBPUSD", "USDJPY", "BTCUSD"],
        trading: {
            timeframe: "M5",
            lot_size: 0.10,
            deviation: 10,
            max_positions_per_symbol: 2,
            max_positions_total: 8,
            allowed_hours: { start: "09:05", end: "03:55" },
        },
        ai: { adaptive: { trend_threshold: 0.15, macro_timeframe: "H1", macro_trend_filter: true } },
        risk: {
            max_risk_per_trade_pct: 1.5,
            max_daily_loss_pct: 5,
            atr_sl_multiplier: 1.8,
            atr_tp_multiplier: 2.5,
            breakeven_enabled: true,
            breakeven_activation_pct: 1.0,
            trailing_stop: { enabled: true, activation_pct: 1.5, step_pct: 0.4 },
        },
        thresholds: { prob_offset: 0.03, min_confidence: 0.18, ranging_confidence: 0.22, min_rr: 1.2 },
    },
};

// ═══════════════════════════ Lock / Unlock Fields ═══════════════════════════

// IDs dos campos que SÃO editáveis mesmo em modo preset (não-Pro)
const ALWAYS_EDITABLE = [
    "trading_lot_size",
    "trading_hours_start", "trading_hours_end",
    "mt5_account", "mt5_password", "mt5_server", "mt5_path", "mt5_timeout_ms",
];

function lockFieldsForPreset() {
    document.querySelectorAll("#page-settings input, #page-settings select").forEach(el => {
        if (ALWAYS_EDITABLE.includes(el.id)) return;
        el.disabled = true;
        el.style.opacity = "0.6";
    });
    // Show lock notice
    let notice = document.getElementById("presetLockNotice");
    if (!notice) {
        notice = document.createElement("div");
        notice.id = "presetLockNotice";
        notice.style.cssText = "padding:10px 16px;background:rgba(255,193,7,0.1);border:1px solid var(--warning);border-radius:8px;margin-top:10px;font-size:12px;color:var(--warning);";
        notice.innerHTML = "🔒 <b>Campos bloqueados</b> — Neste perfil apenas a <b>lotagem</b> e <b>conexão MT5</b> são editáveis. Use o modo <b>🧪 Pro</b> para controle total.";
        document.getElementById("presetDescription").parentNode.appendChild(notice);
    }
    notice.style.display = "block";
}

function unlockAllFields() {
    document.querySelectorAll("#page-settings input, #page-settings select").forEach(el => {
        el.disabled = false;
        el.style.opacity = "1";
    });
    const notice = document.getElementById("presetLockNotice");
    if (notice) notice.style.display = "none";
}

function applyPreset(presetName) {
    // ── Pro mode: just unlock everything ──
    if (presetName === "pro") {
        activeProfile = "pro";
        presetMacroTimeframe = null;
        unlockAllFields();

        const badge = document.getElementById("currentPresetBadge");
        badge.textContent = "🧪 Pro";
        badge.className = "badge badge-primary";

        const desc = document.getElementById("presetDescription");
        desc.textContent = "Controle total. Todos os parâmetros são editáveis: IA, Gestão de Risco, Timeframes, etc.";
        desc.style.display = "block";

        highlightPresetButton("pro");
        toast("Modo Pro ativado! Todos os campos desbloqueados.", "success");
        return;
    }

    // ── Standard presets ──
    const preset = PRESETS[presetName];
    if (!preset) return;

    if (!confirm(`Aplicar o perfil "${preset.label}"?\n\n${preset.description}\n\nIsso vai alterar Símbolos, Trading, IA e Gestão de Risco.\nClique em "Salvar Tudo" depois para confirmar.`)) return;

    activeProfile = presetName;
    presetMacroTimeframe = preset.ai.adaptive.macro_timeframe;

    // Símbolos — seleciona apenas os do preset
    if (preset.symbols) {
        const symSelect = document.getElementById("trading_symbols");
        Array.from(symSelect.options).forEach(opt => {
            opt.selected = preset.symbols.includes(opt.value);
        });
    }

    // Trading
    setVal("trading_timeframe", preset.trading.timeframe);
    setVal("trading_lot_size", preset.trading.lot_size);
    setVal("trading_deviation", preset.trading.deviation);
    setVal("trading_max_positions_per_symbol", preset.trading.max_positions_per_symbol);
    setVal("trading_max_positions_total", preset.trading.max_positions_total);
    setVal("trading_hours_start", preset.trading.allowed_hours.start);
    setVal("trading_hours_end", preset.trading.allowed_hours.end);

    // AI Adaptive
    setVal("ai_adaptive_trend_threshold", preset.ai.adaptive.trend_threshold);

    // Risk
    setVal("risk_max_risk_per_trade_pct", preset.risk.max_risk_per_trade_pct);
    setVal("risk_max_daily_loss_pct", preset.risk.max_daily_loss_pct);
    setVal("risk_atr_sl_multiplier", preset.risk.atr_sl_multiplier);
    setVal("risk_atr_tp_multiplier", preset.risk.atr_tp_multiplier);
    setChecked("risk_breakeven_enabled", preset.risk.breakeven_enabled);
    setVal("risk_breakeven_activation_pct", preset.risk.breakeven_activation_pct);
    setChecked("risk_trailing_enabled", preset.risk.trailing_stop.enabled);
    setVal("risk_trailing_activation_pct", preset.risk.trailing_stop.activation_pct);
    setVal("risk_trailing_step_pct", preset.risk.trailing_stop.step_pct);

    // Signal Thresholds
    setVal("ai_signal_prob_offset", preset.thresholds.prob_offset);
    setVal("ai_signal_min_confidence", preset.thresholds.min_confidence);
    setVal("ai_signal_ranging_confidence", preset.thresholds.ranging_confidence);
    setVal("ai_signal_min_rr", preset.thresholds.min_rr);

    // Update badge
    const badge = document.getElementById("currentPresetBadge");
    badge.textContent = preset.label;
    badge.className = `badge ${preset.badgeClass}`;

    // Show description
    const desc = document.getElementById("presetDescription");
    desc.textContent = preset.description;
    desc.style.display = "block";

    highlightPresetButton(presetName);
    lockFieldsForPreset();

    toast(`Perfil "${preset.label}" aplicado! Clique em "Salvar Tudo" para confirmar.`, "success");
}

function highlightPresetButton(name) {
    ["presetConservador", "presetModerado", "presetAgressivo", "presetPro"].forEach(id => {
        const btn = document.getElementById(id);
        if (btn) btn.style.opacity = "0.5";
    });
    const capitalName = name.charAt(0).toUpperCase() + name.slice(1);
    const activeBtn = document.getElementById("preset" + capitalName);
    if (activeBtn) activeBtn.style.opacity = "1";
}

// ═══════════════════════════ Settings CRUD ═══════════════════════════════════

async function loadSettings() {
    try {
        const resp = await fetch("/api/settings");
        if (!resp.ok) throw new Error("Falha ao carregar");
        currentSettings = await resp.json();
        populateForm(currentSettings);
        updateDashboardStats(currentSettings);
        updateQuickConfig(currentSettings);
    } catch (err) {
        toast("Erro ao carregar configurações: " + err.message, "error");
    }
}

async function saveSettings() {
    try {
        const data = collectForm();
        // Validar antes de salvar
        const valResp = await fetch("/api/validate", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data),
        });
        const validation = await valResp.json();

        if (!validation.valid) {
            toast("Erros de validação:\n" + validation.errors.join("\n"), "error");
            // Still allow saving with warnings
            if (validation.errors.some(e => e.includes("ausente"))) return;
        }

        const resp = await fetch("/api/settings", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data),
        });

        if (!resp.ok) throw new Error("Falha ao salvar");
        const result = await resp.json();
        currentSettings = data;
        toast(result.message, "success");
        updateDashboardStats(data);
    } catch (err) {
        toast("Erro ao salvar: " + err.message, "error");
    }
}

// ═══════════════════════════ Form ↔ JSON ════════════════════════════════════

function populateForm(cfg) {
    // MT5
    setVal("mt5_account", cfg.mt5.account || "");
    setVal("mt5_password", cfg.mt5.password || "");
    setVal("mt5_server", cfg.mt5.server || "");
    setVal("mt5_path", cfg.mt5.path || "");
    setVal("mt5_timeout_ms", cfg.mt5.timeout_ms);

    // Trading — multi-símbolos
    if (cfg.simulation !== undefined) {
        setChecked("simulation_real_conditions_mode", cfg.simulation.real_conditions_mode);
    }

    const symSelect = document.getElementById("trading_symbols");
    const symbols = cfg.trading.symbols || [cfg.trading.symbol || "XAUUSD"];
    // Adiciona símbolos personalizados que não estão no select
    symbols.forEach(sym => {
        if (sym && !symSelect.querySelector(`option[value="${sym}"]`)) {
            const opt = document.createElement("option");
            opt.value = sym;
            opt.textContent = `${sym} — Personalizado`;
            symSelect.prepend(opt);
        }
    });
    // Seleciona os símbolos salvos
    Array.from(symSelect.options).forEach(opt => {
        opt.selected = symbols.includes(opt.value);
    });
    setVal("trading_timeframe", cfg.trading.timeframe);
    setVal("trading_magic_number", cfg.trading.magic_number);
    setVal("trading_lot_size", cfg.trading.lot_size);
    setVal("trading_deviation", cfg.trading.deviation);
    setVal("trading_max_positions_per_symbol", cfg.trading.max_positions_per_symbol || cfg.trading.max_positions || 3);
    setVal("trading_max_positions_total", cfg.trading.max_positions_total || 10);
    setVal("trading_hours_start", cfg.trading.allowed_hours.start);
    setVal("trading_hours_end", cfg.trading.allowed_hours.end);

    // AI - LSTM
    setVal("ai_lstm_sequence_length", cfg.ai.lstm.sequence_length);
    setVal("ai_lstm_dropout", cfg.ai.lstm.dropout);
    setVal("ai_lstm_learning_rate", cfg.ai.lstm.learning_rate);
    setVal("ai_lstm_epochs", cfg.ai.lstm.epochs);
    setVal("ai_lstm_batch_size", cfg.ai.lstm.batch_size);
    setVal("ai_lstm_hidden_units", cfg.ai.lstm.hidden_units.join(", "));
    setVal("ai_lstm_features", cfg.ai.lstm.features.join(", "));

    // AI - Sentiment
    setVal("ai_sentiment_provider", cfg.ai.sentiment.provider);
    setVal("ai_sentiment_model", cfg.ai.sentiment.model);
    setVal("ai_sentiment_max_tokens", cfg.ai.sentiment.max_tokens);
    setVal("ai_sentiment_api_key_env", cfg.ai.sentiment.api_key_env);
    setChecked("ai_sentiment_enabled", cfg.ai.sentiment.enabled);

    // AI - Adaptive
    setVal("ai_adaptive_trend_threshold", cfg.ai.adaptive.trend_threshold);
    setVal("ai_adaptive_atr_period", cfg.ai.adaptive.atr_period);
    setVal("ai_adaptive_rsi_period", cfg.ai.adaptive.rsi_period);
    setVal("ai_adaptive_macd_fast", cfg.ai.adaptive.macd_fast);
    setVal("ai_adaptive_macd_slow", cfg.ai.adaptive.macd_slow);
    setVal("ai_adaptive_macd_signal", cfg.ai.adaptive.macd_signal);
    setVal("ai_adaptive_regime_lookback", cfg.ai.adaptive.regime_lookback);

    // Signal Thresholds
    const st = cfg.ai.signal_thresholds || {};
    setVal("ai_signal_prob_offset", st.prob_offset || 0.04);
    setVal("ai_signal_min_confidence", st.min_confidence || 0.15);
    setVal("ai_signal_ranging_confidence", st.ranging_confidence || 0.25);
    setVal("ai_signal_min_rr", st.min_rr || 1.2);

    // Risk
    setVal("risk_max_risk_per_trade_pct", cfg.risk.max_risk_per_trade_pct);
    setVal("risk_max_daily_loss_pct", cfg.risk.max_daily_loss_pct);
    setVal("risk_atr_sl_multiplier", cfg.risk.atr_sl_multiplier);
    setVal("risk_atr_tp_multiplier", cfg.risk.atr_tp_multiplier);
    setChecked("risk_breakeven_enabled", cfg.risk.breakeven_enabled !== false);
    setVal("risk_breakeven_activation_pct", cfg.risk.breakeven_activation_pct || 0.3);
    setChecked("risk_trailing_enabled", cfg.risk.trailing_stop.enabled);
    setVal("risk_trailing_activation_pct", cfg.risk.trailing_stop.activation_pct);
    setVal("risk_trailing_step_pct", cfg.risk.trailing_stop.step_pct);
    setVal("risk_fibonacci_levels", cfg.risk.fibonacci_levels.join(", "));

    // Orchestration
    setVal("orch_n8n_webhook_url", cfg.orchestration.n8n_webhook_url);
    setChecked("orch_whatsapp_enabled", cfg.orchestration.whatsapp_enabled);
    if (cfg.orchestration.evolution_api) {
        setVal("orch_evolution_url_env", cfg.orchestration.evolution_api.url_env);
        setVal("orch_evolution_instance_env", cfg.orchestration.evolution_api.instance_env);
        setVal("orch_evolution_apikey_env", cfg.orchestration.evolution_api.api_key_env);
        setVal("orch_evolution_number_env", cfg.orchestration.evolution_api.whatsapp_number_env);
    }
    setVal("orch_db_provider", cfg.orchestration.database.provider);
    setVal("orch_db_url_env", cfg.orchestration.database.url_env);
    setVal("orch_db_key_env", cfg.orchestration.database.key_env);
    setVal("orch_db_table_trades", cfg.orchestration.database.table_trades);
    setVal("orch_db_table_signals", cfg.orchestration.database.table_signals);
    setVal("orch_db_table_logs", cfg.orchestration.database.table_logs);

    // Resilience
    setVal("res_max_retries", cfg.resilience.max_retries);
    setVal("res_retry_delay_seconds", cfg.resilience.retry_delay_seconds);
    setVal("res_heartbeat_interval_seconds", cfg.resilience.heartbeat_interval_seconds);
    setVal("res_log_level", cfg.resilience.log_level);
    setVal("res_log_max_bytes", cfg.resilience.log_max_bytes);
    setVal("res_log_backup_count", cfg.resilience.log_backup_count);
    setVal("res_log_file", cfg.resilience.log_file);

    // Automatic Gold
    if (cfg.automatic_gold) {
        setChecked("ag_enabled", cfg.automatic_gold.enabled);
        setVal("ag_riskProfile", cfg.automatic_gold.riskProfile);
        if (typeof updateAutoGoldDisplay === 'function') {
            updateAutoGoldDisplay(cfg.automatic_gold.riskProfile);
        }
    }

    // Automatic Synthetics
    if (cfg.automatic_synthetics) {
        setChecked("synth_enabled", cfg.automatic_synthetics.enabled);
        setVal("synth_riskProfile", cfg.automatic_synthetics.riskProfile || "moderado");
        updateSyntheticsDisplay(cfg.automatic_synthetics);
        // Carregar símbolos ativos
        const activeSyms = cfg.automatic_synthetics.active_symbols || [];
        document.querySelectorAll(".synth-symbol").forEach(cb => {
            cb.checked = activeSyms.includes(cb.value);
        });
    }

    // Forex
    if (cfg.forex) {
        setChecked("forex_enabled", cfg.forex.enabled !== false);
        setVal("forex_lot_size", cfg.forex.lot_size || cfg.trading.lot_size || 0.1);
    } else {
        setChecked("forex_enabled", true);
        setVal("forex_lot_size", cfg.trading.lot_size || 0.1);
    }

    // Crypto
    if (cfg.crypto) {
        setChecked("crypto_enabled", cfg.crypto.enabled !== false);
        setVal("crypto_lot_size", cfg.crypto.lot_size || cfg.trading.lot_size || 0.1);
    } else {
        setChecked("crypto_enabled", true);
        setVal("crypto_lot_size", cfg.trading.lot_size || 0.1);
    }

    // Broker Profiles (mantém config existente no save)

    // ── Detectar e restaurar perfil de estratégia ──
    const savedProfile = cfg.strategy_profile || "pro";
    activeProfile = savedProfile;
    presetMacroTimeframe = (cfg.ai && cfg.ai.adaptive && cfg.ai.adaptive.macro_timeframe) || "H1";

    const badge = document.getElementById("currentPresetBadge");
    const desc = document.getElementById("presetDescription");

    if (savedProfile === "pro" || !PRESETS[savedProfile]) {
        activeProfile = "pro";
        badge.textContent = "🧪 Pro";
        badge.className = "badge badge-primary";
        desc.textContent = "Controle total. Todos os parâmetros são editáveis.";
        desc.style.display = "block";
        unlockAllFields();
    } else {
        const preset = PRESETS[savedProfile];
        badge.textContent = preset.label;
        badge.className = `badge ${preset.badgeClass}`;
        desc.textContent = preset.description;
        desc.style.display = "block";
        lockFieldsForPreset();
    }
    highlightPresetButton(activeProfile);
}

function collectForm() {
    // macro_timeframe: usa o do preset ativo, ou preserva o existente
    const macroTF = presetMacroTimeframe || (currentSettings && currentSettings.ai && currentSettings.ai.adaptive && currentSettings.ai.adaptive.macro_timeframe) || "H1";
    const macroFilter = (currentSettings && currentSettings.ai && currentSettings.ai.adaptive && currentSettings.ai.adaptive.macro_trend_filter !== undefined) ? currentSettings.ai.adaptive.macro_trend_filter : true;

    return {
        strategy_profile: activeProfile,
        mt5: {
            account: getNum("mt5_account"),
            password: getVal("mt5_password"),
            server: getVal("mt5_server"),
            path: getVal("mt5_path"),
            timeout_ms: getNum("mt5_timeout_ms"),
        },
        trading: {
            symbols: Array.from(document.getElementById("trading_symbols").selectedOptions).map(o => o.value),
            timeframe: getVal("trading_timeframe"),
            magic_number: getNum("trading_magic_number"),
            deviation: getNum("trading_deviation"),
            lot_size: getFloat("trading_lot_size"),
            max_positions_per_symbol: getNum("trading_max_positions_per_symbol"),
            max_positions_total: getNum("trading_max_positions_total"),
            allowed_hours: {
                start: getVal("trading_hours_start"),
                end: getVal("trading_hours_end"),
            },
        },
        ai: {
            lstm: {
                sequence_length: getNum("ai_lstm_sequence_length"),
                features: getList("ai_lstm_features"),
                hidden_units: getList("ai_lstm_hidden_units").map(Number),
                dropout: getFloat("ai_lstm_dropout"),
                epochs: getNum("ai_lstm_epochs"),
                batch_size: getNum("ai_lstm_batch_size"),
                learning_rate: getFloat("ai_lstm_learning_rate"),
                model_path: currentSettings?.ai?.lstm?.model_path || "models/lstm_model.keras",
            },
            sentiment: {
                provider: getVal("ai_sentiment_provider"),
                api_key_env: getVal("ai_sentiment_api_key_env"),
                model: getVal("ai_sentiment_model"),
                max_tokens: getNum("ai_sentiment_max_tokens"),
                enabled: getChecked("ai_sentiment_enabled"),
            },
            adaptive: {
                trend_threshold: getFloat("ai_adaptive_trend_threshold"),
                atr_period: getNum("ai_adaptive_atr_period"),
                rsi_period: getNum("ai_adaptive_rsi_period"),
                macd_fast: getNum("ai_adaptive_macd_fast"),
                macd_slow: getNum("ai_adaptive_macd_slow"),
                macd_signal: getNum("ai_adaptive_macd_signal"),
                regime_lookback: getNum("ai_adaptive_regime_lookback"),
                macro_trend_filter: macroFilter,
                macro_timeframe: macroTF,
            },
            signal_thresholds: {
                prob_offset: getFloat("ai_signal_prob_offset"),
                min_confidence: getFloat("ai_signal_min_confidence"),
                ranging_confidence: getFloat("ai_signal_ranging_confidence"),
                min_rr: getFloat("ai_signal_min_rr"),
            },
        },
        risk: {
            max_risk_per_trade_pct: getFloat("risk_max_risk_per_trade_pct"),
            max_daily_loss_pct: getFloat("risk_max_daily_loss_pct"),
            atr_sl_multiplier: getFloat("risk_atr_sl_multiplier"),
            atr_tp_multiplier: getFloat("risk_atr_tp_multiplier"),
            breakeven_enabled: getChecked("risk_breakeven_enabled"),
            breakeven_activation_pct: getFloat("risk_breakeven_activation_pct"),
            trailing_stop: {
                enabled: getChecked("risk_trailing_enabled"),
                activation_pct: getFloat("risk_trailing_activation_pct"),
                step_pct: getFloat("risk_trailing_step_pct"),
            },
            fibonacci_levels: getList("risk_fibonacci_levels").map(Number),
        },
        orchestration: {
            n8n_webhook_url: getVal("orch_n8n_webhook_url"),
            whatsapp_enabled: getChecked("orch_whatsapp_enabled"),
            evolution_api: {
                url_env: getVal("orch_evolution_url_env"),
                instance_env: getVal("orch_evolution_instance_env"),
                api_key_env: getVal("orch_evolution_apikey_env"),
                whatsapp_number_env: getVal("orch_evolution_number_env"),
            },
            database: {
                provider: getVal("orch_db_provider"),
                url_env: getVal("orch_db_url_env"),
                key_env: getVal("orch_db_key_env"),
                table_trades: getVal("orch_db_table_trades"),
                table_signals: getVal("orch_db_table_signals"),
                table_logs: getVal("orch_db_table_logs"),
            },
        },
        resilience: {
            max_retries: getNum("res_max_retries"),
            retry_delay_seconds: getNum("res_retry_delay_seconds"),
            heartbeat_interval_seconds: getNum("res_heartbeat_interval_seconds"),
            log_level: getVal("res_log_level"),
            log_file: getVal("res_log_file"),
            log_max_bytes: getNum("res_log_max_bytes"),
            log_backup_count: getNum("res_log_backup_count"),
        },
        simulation: {
            real_conditions_mode: getChecked("simulation_real_conditions_mode"),
        },
        automatic_gold: {
            ...(currentSettings.automatic_gold || {}),
            enabled: getChecked("ag_enabled"),
            tradingMode: getChecked("ag_enabled") ? "automatic_gold" : "manual",
            riskProfile: getVal("ag_riskProfile") || "conservador",
        },
        automatic_synthetics: {
            ...(currentSettings.automatic_synthetics || {}),
            enabled: getChecked("synth_enabled"),
            tradingMode: getChecked("synth_enabled") ? "automatic_synthetics" : "manual",
            riskProfile: getVal("synth_riskProfile") || "moderado",
            active_symbols: Array.from(document.querySelectorAll(".synth-symbol:checked")).map(cb => cb.value),
        },
        forex: {
            ...(currentSettings.forex || {}),
            enabled: getChecked("forex_enabled"),
            lot_size: getFloat("forex_lot_size") || 0.1,
        },
        crypto: {
            ...(currentSettings.crypto || {}),
            enabled: getChecked("crypto_enabled"),
            lot_size: getFloat("crypto_lot_size") || 0.1,
        },
        broker_profiles: {
            ...(currentSettings.broker_profiles || {}),
        },
    };
}

// ═══════════════════════════ Dashboard Stats ═════════════════════════════════

function updateDashboardStats(cfg) {
    const symbols = cfg.trading.symbols || [cfg.trading.symbol || "—"];
    document.getElementById("statSymbol").textContent = symbols.length <= 2 ? symbols.join(", ") : symbols.length + " ativos";
    document.getElementById("statTimeframe").textContent = cfg.trading.timeframe || "—";
    document.getElementById("statRisk").textContent = cfg.risk.max_risk_per_trade_pct + "%";

    // Alertas de validação
    const alerts = [];
    if (!cfg.mt5.account) alerts.push({ type: "warning", msg: "Conta MT5 não configurada — preencha na aba Configurações → MetaTrader 5." });
    if (!cfg.mt5.password) alerts.push({ type: "warning", msg: "Senha MT5 não configurada." });
    if (!cfg.mt5.server) alerts.push({ type: "warning", msg: "Servidor MT5 não configurado." });

    const container = document.getElementById("validationAlerts");
    container.innerHTML = alerts
        .map(
            (a) => `
        <div class="alert alert-${a.type}">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
            ${a.msg}
        </div>`
        )
        .join("");
}

function updateQuickConfig(cfg) {
    const items = [
        { label: "Conta MT5", value: cfg.mt5.account || "Não configurada", ok: !!cfg.mt5.account },
        { label: "Servidor", value: cfg.mt5.server || "Não configurado", ok: !!cfg.mt5.server },
        { label: "Símbolos", value: (cfg.trading.symbols || [cfg.trading.symbol || "—"]).join(", "), ok: true },
        { label: "Timeframe", value: cfg.trading.timeframe, ok: true },
        { label: "Risco/Trade", value: cfg.risk.max_risk_per_trade_pct + "%", ok: cfg.risk.max_risk_per_trade_pct <= 3 },
        { label: "Perda Diária", value: cfg.risk.max_daily_loss_pct + "%", ok: cfg.risk.max_daily_loss_pct <= 5 },
        { label: "Simulação Penalidade", value: cfg.simulation?.real_conditions_mode ? "SIM (Conta Demo)" : "NÃO (Conta Real)", ok: !cfg.simulation?.real_conditions_mode },
        { label: "Sentimento IA", value: cfg.ai.sentiment.enabled ? "Ativo" : "Desativado", ok: true },
        { label: "Trailing Stop", value: cfg.risk.trailing_stop.enabled ? "Ativo" : "Desativado", ok: true },
    ];

    document.getElementById("quickConfig").innerHTML = items
        .map(
            (i) => `
        <div style="display:flex;justify-content:space-between;align-items:center;padding:10px 0;border-bottom:1px solid var(--border);">
            <span style="color:var(--text-secondary);font-size:13px;">${i.label}</span>
            <span class="badge ${i.ok ? "badge-success" : "badge-warning"}">${i.value}</span>
        </div>`
        )
        .join("");
}

// ═══════════════════════════ Test Webhook n8n ═══════════════════════════════

async function testWebhook() {
    const btn = document.getElementById("btnTestWebhook");
    const resultDiv = document.getElementById("webhookTestResult");
    const url = getVal("orch_n8n_webhook_url");

    if (!url) {
        toast("Preencha a URL do webhook primeiro.", "error");
        return;
    }

    btn.disabled = true;
    btn.textContent = "⏳ Testando...";
    resultDiv.style.display = "none";

    try {
        const resp = await fetch("/api/test-webhook", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url }),
        });
        const data = await resp.json();

        resultDiv.style.display = "block";

        if (data.success) {
            resultDiv.style.background = "rgba(16, 185, 129, 0.1)";
            resultDiv.style.border = "1px solid rgba(16, 185, 129, 0.3)";
            resultDiv.style.color = "#10b981";
            resultDiv.innerHTML = `
                ✅ <strong>${data.message}</strong><br>
                🔗 URL: ${data.webhook_url}<br>
                📨 Evento enviado: ${data.payload_sent}<br>
                📥 Status: ${data.status} ${data.statusMessage}
            `;
            toast("Webhook n8n respondeu com sucesso!", "success");
        } else {
            resultDiv.style.background = "rgba(239, 68, 68, 0.1)";
            resultDiv.style.border = "1px solid rgba(239, 68, 68, 0.3)";
            resultDiv.style.color = "#ef4444";
            const hint = data.hint ? `<br>💡 <em>${data.hint}</em>` : "";
            resultDiv.innerHTML = `
                ❌ <strong>Falha ao conectar com n8n</strong><br>
                ❗ ${data.error || data.message}${hint}
            `;
            toast("Falha no teste do webhook.", "error");
        }
    } catch (err) {
        resultDiv.style.display = "block";
        resultDiv.style.background = "rgba(239, 68, 68, 0.1)";
        resultDiv.style.border = "1px solid rgba(239, 68, 68, 0.3)";
        resultDiv.style.color = "#ef4444";
        resultDiv.innerHTML = `❌ <strong>Erro:</strong> ${err.message}`;
        toast("Erro ao testar webhook: " + err.message, "error");
    } finally {
        btn.disabled = false;
        btn.textContent = "🔗 Testar Webhook";
    }
}

// ═══════════════════════════ Logs ════════════════════════════════════════════

async function loadLogs() {
    try {
        const resp = await fetch("/api/logs?lines=500");
        if (!resp.ok) throw new Error("Falha");
        const data = await resp.json();
        allLogLines = data.lines || [];
        renderLogs(allLogLines);
        renderDashboardLogs(allLogLines.slice(-15));
    } catch (err) {
        console.error("Erro ao carregar logs:", err);
    }
}

function renderLogs(lines) {
    const filter = document.getElementById("logFilter")?.value || "";
    const filtered = filter ? lines.filter((l) => l.includes(filter)) : lines;

    const viewer = document.getElementById("logViewer");
    if (!viewer) return;

    if (filtered.length === 0) {
        viewer.innerHTML = '<span style="color:var(--text-muted);">Nenhum log disponível.</span>';
        return;
    }

    viewer.innerHTML = filtered
        .map((line) => {
            let cls = "";
            if (line.includes("| INFO")) cls = "log-INFO";
            else if (line.includes("| WARNING")) cls = "log-WARNING";
            else if (line.includes("| ERROR")) cls = "log-ERROR";
            else if (line.includes("| CRITICAL")) cls = "log-CRITICAL";
            else if (line.includes("| DEBUG")) cls = "log-DEBUG";
            return `<div class="log-line ${cls}">${escapeHtml(line)}</div>`;
        })
        .join("");

    viewer.scrollTop = viewer.scrollHeight;
}

function renderDashboardLogs(lines) {
    const el = document.getElementById("dashboardLogs");
    if (!el) return;
    if (lines.length === 0) {
        el.innerHTML = '<span style="color:var(--text-muted);">Nenhum log ainda.</span>';
        return;
    }
    el.innerHTML = lines
        .map((line) => {
            let cls = "";
            if (line.includes("| INFO")) cls = "log-INFO";
            else if (line.includes("| WARNING")) cls = "log-WARNING";
            else if (line.includes("| ERROR")) cls = "log-ERROR";
            else if (line.includes("| CRITICAL")) cls = "log-CRITICAL";
            return `<div class="log-line ${cls}">${escapeHtml(line)}</div>`;
        })
        .join("");
    el.scrollTop = el.scrollHeight;
}

function filterLogs() {
    renderLogs(allLogLines);
}

async function clearLogs() {
    if (!confirm("Limpar todos os logs?")) return;
    try {
        await fetch("/api/logs", { method: "DELETE" });
        allLogLines = [];
        renderLogs([]);
        renderDashboardLogs([]);
        toast("Logs limpos.", "success");
    } catch (err) {
        toast("Erro ao limpar logs.", "error");
    }
}

// ═══════════════════════════ Bot Control ═════════════════════════════════════

async function checkStatus() {
    try {
        const resp = await fetch("/api/status");
        const status = await resp.json();

        const dot = document.getElementById("statusDot");
        const text = document.getElementById("statusText");
        const statStatus = document.getElementById("statStatus");
        const btnStop = document.getElementById("btnStop");
        const btnStartTrade = document.getElementById("btnStartTrade");
        const btnStartTrain = document.getElementById("btnStartTrain");
        const btnStartAutoGold = document.getElementById("btnStartAutoGold");
        const btnStopAutoGold = document.getElementById("btnStopAutoGold");
        const btnStartSynth = document.getElementById("btnStartSynth");
        const btnStopSynth = document.getElementById("btnStopSynth");
        const btnStartForex = document.getElementById("btnStartForex");
        const btnStopForex = document.getElementById("btnStopForex");
        const btnStartCrypto = document.getElementById("btnStartCrypto");
        const btnStopCrypto = document.getElementById("btnStopCrypto");

        if (status.bot_running) {
            dot.classList.add("online");
            btnStop.disabled = false;
            btnStartTrade.disabled = true;
            btnStartTrain.disabled = true;
            if (btnStopAutoGold) btnStopAutoGold.disabled = false;
            if (btnStartAutoGold) btnStartAutoGold.disabled = true;
            if (btnStopSynth) btnStopSynth.disabled = false;
            if (btnStartSynth) btnStartSynth.disabled = true;
            if (btnStopForex) btnStopForex.disabled = false;
            if (btnStartForex) btnStartForex.disabled = true;
            if (btnStopCrypto) btnStopCrypto.disabled = false;
            if (btnStartCrypto) btnStartCrypto.disabled = true;

            if (status.mode === "train") {
                // Modo treino ativo
                text.textContent = "🧠 Treinando Modelo...";
                statStatus.textContent = "Treinando";
                statStatus.className = "stat-value";
                statStatus.style.color = "#f59e0b";
                btnStartTrade.textContent = "⏳ Aguarde o treino...";
                btnStartTrain.textContent = "🧠 Treinando...";
                if (btnStartAutoGold) btnStartAutoGold.innerHTML = "⏳ Aguarde o treino...";
            } else {
                // Modo trade ativo
                text.textContent = "Bot Ativo";
                statStatus.textContent = "Online";
                statStatus.className = "stat-value text-success";
                statStatus.style.color = "";
                btnStartTrade.textContent = "▶ Iniciar Trading";
                btnStartTrain.textContent = "🧠 Treinar Modelo";
                if (btnStartAutoGold) btnStartAutoGold.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><polygon points="5,3 19,12 5,21" /></svg> Modo Gold Rodando`;
            }
        } else {
            dot.classList.remove("online");
            text.textContent = "Offline";
            statStatus.textContent = "Offline";
            statStatus.className = "stat-value text-danger";
            statStatus.style.color = "";
            btnStop.disabled = true;
            btnStartTrade.disabled = false;
            btnStartTrade.textContent = "▶ Iniciar Trading";
            btnStartTrain.disabled = false;
            btnStartTrain.textContent = "🧠 Treinar Modelo";
            if (btnStopAutoGold) btnStopAutoGold.disabled = true;
            if (btnStartAutoGold) {
                btnStartAutoGold.disabled = false;
                btnStartAutoGold.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><polygon points="5,3 19,12 5,21" /></svg> ▶ Iniciar Bot Seguro`;
            }
            if (btnStopSynth) btnStopSynth.disabled = true;
            if (btnStartSynth) btnStartSynth.disabled = false;
            if (btnStopForex) btnStopForex.disabled = true;
            if (btnStartForex) btnStartForex.disabled = false;
            if (btnStopCrypto) btnStopCrypto.disabled = true;
            if (btnStartCrypto) btnStartCrypto.disabled = false;
        }

        updateBotStatusPanel(status);
    } catch (err) {
        console.error("Status check failed:", err);
    }
}

function updateBotStatusPanel(status) {
    const panel = document.getElementById("botStatusPanel");
    if (!status.bot_running) {
        panel.innerHTML = `<p style="color: var(--text-muted);">Nenhum bot em execução.</p>`;
        return;
    }
    panel.innerHTML = `
        <div style="display:flex;flex-direction:column;gap:12px;">
            <div style="display:flex;justify-content:space-between;">
                <span style="color:var(--text-secondary);">PID</span>
                <span style="font-family:var(--mono);">${status.pid || "—"}</span>
            </div>
            <div style="display:flex;justify-content:space-between;">
                <span style="color:var(--text-secondary);">Última Atividade</span>
                <span style="font-family:var(--mono);">${status.last_activity ? new Date(status.last_activity).toLocaleTimeString("pt-BR") : "—"}</span>
            </div>
            <div style="display:flex;justify-content:space-between;">
                <span style="color:var(--text-secondary);">Config</span>
                <span class="badge badge-success">OK</span>
            </div>
            <div style="display:flex;justify-content:space-between;">
                <span style="color:var(--text-secondary);">Logs</span>
                <span class="badge ${status.log_exists ? "badge-success" : "badge-warning"}">${status.log_exists ? "Disponível" : "Vazio"}</span>
            </div>
        </div>
    `;
}

async function switchProfile(profileId) {
    try {
        const resp = await fetch("/api/switch-profile", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ profile: profileId }),
        });
        const data = await resp.json();
        if (resp.ok) {
            document.getElementById("activeProfileName").textContent = profileId;
            toast("Perfil alterado para: " + profileId, "success");
            // Atualizar botões visuais
            document.getElementById("btnProfileForex").style.borderColor = profileId === "forex_metal_crypto" ? "#3b82f6" : "#1e293b";
            document.getElementById("btnProfileForex").style.color = profileId === "forex_metal_crypto" ? "#3b82f6" : "#94a3b8";
            document.getElementById("btnProfileSynthetic").style.borderColor = profileId === "synthetic" ? "#8b5cf6" : "#1e293b";
            document.getElementById("btnProfileSynthetic").style.color = profileId === "synthetic" ? "#8b5cf6" : "#94a3b8";
        } else {
            toast(data.error || "Erro ao trocar perfil", "error");
        }
    } catch (err) {
        toast("Erro ao trocar perfil: " + err.message, "error");
    }
}

async function startBot(mode) {
    try {
        const resp = await fetch("/api/bot/start", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ mode }),
        });
        const data = await resp.json();
        if (resp.ok) {
            toast(data.message, "success");
            setTimeout(checkStatus, 1000);
        } else {
            toast(data.error, "error");
        }
    } catch (err) {
        toast("Erro ao iniciar bot: " + err.message, "error");
    }
}

async function stopBot() {
    try {
        const resp = await fetch("/api/bot/stop", { method: "POST" });
        const data = await resp.json();
        if (resp.ok) {
            toast(data.message, "success");
            setTimeout(checkStatus, 1000);
        } else {
            toast(data.error, "error");
        }
    } catch (err) {
        toast("Erro ao parar bot: " + err.message, "error");
    }
}

// ═══════════════════════════ Checklist ═══════════════════════════════════════

function runChecklist() {
    if (!currentSettings) return;
    const cfg = currentSettings;

    const checks = [
        { label: "Conta MT5 configurada", ok: !!cfg.mt5.account && cfg.mt5.account > 0 },
        { label: "Senha MT5 definida", ok: !!cfg.mt5.password },
        { label: "Servidor MT5 definido", ok: !!cfg.mt5.server },
        { label: "Caminho do terminal MT5", ok: !!cfg.mt5.path },
        { label: "Símbolo de negociação", ok: !!(cfg.trading.symbols && cfg.trading.symbols.length > 0) },
        { label: "Horários de negociação", ok: !!cfg.trading.allowed_hours.start && !!cfg.trading.allowed_hours.end },
        { label: "Risco por trade ≤ 3%", ok: cfg.risk.max_risk_per_trade_pct <= 3 },
        { label: "Perda diária ≤ 5%", ok: cfg.risk.max_daily_loss_pct <= 5 },
        { label: "Webhook n8n configurado", ok: !!cfg.orchestration.n8n_webhook_url },
    ];

    const el = document.getElementById("checklist");
    el.innerHTML = checks
        .map(
            (c) => `
        <div style="display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid var(--border);">
            <span style="font-size:18px;">${c.ok ? "✅" : "⚠️"}</span>
            <span style="color:${c.ok ? "var(--text-primary)" : "var(--warning)"};font-size:13px;">${c.label}</span>
        </div>`
        )
        .join("");
}

// ═══════════════════════════ Helpers ═════════════════════════════════════════

function setVal(id, val) {
    const el = document.getElementById(id);
    if (el) el.value = val;
}
function setChecked(id, val) {
    const el = document.getElementById(id);
    if (el) el.checked = !!val;
}
function getVal(id) {
    const el = document.getElementById(id);
    return el ? el.value.trim() : "";
}
function getNum(id) {
    return parseInt(getVal(id)) || 0;
}
function getFloat(id) {
    return parseFloat(getVal(id)) || 0;
}
function getChecked(id) {
    const el = document.getElementById(id);
    return el ? el.checked : false;
}
function getList(id) {
    return getVal(id)
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
}

function togglePassword(id) {
    const input = document.getElementById(id);
    input.type = input.type === "password" ? "text" : "password";
}

// ═══════════════════════════ Test Connection ═════════════════════════════════

async function testConnection() {
    const btn = document.getElementById("btnTestConn");
    const statusEl = document.getElementById("connTestStatus");
    const panel = document.getElementById("connResultPanel");
    const icon = document.getElementById("connResultIcon");
    const title = document.getElementById("connResultTitle");
    const subtitle = document.getElementById("connResultSubtitle");
    const details = document.getElementById("connResultDetails");
    const errorDiv = document.getElementById("connResultError");

    // Estado: testando
    btn.disabled = true;
    btn.innerHTML = `
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16" style="animation: spin 1s linear infinite;"><path d="M21 12a9 9 0 11-6.219-8.56"/></svg>
        Testando...
    `;
    statusEl.textContent = "Conectando ao MetaTrader 5...";
    statusEl.style.color = "var(--warning)";
    panel.style.display = "none";

    // Salva as configs atuais antes de testar
    const mt5Data = {
        account: parseInt(document.getElementById("mt5_account").value) || 0,
        password: document.getElementById("mt5_password").value,
        server: document.getElementById("mt5_server").value,
        path: document.getElementById("mt5_path").value,
        timeout_ms: parseInt(document.getElementById("mt5_timeout_ms").value) || 10000,
    };

    try {
        const resp = await fetch("/api/test-connection", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(mt5Data),
        });
        const result = await resp.json();

        panel.style.display = "block";
        errorDiv.style.display = "none";

        if (result.success) {
            // Sucesso
            icon.textContent = "✅";
            title.textContent = "Conexão estabelecida com sucesso!";
            title.style.color = "var(--success)";
            subtitle.textContent = `${result.broker} — Conta ${result.account}`;
            statusEl.textContent = "Conexão OK!";
            statusEl.style.color = "var(--success)";

            const items = [
                { label: "Conta", value: result.account },
                { label: "Servidor", value: result.server },
                { label: "Corretora", value: result.broker },
                { label: "Saldo", value: `${result.balance} ${result.currency}` },
                { label: "Alavancagem", value: result.leverage },
                { label: "Trade Permitido", value: result.trade_allowed ? "Sim" : "Não" },
                { label: "Terminal Conectado", value: result.terminal_connected ? "Sim" : "Não" },
                { label: "Símbolos Disponíveis", value: result.symbols_total },
            ];

            details.innerHTML = items.map(i => `
                <div style="display: flex; justify-content: space-between; padding: 8px 12px; background: var(--bg-card); border-radius: 6px;">
                    <span style="color: var(--text-secondary); font-size: 12px;">${i.label}</span>
                    <span style="font-family: var(--mono); font-size: 12px; font-weight: 600;">${i.value ?? '—'}</span>
                </div>
            `).join("");

            toast("Conexão MT5 verificada com sucesso!", "success");

        } else {
            // Falha
            icon.textContent = "❌";
            title.textContent = "Falha na conexão";
            title.style.color = "var(--danger)";
            subtitle.textContent = "Verifique as credenciais e tente novamente.";
            statusEl.textContent = "Conexão falhou.";
            statusEl.style.color = "var(--danger)";
            details.innerHTML = "";

            if (result.error) {
                errorDiv.style.display = "block";
                errorDiv.textContent = result.error;
            }

            toast("Falha na conexão MT5.", "error");
        }

    } catch (err) {
        statusEl.textContent = "Erro de comunicação com o servidor.";
        statusEl.style.color = "var(--danger)";
        toast("Erro: " + err.message, "error");
    } finally {
        btn.disabled = false;
        btn.innerHTML = `
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><path d="M22 11.08V12a10 10 0 11-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
            Testar Conexão
        `;
    }
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

// ═══════════════════════════ Positions ═══════════════════════════════════════

let positionsTimer = null;

async function loadPositions() {
    try {
        const resp = await fetch("/api/positions");
        if (!resp.ok) throw new Error("Falha ao carregar posições");
        const data = await resp.json();

        if (!data.success) {
            toast("Erro ao carregar posições: " + (data.error || ""), "error");
            return;
        }

        // Account stats
        const acc = data.account;
        document.getElementById("posBalance").textContent = `$${acc.balance.toLocaleString()}`;
        document.getElementById("posEquity").textContent = `$${acc.equity.toLocaleString()}`;
        document.getElementById("posFreeMargin").textContent = `$${acc.free_margin.toLocaleString()}`;

        const profitEl = document.getElementById("posProfit");
        profitEl.textContent = `$${data.total_profit >= 0 ? "+" : ""}${data.total_profit.toFixed(2)}`;
        profitEl.className = `stat-value ${data.total_profit >= 0 ? "text-success" : "text-danger"}`;

        // Positions count
        document.getElementById("posCount").textContent =
            `${data.positions_count} posição(ões) | ${data.bot_positions_count} do bot | Símbolos: ${data.symbols_active.join(", ") || "nenhum"}`;

        // Positions table
        const tbody = document.getElementById("positionsBody");
        if (data.positions.length === 0) {
            tbody.innerHTML = `<tr><td colspan="11" style="padding:30px;text-align:center;color:var(--text-muted);">Nenhuma posição aberta.</td></tr>`;
        } else {
            tbody.innerHTML = data.positions.map(p => {
                const profitColor = p.profit >= 0 ? "var(--success)" : "var(--danger)";
                const typeColor = p.type === "BUY" ? "var(--success)" : "var(--danger)";
                const botBadge = p.is_bot ? `<span class="badge badge-success" style="margin-left:6px;">BOT</span>` : "";
                return `<tr style="border-bottom:1px solid var(--border);">
                    <td style="padding:8px 14px;font-family:var(--mono);font-size:12px;">${p.ticket}</td>
                    <td style="padding:8px 14px;font-weight:600;">${p.symbol}${botBadge}</td>
                    <td style="padding:8px 14px;text-align:center;"><span style="color:${typeColor};font-weight:600;">${p.type}</span></td>
                    <td style="padding:8px 14px;text-align:right;">${p.volume}</td>
                    <td style="padding:8px 14px;text-align:right;font-family:var(--mono);">${p.price_open}</td>
                    <td style="padding:8px 14px;text-align:right;font-family:var(--mono);">${p.price_current}</td>
                    <td style="padding:8px 14px;text-align:right;font-family:var(--mono);">${p.sl || "—"}</td>
                    <td style="padding:8px 14px;text-align:right;font-family:var(--mono);">${p.tp || "—"}</td>
                    <td style="padding:8px 14px;text-align:right;font-weight:600;color:${profitColor};">${p.profit >= 0 ? "+" : ""}${p.profit.toFixed(2)}</td>
                    <td style="padding:8px 14px;font-size:12px;color:var(--text-muted);">${p.time_open}</td>
                    <td style="padding:8px 14px;text-align:center;">
                        <button class="btn btn-danger btn-sm" onclick="closePosition(${p.ticket})" style="padding:4px 10px;font-size:11px;">Fechar</button>
                    </td>
                </tr>`;
            }).join("");
        }

        // Recent deals
        const dealsBody = document.getElementById("dealsBody");
        if (data.recent_deals.length === 0) {
            dealsBody.innerHTML = `<tr><td colspan="9" style="padding:30px;text-align:center;color:var(--text-muted);">Nenhuma operação nos últimos 7 dias.</td></tr>`;
        } else {
            dealsBody.innerHTML = data.recent_deals.map(d => {
                const profitColor = d.profit >= 0 ? "var(--success)" : "var(--danger)";
                const typeColor = d.type === "BUY" ? "var(--success)" : d.type === "SELL" ? "var(--danger)" : "var(--text-muted)";
                return `<tr style="border-bottom:1px solid var(--border);">
                    <td style="padding:8px 14px;font-family:var(--mono);font-size:12px;">${d.ticket}</td>
                    <td style="padding:8px 14px;font-weight:600;">${d.symbol}</td>
                    <td style="padding:8px 14px;text-align:center;"><span style="color:${typeColor};font-weight:600;">${d.type}</span></td>
                    <td style="padding:8px 14px;text-align:right;">${d.volume}</td>
                    <td style="padding:8px 14px;text-align:right;font-family:var(--mono);">${d.price}</td>
                    <td style="padding:8px 14px;text-align:right;font-weight:600;color:${profitColor};">${d.profit >= 0 ? "+" : ""}${d.profit.toFixed(2)}</td>
                    <td style="padding:8px 14px;text-align:right;">${d.swap.toFixed(2)}</td>
                    <td style="padding:8px 14px;font-size:12px;color:var(--text-muted);">${d.time}</td>
                    <td style="padding:8px 14px;font-size:12px;color:var(--text-muted);">${d.comment || "—"}</td>
                </tr>`;
            }).join("");
        }

        // Auto-refresh every 10s while on positions page
        clearInterval(positionsTimer);
        positionsTimer = setInterval(() => {
            const page = document.getElementById("page-positions");
            if (page && page.classList.contains("active")) {
                loadPositions();
            } else {
                clearInterval(positionsTimer);
            }
        }, 10000);

    } catch (err) {
        toast("Erro ao carregar posições: " + err.message, "error");
    }
}

async function closePosition(ticket) {
    if (!confirm(`Deseja fechar a posição #${ticket}?`)) return;

    try {
        const resp = await fetch(`/api/positions/${ticket}/close`, { method: "POST" });
        const data = await resp.json();
        if (data.success) {
            toast(`Posição #${ticket} fechada com sucesso!`, "success");
            loadPositions();
        } else {
            toast(`Falha ao fechar #${ticket}: ${data.error || data.comment}`, "error");
        }
    } catch (err) {
        toast("Erro: " + err.message, "error");
    }
}

// ═══════════════════════════ Toast ═══════════════════════════════════════════

function toast(msg, type = "success") {
    const container = document.getElementById("toastContainer");
    const el = document.createElement("div");
    el.className = `toast toast-${type}`;
    el.textContent = msg;
    container.appendChild(el);
    setTimeout(() => el.remove(), 3000);
}

// ═══════════════════════════ Synthetics Functions ════════════════════════════

function toggleSyntheticsState() {
    const enabled = document.getElementById("synth_enabled").checked;
    toast(enabled ? "Sintéticos ativados. Salve para aplicar." : "Sintéticos desativados.", "success");
}

function applySyntheticsPreset() {
    const profile = document.getElementById("synth_riskProfile").value;
    const presets = {
        conservador: { risk: "0.25%", daily: "2%", positions: "2" },
        moderado: { risk: "0.5%", daily: "3%", positions: "3" },
        agressivo: { risk: "1.0%", daily: "5%", positions: "5" },
    };
    const p = presets[profile] || presets.moderado;
    document.getElementById("synth_disp_risk").textContent = p.risk;
    document.getElementById("synth_disp_daily").textContent = p.daily;
    document.getElementById("synth_disp_positions").textContent = p.positions;
}

function updateSyntheticsDisplay(synthCfg) {
    if (!synthCfg) return;
    document.getElementById("synth_disp_risk").textContent = (synthCfg.riskPerTradePct || 0.5) + "%";
    document.getElementById("synth_disp_daily").textContent = (synthCfg.dailyLossLimitPct || 3) + "%";
    document.getElementById("synth_disp_positions").textContent = synthCfg.maxTotalPositions || 3;
}

// ═══════════════════════════ Forex Functions ═════════════════════════════════

function toggleForexState() {
    const enabled = document.getElementById("forex_enabled").checked;
    toast(enabled ? "Forex ativado. Salve para aplicar." : "Forex desativado.", "success");
}

function toggleCryptoState() {
    const enabled = document.getElementById("crypto_enabled").checked;
    toast(enabled ? "Crypto ativado. Salve para aplicar." : "Crypto desativado.", "success");
}
