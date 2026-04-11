# 🔍 AUDITORIA COMPLETA — Monitoramento de Posições Oracle Pro

**Data**: 09/04/2026
**Versão**: Pós-commits c997e56, 4165f33, 92ab7ad, 6e7ad50

---

## ETAPA 1 — MAPA DE ARQUIVOS

| Arquivo | Funções de Monitoramento | Linhas |
|---------|--------------------------|--------|
| `modules/risk_manager.py` | `apply_breakeven()`, `apply_trailing_stop()`, `_bb_profit_lock()`, `smart_position_monitor()` | L321-1120 |
| `main.py` | `_main_loop()` (orquestração), `_check_early_exit()`, `_smart_profit_guard()`, `_ai_position_reanalyze()`, `_wait_next_candle()` | L149-1530 |
| `modules/execution.py` | `close_position()`, `modify_position()` | L258-350 |
| `config/settings.json` | `risk{}`, `symbol_strategies{}` | Config |

---

## ETAPA 2 — CÓDIGO COMPLETO (com explicações)

### 2.1 — PIPELINE DE ORQUESTRAÇÃO (main.py L149-L205)

```python
# _main_loop() — executado a cada candle M5 (300s):
for symbol in self._settings.trading.symbols:
    self._process_symbol(symbol, cycle)          # Gera sinais + abre posições

# APÓS processar todos os símbolos:
self.risk.apply_breakeven()                       # Etapa 4 — Move SL → entrada
self.risk.apply_trailing_stop()                   # Etapa 5 — Trail progressivo
self.risk.smart_position_monitor()                # Etapa 5b — SPM (loss+profit)
self._ai_position_reanalyze()                     # Etapa 5c — AIRA (reavaliação IA)
self._track_closed_trades()                       # Etapa 5d — Cooldown adaptativo
self._wait_next_candle()                          # Etapa 7 — Espera + re-check 10s
```

Dentro de `_wait_next_candle()` (main.py L1503-L1530), a cada **10 segundos** entre candles:
```python
self.risk.apply_breakeven()
self.risk.apply_trailing_stop()
self.risk.smart_position_monitor()
self._check_early_exit()
```

**Frequência real**: breakeven/trailing/SPM/early_exit rodam ~30× por candle M5 (1× no ciclo principal + ~29× no wait a cada 10s).

---

### 2.2 — BREAKEVEN (risk_manager.py L321-L407)

**Objetivo**: Mover SL para preço de entrada + buffer quando lucro suficiente.

```
ATIVAÇÃO: max(ATR × activation_mult, min_dist_broker + 2×point)
BUFFER BE: ATR × 0.15 (voláteis) | ATR × 0.10 (forex)
```

**Multiplicadores por símbolo** (via `_get_symbol_trail_params`):

| Símbolo | `breakeven_activation_pct` |
|---------|----------------------------|
| XAUUSD | 0.6 |
| BTCUSD | 0.7 |
| GBPJPY | 0.6 |
| EURUSD/GBPUSD/USDJPY | 1.0 (global) |

**Lógica BUY**:
1. `profit_dist = bid - price_open`
2. Se `profit_dist < activation_dist` → skip
3. `be_sl = price_open + be_buffer`
4. Valida `be_sl <= bid - min_dist`
5. Só modifica se `pos.sl < be_sl` (nunca retrocede)

**Lógica SELL**: simétrica (ask, `price_open - be_buffer`, `pos.sl > be_sl or pos.sl == 0`)

---

### 2.3 — TRAILING STOP PROGRESSIVO (risk_manager.py L410-L598)

**Objetivo**: Trail que aperta conforme lucro cresce.

```
ATIVAÇÃO: max(ATR × activation_mult, min_dist + base_trail)
BASE TRAIL: max(ATR × trail_step_mult, min_dist)
```

**Multiplicadores por símbolo**:

| Símbolo | `trailing_activation_pct` | `trailing_step_pct` |
|---------|---------------------------|---------------------|
| XAUUSD | 0.8 | 0.2 |
| BTCUSD | 1.0 | 0.25 |
| GBPJPY | 0.8 | 0.25 |
| Forex (global) | 1.5 | 0.4 |

**3 níveis progressivos**:
```
profit_ratio = profit_dist / activation_dist

ratio >= 2.5 → effective_trail = base_trail × 0.5  (muito apertado)
ratio >= 1.5 → effective_trail = base_trail × 0.7  (médio)
ratio <  1.5 → effective_trail = base_trail         (normal)
```

**Lock-in mínimo** (garante % crescente do lucro travado):
```python
lock_pct = min(0.85, 0.40 + (profit_ratio - 1.0) * 0.15)
# ratio 1.0 = 40% | ratio 2.0 = 55% | ratio 4.0 = 85% (cap)
```

**SL final**: `new_sl = max(trail_based_sl, lock_based_sl)` para BUY (o mais agressivo).

**Proteções**:
- SL nunca volta (BUY: `new_sl > pos.sl`; SELL: `new_sl < pos.sl`)
- SL sempre acima da entrada (BUY: `new_sl > price_open`)
- Respeita `trade_stops_level` do broker
- Skip se `round(new_sl) == round(pos.sl)` (evita "No changes")

---

### 2.4 — BB PROFIT LOCK (risk_manager.py L602-L780)

**Aplica-se APENAS a**: `_VOLATILE_CATEGORIES = {"metals", "crypto", "forex_volatile"}` (XAUUSD, BTCUSD, GBPJPY)

**Pré-condições**:
- Idade da posição ≥ 10 min (cooldown 600s)
- Lucro ≥ 0.5 × ATR

**Máquina de estados** (por ticket):
```
Estado inicial: {touched: false, beyond: false}

BUY → monitora BB superior (20, 2σ):
  high >= bb_upper           → touched = true
  close > bb_upper           → beyond = true
  touched AND NOT beyond AND close < bb_upper → FECHA
  beyond AND close <= bb_upper               → FECHA

SELL → monitora BB inferior (20, 2σ):
  low <= bb_lower            → touched = true
  close < bb_lower           → beyond = true
  touched AND NOT beyond AND close > bb_lower → FECHA
  beyond AND close >= bb_lower               → FECHA
```

**Executa ANTES do SPM** — tickets fechados são passados via `bb_closed` set para evitar duplo processamento.

---

### 2.5 — SMART POSITION MONITOR / SPM (risk_manager.py L785-L1120)

**Dois streams**: LOSS e PROFIT.

#### 2.5.1 — SPM LOSS MONITOR (profit_dist ≤ 0)

**Indicadores calculados**: RSI(7), MACD(8,21,5) histograma, EMA(8) vs EMA(21)

**Cooldown**: posição < 600s (10 min) → skip  
**Perda mínima**: < 30% ATR → skip (drawdown normal)

**Detecção RANGING**:
```python
ema_gap_pct = abs(ema8 - ema21) / close
ranging_gap = 0.0008 (voláteis) | 0.0003 (forex)
is_ranging = (ema_gap_pct < ranging_gap AND 40 <= RSI <= 60)
```
- Ranging bloqueia corte se perda < `ranging_override_pct`
- Override: **40% ATR** (voláteis) | **60% ATR** (forex)

**HARD CUT incondicional**: perda ≥ 120% ATR → FECHA (ignora tudo)

**Sinais de momentum (0-3)**:

| Sinal | BUY perdendo | SELL perdendo |
|-------|-------------|---------------|
| RSI | RSI < 40 E caindo > 2pts | RSI > 60 E subindo > 2pts |
| MACD | hist < prev < 0 (acelerando neg) | hist > prev > 0 (acelerando pos) |
| EMA | EMA8 < EMA21 | EMA8 > EMA21 |

**Thresholds VOLÁTEIS** (XAUUSD, BTCUSD, GBPJPY):

| Condição | ATR% | Sinais | Tempo |
|----------|------|--------|-------|
| Emergência | ≥50% | ≥1 | qualquer |
| Corte | ≥45% | ≥2 | qualquer |
| Prolongada | ≥40% | ≥2 | ≥15 min |
| Total | ≥35% | ≥3 | ≥25 min |

**Thresholds FOREX** (EURUSD, GBPUSD, USDJPY):

| Condição | ATR% | Sinais | Tempo |
|----------|------|--------|-------|
| Emergência | ≥70% | ≥1 | qualquer |
| Corte | ≥60% | ≥2 | qualquer |
| Prolongada | ≥55% | ≥2 | ≥20 min |

#### 2.5.2 — SPM PROFIT MONITOR (profit_dist > 0)

**Se trailing normal já ativo** (`profit_dist >= trailing_threshold`) → skip (não interferir)

**Momentum Exit**: fecha se momentum vira contra E lucro ≥ 0.7 × ATR

| Sinal | BUY | SELL |
|-------|-----|------|
| RSI reversão | RSI > 70 E caindo > 3pts | RSI < 30 E subindo > 3pts |
| MACD acelerando | hist < prev < 0 E RSI > 60 | hist > prev > 0 E RSI < 40 |
| EMA + RSI | EMA8 < EMA21 E RSI < 45 | EMA8 > EMA21 E RSI > 55 |

**Micro-Trail**: lucro entre 0.8×ATR e trailing_threshold → trava 35% do lucro via SL

---

### 2.6 — EARLY EXIT + SMART PROFIT GUARD (main.py L920-L1100)

**_check_early_exit()** — Cooldown 600s (10 min). Usa `df_enriched` com indicadores completos.

**Camada 1 — Reversão técnica**:
```
BUY: tech_dir=="SELL" AND strength >= 0.45 AND pos.profit > 0  → FECHA
BUY: tech_dir=="SELL" AND strength >= 0.60 AND pos.profit < -$3 → FECHA (corte perda)
BUY: high >= bb_upper AND pos.profit > $1 AND RSI >= 70          → FECHA

SELL: simétrico (BUY direction, bb_lower, RSI <= 30)
```

**Camada 2 — Smart Profit Guard** (só se profit ≥ $3.00):

3 sinais de alerta (0-3):
1. **RSI virando contra**: BUY→RSI caindo E < 55 | SELL→RSI subindo E > 45
2. **MACD enfraquecendo**: BUY→hist caindo E < 0 | SELL→hist subindo E > 0
3. **Técnica oposta**: sinal oposto com strength ≥ 0.20

```
Lucro ≥ $5.00 → fecha com 2/3 sinais (agressivo)
Lucro ≥ $1.50 → fecha com 3/3 sinais (conservador)
```

---

### 2.7 — AIRA (main.py L1150-L1270)

**AI Position Re-Analyzer** — Roda pipeline completo (LSTM + Técnica + Regime) por símbolo.

**Cooldown**: 120s entre verificações do mesmo símbolo.

```
WIN (profit > $0.50): IA contradiz → conf >= 0.20 → FECHA (profit protect)
LOSS (profit < -$0.50): IA contradiz → conf >= 0.30 → FECHA (smart cut)
Neutro ou concorda → MANTÉM
```

---

### 2.8 — CLOSE/MODIFY (execution.py L258-L350)

**close_position()**: `TRADE_ACTION_DEAL` com tipo oposto (BUY→SELL, SELL→BUY), mesmo volume, com `position=ticket`.

**modify_position()**: `TRADE_ACTION_SLTP` para mover SL/TP. Retorna `bool`.

---

## ETAPA 3 — FLUXO DE EXECUÇÃO

```
A cada candle M5 (+ a cada 10s entre candles):

1. apply_breakeven()
   │ Para cada posição:
   │ profit >= max(ATR × be_mult, min_dist + 2pt) ?
   │   SIM → move SL = entry + buffer(0.10-0.15 ATR)
   │   NÃO → skip
   ▼
2. apply_trailing_stop()
   │ Para cada posição:
   │ profit >= max(ATR × trail_mult, min_dist + base_trail) ?
   │   SIM → calcula trail progressivo + lock-in
   │        → new_sl = max(trail_sl, lock_sl)
   │        → move se new_sl > pos.sl (BUY)
   │   NÃO → skip
   ▼
3. smart_position_monitor()
   │ 3a. _bb_profit_lock() [VOLÁTEIS ONLY]
   │     │ profit >= 0.5×ATR + tocou BB?
   │     │   SIM + retraiu → FECHA
   │     │   SIM + ultrapassou + voltou → FECHA
   │
   │ 3b. SPM LOSS (profit <= 0)
   │     │ cooldown 600s → skip
   │     │ perda < 30% ATR → skip
   │     │ RANGING + perda < 40/60% ATR → skip
   │     │ perda >= 120% ATR → HARD CUT (incondicional)
   │     │ sinais + thresholds → FECHA
   │
   │ 3c. SPM PROFIT (profit > 0)
   │     │ trailing ativo → skip
   │     │ momentum contra + profit >= 0.7×ATR → FECHA
   │     │ profit 0.8-1.5×ATR → MICRO-TRAIL (trava 35%)
   ▼
4. _ai_position_reanalyze() [a cada candle + cooldown 120s/símbolo]
   │ Pipeline IA completo → contradiz posição?
   │   WIN + conf >= 0.20 → FECHA
   │   LOSS + conf >= 0.30 → FECHA
   ▼
5. _check_early_exit() [a cada 10s]
   │ Camada 1: reversão técnica (strength >= 0.45)
   │ Camada 2: Smart Profit Guard (profit >= $3, 2-3 sinais)
   ▼
Aguarda próximo check (10s) ou próximo candle
```

---

## ETAPA 4 — TABELA DE REGRAS

| # | Mecanismo | Condição | Ação | Arquivo:Linha |
|---|-----------|----------|------|---------------|
| 1 | Breakeven | profit ≥ ATR×be_mult | SL → entry + 0.10-0.15×ATR | risk_manager:321 |
| 2 | Trail Normal | profit ≥ ATR×trail_mult | SL progressivo (100%→70%→50% base) + lock 40-85% | risk_manager:410 |
| 3 | BB Lock | volátil + profit ≥ 0.5×ATR + BB touch/retrace | FECHA posição | risk_manager:602 |
| 4 | SPM Hard Cut | perda ≥ 120% ATR | FECHA incondicional | risk_manager:880 |
| 5 | SPM Loss Vol | perda ≥ 50% ATR + 1 sinal | FECHA emergência | risk_manager:910 |
| 6 | SPM Loss Vol | perda ≥ 45% + 2 sinais | FECHA | risk_manager:915 |
| 7 | SPM Loss Vol | perda ≥ 40% + 2 sinais + 15min | FECHA prolongada | risk_manager:912 |
| 8 | SPM Loss Vol | perda ≥ 35% + 3 sinais + 25min | FECHA total | risk_manager:920 |
| 9 | SPM Loss FX | perda ≥ 70% + 1 sinal | FECHA emergência | risk_manager:930 |
| 10 | SPM Loss FX | perda ≥ 60% + 2 sinais | FECHA | risk_manager:938 |
| 11 | SPM Loss FX | perda ≥ 55% + 2 sinais + 20min | FECHA prolongada | risk_manager:934 |
| 12 | SPM Ranging | ranging + perda < 40%(vol)/60%(fx) | BLOQUEIA corte | risk_manager:865 |
| 13 | SPM Momentum Exit | profit ≥ 0.7×ATR + momentum contra | FECHA lucro | risk_manager:1030 |
| 14 | SPM Micro-Trail | profit 0.8-1.5×ATR | SL → entry + 35% profit | risk_manager:1060 |
| 15 | Early Exit Reversão | tech_strength ≥ 0.45 + profit > 0 | FECHA | main:965 |
| 16 | Early Exit Corte | tech_strength ≥ 0.60 + profit < -$3 | FECHA | main:970 |
| 17 | Early Exit BB+RSI | BB extrema + profit > $1 + RSI 70/30 | FECHA | main:975 |
| 18 | Smart Profit Guard | profit ≥ $5 + 2/3 sinais | FECHA | main:1020 |
| 19 | Smart Profit Guard | profit ≥ $1.50 + 3/3 sinais | FECHA | main:1020 |
| 20 | AIRA Win | profit > $0.50 + IA contra conf ≥ 0.20 | FECHA | main:1220 |
| 21 | AIRA Loss | profit < -$0.50 + IA contra conf ≥ 0.30 | FECHA | main:1230 |
| 22 | Daily Loss | equity loss > 5% balanço | PAUSA operações | risk_manager:605 |

---

## ETAPA 5 — GAPS, CONFLITOS E RISCOS

### ⚠️ Gap 1: AIRA conf ≥ 0.20 muito sensível para WIN

**Regra 20**: AIRA fecha posições em lucro (`profit > $0.50`) se IA contradiz com conf ≥ 0.20. O threshold 0.20 é **extremamente baixo** — quase qualquer sinal oposto fecha. Isso pode fechar trades lucrativos prematuramente durante pullbacks normais antes do TP.

**Risco**: Uma posição XAUUSD com $2 de lucro e IA dando SELL com conf 0.22 (basicamente noise) será fechada.

---

### ⚠️ Gap 2: Sobreposição Early Exit ↔ SPM Momentum ↔ AIRA

Três mecanismos independentes podem tentar fechar a MESMA posição no MESMO ciclo:
- **SPM Momentum Exit**: profit ≥ 0.7×ATR + RSI/EMA/MACD contra
- **Early Exit Camada 1**: tech_strength ≥ 0.45 + profit > 0
- **AIRA**: IA contra com conf ≥ 0.20

Se SPM já fechou no `smart_position_monitor()`, Early Exit e AIRA tentarão fechar um ticket inexistente. O `close_position()` retorna erro silencioso ("Posição não encontrada"), mas gera log de warning desnecessário.

---

### ⚠️ Gap 3: SPM Loss não tem threshold "corte total" para FOREX

Voláteis têm regra 8 (35% ATR + 3 sinais + 25min), mas **forex não tem equivalente**. Se um trade EURUSD está em perda de 55% ATR há 30 minutos com apenas 1 sinal contra, NÃO será cortado (regra 9 exige 70% para 1 sinal). Só o HARD CUT a 120% ATR salva.

**Risco**: Trade forex pode ficar preso entre 55-120% ATR por tempo indefinido sem corte.

---

### ⚠️ Gap 4: BB Profit Lock cooldown fixo 600s (10 min)

O cooldown de 10 min do BB Lock é **independente do timeframe**. Em M5, 10 min = 2 candles, razoável. Mas se o bot for usado em M1 no futuro, 10 min = 10 candles — o BB Lock quase nunca ativará para trades rápidos.

---

### ⚠️ Gap 5: Smart Profit Guard usa thresholds em $ fixos

Regras 18-19 usam `$5.00` e `$1.50` como thresholds absolutos. Esses valores são calibrados para lot 0.1 com os pares atuais. Se lot mudar para 1.0, $5 é trivial; se mudar para 0.01, $5 é inalcançável. Melhor seria usar % do ATR ou múltiplos do risco.

---

### ⚠️ Gap 6: _check_early_exit recalcula indicadores em cada chamada

A cada 10s, `_check_early_exit()` faz `fetch_ohlcv(bars=60)` + `add_indicators()` para CADA posição aberta. Com 6 posições × 30 checks/candle = **180 coletas MT5 por candle** só para early exit. Performance concern em VPS com latência.

---

### ✅ Ponto Positivo: SL nunca retrocede

Tanto breakeven quanto trailing garantem que SL só avança a favor. Validação `new_sl > pos.sl` (BUY) e `new_sl < pos.sl` (SELL) é consistente em todos os mecanismos.

### ✅ Ponto Positivo: BB Lock isola tickets fechados

O `bb_closed` set é passado para o loop SPM, evitando duplo processamento no mesmo ciclo de `smart_position_monitor()`.

### ✅ Ponto Positivo: Ranging detection com override

O sistema não bloqueia cortes indefinidamente — override a 40% (vol) / 60% (fx) garante saída mesmo em ranging. HARD CUT a 120% é rede de segurança final.

---

## ETAPA 6 — RESUMO DA AUDITORIA

### Saúde Geral: **BOA** (7/10)

O sistema de monitoramento é **multicamadas e redundante**, o que é positivo para proteção de capital. A arquitetura breakeven → trailing → SPM → AIRA → early exit cria 5 linhas de defesa.

### Pontos Críticos para Ação:

| Prioridade | Item | Ação Sugerida |
|------------|------|---------------|
| 🔴 Alta | AIRA conf 0.20 fecha wins prematuramente | Subir para ≥ 0.35 ou ≥ 0.40 |
| 🟡 Média | Falta threshold "corte total" forex | Adicionar: 50% ATR + 3 sinais + 25min |
| 🟡 Média | Smart Profit Guard em $ fixos | Migrar para % do ATR × lot_value |
| 🟢 Baixa | 180 fetch_ohlcv/candle no early exit | Cache df_enriched por símbolo com TTL 10s |
| 🟢 Baixa | Sobreposição SPM/EarlyExit/AIRA | Adicionar check `position_exists` antes de close |

### Fluxo Validado:
- ✅ Breakeven ativa corretamente por ATR × mult
- ✅ Trailing progressivo com 3 níveis + lock-in está funcionando
- ✅ BB Lock com máquina de estados touched/beyond é robusta
- ✅ SPM Loss com RANGING detection + HARD CUT 120% é seguro
- ✅ Todas as validações de broker (min_dist, trade_stops_level) estão presentes

---

### Configuração Atual (settings.json)

**Risk Global**:
```json
{
    "max_risk_per_trade_pct": 1.5,
    "max_daily_loss_pct": 5,
    "atr_sl_multiplier": 1.8,
    "atr_tp_multiplier": 2.5,
    "breakeven_activation_pct": 1.0,
    "trailing_stop": {
        "activation_pct": 1.5,
        "step_pct": 0.4
    }
}
```

**Symbol Overrides**:

| Símbolo | Categoria | SL mult | TP mult | BE mult | Trail mult | Step mult |
|---------|-----------|---------|---------|---------|------------|-----------|
| XAUUSD | metals | 2.2 | 2.2 | 0.6 | 0.8 | 0.2 |
| BTCUSD | crypto | 2.8 | 3.5 | 0.7 | 1.0 | 0.25 |
| GBPJPY | forex_volatile | 2.0 | 2.5 | 0.6 | 0.8 | 0.25 |
| EURUSD | forex | 1.8 | 2.5 | 1.0* | 1.5* | 0.4* |
| GBPUSD | forex | 1.8 | 3.0 | 1.0* | 1.5* | 0.4* |
| USDJPY | forex | 1.5 | 2.8 | 1.0* | 1.5* | 0.4* |

*\* = usa global (sem override no symbol_strategies)*
