"""
Oracle Pro — Main Entry Point
Loop principal de trading automatizado.
"""

from __future__ import annotations

import logging
import signal
import sys
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
load_dotenv()  # Carrega variáveis do .env

# Adiciona raiz do projeto ao path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config.config import load_settings, Settings
from modules.data_collector import DataCollector, DataPipeline
from modules.ai_brain import AIBrain, Signal
from modules.execution import OrderExecutor
from modules.risk_manager import RiskManager
from modules.orchestrator import Orchestrator
from modules.automatic_gold import AutomaticGoldEngine
from modules.automatic_synthetics import AutomaticSyntheticsEngine
from modules.resilience import (
    setup_logging,
    ConnectionGuardian,
    HeartbeatMonitor,
    ErrorClassifier,
)

logger = logging.getLogger("oracle_pro.main")


# ═══════════════════════════ Trading Engine ═══════════════════════════════════

class TradingEngine:
    """Orquestra todos os módulos do Oracle Pro."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._running = False

        # Módulos
        self.collector = DataCollector(settings)
        self.pipeline = DataPipeline(settings)
        self.brain = AIBrain(settings)
        self.executor = OrderExecutor(settings)
        self.risk = RiskManager(settings, self.executor)
        self.orchestrator = Orchestrator(settings)
        self.guardian = ConnectionGuardian(settings)
        self.heartbeat = HeartbeatMonitor(settings)

        # ── Motor Restrito (Sidecar) ───────────────────
        self.auto_gold_engine = AutomaticGoldEngine(settings, self.collector, self.risk)

        # ── Motor Sintéticos (Sidecar) ─────────────────
        self.auto_synth_engine = AutomaticSyntheticsEngine(settings, self.collector, self.risk)

        # Controle anti-overtrading
        self._last_trade_time: dict[str, float] = {}    # symbol → timestamp
        self._last_direction: dict[str, str] = {}       # symbol → "BUY"/"SELL"
        self._cooldown_seconds = 900  # 15 min cooldown — 3 candles M5 (alinhado com AutoGold)

    # ── Inicialização ────────────────────────────────────────────────────────

    def start(self) -> None:
        """Conecta ao MT5 e inicia o loop de trading."""
        logger.info("=" * 60)
        logger.info("  ORACLE PRO — Sistema de Trading Automatizado")
        logger.info("  Símbolos: %s | Timeframe: %s",
                     ", ".join(self._settings.trading.symbols),
                     self._settings.trading.timeframe)
        if self._settings.automatic_synthetics.enabled:
            logger.info("  Sintéticos ATIVADOS: %s",
                         ", ".join(self._settings.automatic_synthetics.active_symbols))
        logger.info("=" * 60)

        if not self.collector.connect():
            logger.critical("Não foi possível conectar ao MT5. Encerrando.")
            sys.exit(1)

        # Tenta carregar modelo LSTM pré-treinado
        try:
            self.brain.lstm.load()
            logger.info("Modelo LSTM carregado com sucesso.")
        except Exception:
            logger.warning(
                "Modelo LSTM não encontrado. Execute o modo de treinamento primeiro."
            )

        self._running = True
        self._main_loop()

    def stop(self) -> None:
        """Encerramento gracioso."""
        logger.info("Encerrando Oracle Pro...")
        self._running = False
        self.collector.disconnect()
        logger.info("Sistema encerrado com segurança.")

    # ── Loop Principal ───────────────────────────────────────────────────────

    def _main_loop(self) -> None:
        """Loop contínuo: coleta → análise → decisão → execução → monitoramento."""
        cycle = 0

        while self._running:
            cycle += 1
            try:
                # ── 0. Verificar conexão ─────────────────────────────────────
                if not self.guardian.ensure_connection():
                    self.orchestrator.on_error("Conexão MT5 perdida irrecuperável")
                    self.stop()
                    break

                # ── 1. Heartbeat ─────────────────────────────────────────────
                if self.heartbeat.should_beat():
                    status = self.heartbeat.beat()
                    self.orchestrator.on_heartbeat(status)

                # ── 2. Verificar limite de risco diário ──────────────────────
                if not self.risk.check_daily_loss_limit():
                    logger.warning("Limite de perda diária atingido. Pausando.")
                    self.orchestrator.on_risk_alert(self.risk.risk_summary())
                    time.sleep(60)
                    continue

                # ── 3. Iterar sobre cada símbolo ─────────────────────────────
                for symbol in self._settings.trading.symbols:
                    self._process_symbol(symbol, cycle)

                # ── 3b. Processar sintéticos (se ativado) ────────────────────
                if self._settings.automatic_synthetics.enabled:
                    for synth_sym in self.auto_synth_engine.get_active_symbols():
                        self._process_synthetic_symbol(synth_sym, cycle)

                # ── 4. Breakeven nas posições abertas ──────────────────────
                self.risk.apply_breakeven()

                # ── 5. Trailing Stop em TODAS as posições abertas ────────────
                self.risk.apply_trailing_stop()

                # ── 6. Monitorar posições sintéticas (trailing + spike protection) ─
                if self._settings.automatic_synthetics.enabled:
                    self._monitor_synthetic_positions()

                # ── 7. Aguardar próximo ciclo ────────────────────────────────
                self._wait_next_candle()

            except KeyboardInterrupt:
                self.stop()
                break

            except Exception as exc:
                classification = ErrorClassifier.classify(0, str(exc))
                logger.error("Erro no ciclo %d [%s]: %s", cycle, classification, exc)
                self.orchestrator.on_error(str(exc), {"cycle": cycle, "class": classification})

                if classification == "FATAL":
                    self.stop()
                    break

                time.sleep(self._settings.resilience.retry_delay_seconds)

    # ── Processar um símbolo ─────────────────────────────────────────────────

    def _process_symbol(self, symbol: str, cycle: int) -> None:
        """Executa o ciclo completo de análise e decisão para um símbolo."""
        try:
            # ── Cooldown: evita overtrading no mesmo símbolo ─────────────
            last_time = self._last_trade_time.get(symbol, 0)
            if time.time() - last_time < self._cooldown_seconds:
                return  # silencioso — aguardar cooldown

            # Coletar dados
            df = self.collector.fetch_ohlcv(symbol=symbol, bars=500)
            if df.empty:
                logger.warning("[%s] Sem dados. Pulando.", symbol)
                return

            # Pipeline de pré-processamento
            df_clean = self.pipeline.clean(df)
            df_enriched = self.pipeline.add_indicators(df_clean)
            df_normalized = self.pipeline.normalize(df_enriched, fit=True)

            features = [f for f in self._settings.ai.lstm.features
                        if f in df_normalized.columns]
            X, _ = self.pipeline.create_sequences(
                df_normalized, features,
                seq_length=self._settings.ai.lstm.sequence_length,
            )

            if len(X) == 0:
                logger.warning("[%s] Sequência insuficiente para predição.", symbol)
                return

            X_latest = X[-1:].copy()

            # Gerar sinal IA
            signal = self.brain.generate_signal(
                df=df_enriched,
                X_latest=X_latest,
                headlines=None,
                symbol=symbol,
            )

            self.orchestrator.on_signal({
                "symbol": symbol,
                "direction": signal.direction,
                "strength": signal.strength,
                "regime": signal.regime.name,
                "sentiment": signal.sentiment_score,
                "confidence": signal.confidence,
                "cycle": cycle,
            })

            # ════════════════════════════════════════════════════════════════════
            # ── BIFURCAÇÃO DE MODO: AUTOMATIC GOLD VS MANUAL/HYBRID ─────────────
            # ════════════════════════════════════════════════════════════════════
            if self._settings.automatic_gold.enabled and self._settings.automatic_gold.tradingMode == "automatic_gold" and symbol == self._settings.automatic_gold.symbol:
                logger.info("[%s] Delegando decisão para AUTOMATIC GOLD Engine (Confidence: %.2f, Dir: %s)", symbol, signal.confidence, signal.direction)
                
                decision = self.auto_gold_engine.generate_decision(
                    ai_confidence=signal.confidence,
                    ai_direction=signal.direction if signal.direction in ("BUY", "SELL") else None
                )
                if not decision.allowed:
                    logger.info("[%s] Auto Gold Bloqueado: %s", symbol, decision.blockReason)
                    return
                
                logger.info("[%s] Auto Gold ALLOWED! Estratégia: %s | Direção: %s", symbol, decision.selectedStrategy, decision.direction)
                
                # Executa diretamente pela decisão rígida do Auto Gold
                try:
                    self.executor.open_position(
                        direction=decision.direction,
                        volume=decision.recommendedLot,
                        sl=decision.stopLoss,
                        tp=decision.takeProfit,
                        comment=f"AutoGold_{decision.selectedStrategy}_{decision.direction}",
                        symbol=symbol,
                    )
                    self._last_trade_time[symbol] = time.time()
                except Exception as e:
                    logger.error("[%s] Falha Crítica ao tentar executar via Auto Gold: %s", symbol, e)
                return  # Interrompe o fluxo legadonormal

            # ════════════════════════════════════════════════════════════════════
            # ── FLUXO PADRÃO LEGADO (MANUAL) ────────────────────────────────────
            # ════════════════════════════════════════════════════════════════════

            # Executar se sinal válido + filtro de qualidade
            if signal.direction in ("BUY", "SELL"):
                # ── Consistência: não inverter direção rapidamente ────────
                last_dir = self._last_direction.get(symbol)
                if last_dir and last_dir != signal.direction:
                    # Modo agressivo M1: permite inversão com conf >= 0.18 (alinhado com min_confidence)
                    if signal.confidence < 0.18:
                        logger.info(
                            "[%s] %s ignorado — última operação foi %s (evitar flip-flop).",
                            symbol, signal.direction, last_dir,
                        )
                        return

                filter_result = self._signal_quality_filter(
                    signal.direction, df_enriched, symbol
                )
                if filter_result == "ALLOW":
                    self._execute_signal(signal, df_enriched, symbol)
                elif filter_result == "REVERSAL":
                    self._execute_signal(signal, df_enriched, symbol)
                    logger.info(
                        "[%s] %s executado como SCALP contra-tendência (RSI extremo).",
                        symbol, signal.direction,
                    )
                else:
                    logger.info(
                        "[%s] Sinal %s REJEITADO — contra tendência HTF sem reversão RSI.",
                        symbol, signal.direction,
                    )

        except Exception as exc:
            logger.error("[%s] Erro ao processar: %s", symbol, exc)

    # ── Processar símbolo sintético ──────────────────────────────────────────

    def _process_synthetic_symbol(self, symbol: str, cycle: int) -> None:
        """Processa um símbolo sintético via AutomaticSyntheticsEngine."""
        try:
            decision = self.auto_synth_engine.generate_decision(
                symbol=symbol,
                ai_confidence=0.5,   # Sintéticos operam primariamente por técnico
                ai_direction=None,
            )

            if not decision.allowed:
                if decision.blockReason and "cooldown" not in decision.blockReason.lower():
                    logger.info("[Synth:%s] Bloqueado: %s", symbol, decision.blockReason)
                return

            logger.info(
                "[Synth:%s] EXECUTANDO: %s | Strat=%s | Lote=%.2f | SL=%.5f TP=%.5f",
                symbol, decision.direction, decision.selectedStrategy,
                decision.recommendedLot, decision.stopLoss, decision.takeProfit,
            )

            self.executor.open_position(
                direction=decision.direction,
                volume=decision.recommendedLot,
                sl=decision.stopLoss,
                tp=decision.takeProfit,
                comment=f"Synth_{decision.selectedStrategy}_{decision.direction}",
                symbol=symbol,
            )
            self._last_trade_time[symbol] = time.time()

            self.orchestrator.on_signal({
                "symbol": symbol,
                "direction": decision.direction,
                "strength": decision.confidenceScore,
                "regime": decision.marketRegime,
                "sentiment": 0.0,
                "confidence": decision.confidenceScore,
                "cycle": cycle,
                "strategy": decision.selectedStrategy,
                "category": decision.category,
            })

        except Exception as exc:
            logger.error("[Synth:%s] Erro ao processar: %s", symbol, exc)

    # ── Filtro de Qualidade Multi-Timeframe ──────────────────────────────────

    def _signal_quality_filter(
        self, direction: str, df_m1: pd.DataFrame, symbol: str
    ) -> str:
        """
        Filtro de confirmação multi-timeframe adaptativo ao perfil.

        Escolhe o HTF de confirmação baseado no timeframe de trading:
          M1  → confirma com M5  (rápido, não bloqueia demais)
          M5  → confirma com M15
          M15 → confirma com H1
          H1  → confirma com H4

        Só bloqueia contra tendência FORTE no HTF (EMA gap > 0.05%).
        RSI em zona de reversão (35/65) permite scalps contra-tendência.

        Retorna: "ALLOW" | "REVERSAL" | "BLOCK"
        """
        import MetaTrader5 as mt5_mod

        try:
            if len(df_m1) < 30:
                return "ALLOW"

            # ── 0. Configurações Macro ───────────────────────
            if not self._settings.ai.adaptive.macro_trend_filter:
                return "ALLOW"

            macro_tf_str = self._settings.ai.adaptive.macro_timeframe  # Ex: "H1"
            
            tf_map = {
                "M1":  mt5_mod.TIMEFRAME_M1,
                "M5":  mt5_mod.TIMEFRAME_M5,
                "M15": mt5_mod.TIMEFRAME_M15,
                "H1":  mt5_mod.TIMEFRAME_H1,
                "H4":  mt5_mod.TIMEFRAME_H4,
                "D1":  mt5_mod.TIMEFRAME_D1,
            }
            htf = tf_map.get(macro_tf_str, mt5_mod.TIMEFRAME_H1)
            htf_label = macro_tf_str

            # ── 1. Tendência no HTF de confirmação ───────────────────────
            htf_trend = "NEUTRAL"
            try:
                rates_htf = mt5_mod.copy_rates_from_pos(symbol, htf, 0, 100)
                if rates_htf is not None and len(rates_htf) >= 60:
                    df_htf = pd.DataFrame(rates_htf)
                    close_htf = df_htf["close"]
                    ema20 = close_htf.ewm(span=20, adjust=False).mean()
                    ema50 = close_htf.ewm(span=50, adjust=False).mean()

                    slope = ema20.iloc[-1] - ema20.iloc[-3]
                    ema_gap_pct = abs(ema20.iloc[-1] - ema50.iloc[-1]) / close_htf.iloc[-1]

                    # Gap ajustado para bloquear mais ruídos no M5. Requer confirmação em tendência consolidada de H1
                    min_gap = 0.0003
                    if ema_gap_pct > min_gap and ema20.iloc[-1] > ema50.iloc[-1] and slope > 0:
                        htf_trend = "UP"
                    elif ema_gap_pct > min_gap and ema20.iloc[-1] < ema50.iloc[-1] and slope < 0:
                        htf_trend = "DOWN"
            except Exception:
                pass

            # ── 2. RSI do timeframe operacional ──────────────────────────
            rsi_val = None
            if "rsi" in df_m1.columns:
                rsi_val = df_m1["rsi"].iloc[-1]

            # ── 2.5 Bollinger Bands Edge Filter (Evitar comprar no topo) ─
            if "bb_upper" in df_m1.columns and "bb_lower" in df_m1.columns:
                bb_upper = df_m1["bb_upper"].iloc[-1]
                bb_lower = df_m1["bb_lower"].iloc[-1]
                close_price = df_m1["close"].iloc[-1]
                
                # Tolerância para não abrir ordens grudadas na margem
                bb_width = bb_upper - bb_lower
                
                if direction == "BUY" and close_price > bb_upper - (bb_width * 0.15):
                    logger.debug("[%s] BLOCK BUY — Preço (%.5f) muito colado na BB Superior (%.5f)", symbol, close_price, bb_upper)
                    return "BLOCK"
                
                if direction == "SELL" and close_price < bb_lower + (bb_width * 0.15):
                    logger.debug("[%s] BLOCK SELL — Preço (%.5f) muito colado na BB Inferior (%.5f)", symbol, close_price, bb_lower)
                    return "BLOCK"

            # ── 3. Decisão ───────────────────────────────────────────────
            aligned = (
                (direction == "BUY" and htf_trend in ("UP", "NEUTRAL"))
                or (direction == "SELL" and htf_trend in ("DOWN", "NEUTRAL"))
            )

            if aligned:
                logger.debug(
                    "[%s] %s alinhado com %s (%s) → ALLOW",
                    symbol, direction, htf_label, htf_trend,
                )
                return "ALLOW"

            # Contra-tendência: permite se RSI estiver em zona de reversão
            if rsi_val is not None:
                if direction == "BUY" and rsi_val <= 35:  # era 30 — modo agressivo M1
                    logger.debug(
                        "[%s] BUY contra %s (%s) mas RSI=%.1f (oversold) → REVERSAL",
                        symbol, htf_label, htf_trend, rsi_val,
                    )
                    return "REVERSAL"
                if direction == "SELL" and rsi_val >= 65:  # era 70 — modo agressivo M1
                    logger.debug(
                        "[%s] SELL contra %s (%s) mas RSI=%.1f (overbought) → REVERSAL",
                        symbol, htf_label, htf_trend, rsi_val,
                    )
                    return "REVERSAL"

            logger.debug(
                "[%s] %s contra %s forte (%s), RSI=%.1f → BLOCK",
                symbol, direction, htf_label, htf_trend, rsi_val or 50,
            )
            return "BLOCK"

        except Exception as exc:
            logger.warning(
                "[%s] Erro no filtro de qualidade: %s — permitindo sinal",
                symbol, exc,
            )
            return "ALLOW"

    # ── Execução de Sinal ────────────────────────────────────────────────────

    def _execute_signal(self, signal: Signal, df, symbol: str = None) -> None:
        """Calcula risk levels e envia a ordem."""
        import MetaTrader5 as mt5

        symbol = symbol or self._settings.trading.symbol
        broker_sym = self._settings.resolve_broker_symbol(symbol)
        info = mt5.symbol_info(broker_sym)
        tick = mt5.symbol_info_tick(broker_sym)
        if tick is None or info is None:
            return

        price = tick.ask if signal.direction == "BUY" else tick.bid
        atr = df["atr"].iloc[-1] if "atr" in df.columns else 0

        # ── Ajuste de SL/TP para ativos altamente voláteis (Crypto) ───────────
        # Em M1, BTC/ETH têm ATR médio de $50-150 por vela.
        # Com atr_sl_multiplier=1.2 do scalping, o SL fica em ~$60 — eliminado
        # por uma única vela normal. Crypto precisa de SL mais folgado.
        CRYPTO_SYMBOLS = {"BTCUSD", "ETHUSD", "LTCUSD", "XRPUSD"}
        adapted = dict(signal.metadata) if signal.metadata else {}
        if symbol.upper() in CRYPTO_SYMBOLS:
            adapted["atr_sl_mult"] = max(adapted.get("atr_sl_mult", 1.2), 2.8)
            adapted["atr_tp_mult"] = max(adapted.get("atr_tp_mult", 1.6), 3.5)
            logger.debug("[%s] Crypto: usando SL/TP mult ampliado (SL=%.1f× TP=%.1f×)",
                         symbol, adapted["atr_sl_mult"], adapted["atr_tp_mult"])

        # Escolhe método de SL/TP: ATR se houver ATR, Fibonacci caso contrário
        if atr > 0:
            levels = self.risk.calculate_levels_atr(
                direction=signal.direction,
                current_price=price,
                atr=atr,
                adapted_params=adapted,
                symbol=symbol,
                signal_strength=signal.strength,
            )
        else:
            levels = self.risk.calculate_levels_fibonacci(
                direction=signal.direction,
                df=df,
                current_price=price,
                symbol=symbol,
            )

        logger.info(
            "Níveis de risco [%s]: SL=%.5f | TP=%.5f | Size=%.2f | RR=%.2f",
            levels.method, levels.stop_loss, levels.take_profit,
            levels.position_size, levels.risk_reward_ratio,
        )

        # Só executa se Risk/Reward for favorável
        min_rr = self._settings.ai.signal_thresholds.min_rr
        if levels.risk_reward_ratio < min_rr:
            logger.info("R/R insuficiente (%.2f < %.2f). Operação descartada.", levels.risk_reward_ratio, min_rr)
            return

        # ── Rejeitar se position_size = 0 (volume_min excede risco) ────
        if levels.position_size <= 0:
            logger.info("[%s] REJEITADO — volume mínimo do broker excede orçamento de risco.", symbol)
            return

        # ── Filtro de spread: SL deve ser ≥ 1.5× spread ─────────────────
        spread_price = info.spread * info.point if info else 0
        sl_dist = abs(price - levels.stop_loss)
        if spread_price > 0 and sl_dist < spread_price * 1.5:
            logger.info(
                "[%s] REJEITADO — SL (%.5f) < 1.5× spread (%.5f). Spread muito alto.",
                symbol, sl_dist, spread_price * 1.5,
            )
            return

        result = self.executor.open_position(
            direction=signal.direction,
            volume=levels.position_size,
            sl=levels.stop_loss,
            tp=levels.take_profit,
            comment=f"Oracle_{signal.regime.name}_{signal.direction}",
            symbol=symbol,
        )

        # Se modo demo-real ativo: logar penalidade de execução sintética
        if self._settings.simulation.real_conditions_mode:
            sim = self._settings.simulation
            broker_sym = self._settings.resolve_broker_symbol(symbol)
            info = mt5.symbol_info(broker_sym)
            _, extra_cost = self.pipeline.apply_real_conditions(
                price=price,
                direction=signal.direction,
                symbol_info=info,
                slippage_points=sim.slippage_points,
                spread_multiplier=sim.spread_multiplier,
            )
            if extra_cost > 0:
                logger.info(
                    "[DEMO-REAL] %s penalidade sintética aplicada: %.5f "
                    "(slippage=%d pts, spread_mult=%.1f×)",
                    symbol, extra_cost,
                    sim.slippage_points, sim.spread_multiplier,
                )

        # Registrar trade para cooldown e consistência
        if result.success:
            self._last_trade_time[symbol] = time.time()
            self._last_direction[symbol] = signal.direction

        self.orchestrator.on_order(result)

    # ── Encerramento Antecipado (Early Exit + Smart Profit Guard) ────────────

    def _check_early_exit(self) -> None:
        """
        Analisa as posições abertas com duas camadas de proteção:

        1. EARLY EXIT (original): Fecha se reversão técnica forte (strength >= 0.45)
           ou Bollinger Band tocada — funciona para qualquer posição em lucro.

        2. SMART PROFIT GUARD (novo): Para posições em lucro significativo (>= $1.50),
           monitora perda de momentum e fecha ANTES de reverter até breakeven.
           Usa 3 indicadores: RSI virando, EMA slope invertendo, MACD enfraquecendo.
           Quanto MAIOR o lucro acumulado, MENOR o threshold para fechar (protege mais).
        """
        positions = self.executor.get_open_positions()
        if not positions:
            return

        import MetaTrader5 as mt5
        now_ts = time.time()
        for pos in positions:
            try:
                # ── Cooldown: ignorar posições abertas há menos de 10 min ────
                open_time_ts = pos.time
                if (now_ts - open_time_ts) < 600:  # 2 candles M5
                    continue

                df = self.collector.fetch_ohlcv(symbol=pos.symbol, bars=60)
                if df.empty:
                    continue

                df_clean = self.pipeline.clean(df)
                df_enriched = self.pipeline.add_indicators(df_clean)

                tech_direction, tech_strength = self.brain._technical_signal(df_enriched)

                current_close = df_enriched["close"].iloc[-1]
                current_high = df_enriched["high"].iloc[-1]
                current_low = df_enriched["low"].iloc[-1]
                bb_upper = df_enriched["bb_upper"].iloc[-1]
                bb_lower = df_enriched["bb_lower"].iloc[-1]

                reversal = False
                reason = ""

                # ── Camada 1: Early Exit Original (reversão forte) ───────
                # Para reversão de tendência: só fecha se posição em lucro OU
                # se perda > $3 com reversão muito forte (>= 0.60) para cortar perdas
                if pos.type == mt5.ORDER_TYPE_BUY:
                    if tech_direction == "SELL" and tech_strength >= 0.45:
                        if pos.profit > 0:
                            reversal = True
                            reason = f"Tendência rev (Força: {tech_strength:.2f})"
                        elif pos.profit < -3.0 and tech_strength >= 0.60:
                            reversal = True
                            reason = f"Corte de perda — reversão forte (Força: {tech_strength:.2f}, Lucro: ${pos.profit:.2f})"
                    elif current_high >= bb_upper and pos.profit > 0:
                        reversal = True
                        reason = f"Bollinger Superior tocada ({current_high:.5f} >= {bb_upper:.5f})"
                elif pos.type == mt5.ORDER_TYPE_SELL:
                    if tech_direction == "BUY" and tech_strength >= 0.45:
                        if pos.profit > 0:
                            reversal = True
                            reason = f"Tendência rev (Força: {tech_strength:.2f})"
                        elif pos.profit < -3.0 and tech_strength >= 0.60:
                            reversal = True
                            reason = f"Corte de perda — reversão forte (Força: {tech_strength:.2f}, Lucro: ${pos.profit:.2f})"
                    elif current_low <= bb_lower and pos.profit > 0:
                        reversal = True
                        reason = f"Bollinger Inferior tocada ({current_low:.5f} <= {bb_lower:.5f})"

                # ── Camada 2: Smart Profit Guard (perda de momentum) ─────
                if not reversal and pos.profit >= 1.50:
                    spg_close, spg_reason = self._smart_profit_guard(
                        pos, df_enriched, tech_direction, tech_strength
                    )
                    if spg_close:
                        reversal = True
                        reason = spg_reason

                if reversal:
                    logger.warning(
                        "[%s] EARLY EXIT acionado (Posição #%d, Lucro: $%.2f). %s",
                        pos.symbol, pos.ticket, pos.profit, reason
                    )
                    close_res = self.executor.close_position(pos.ticket)
                    if close_res:
                        self._last_trade_time[pos.symbol] = time.time() + 90
                        self.orchestrator.on_error(
                            f"Early Exit acionado em {pos.symbol}",
                            {"symbol": pos.symbol, "ticket": pos.ticket, "new_trend": tech_direction}
                        )

            except Exception as exc:
                logger.error("Erro no verificação de Early Exit [%s]: %s", pos.symbol, exc)

    def _smart_profit_guard(
        self, pos, df: pd.DataFrame, tech_dir: str, tech_strength: float
    ) -> tuple:
        """
        Monitora posição em lucro e decide se deve fechar para proteger ganho.
        Usa um sistema de "sinais de alerta" (0 a 3):

        - RSI virando contra a posição (momentum enfraquecendo)
        - EMA curta mudando slope (tendência perdendo força)
        - Sinal técnico oposto (mesmo que fraco, < 0.45)

        Quanto MAIOR o lucro ($), MENOS sinais são necessários para fechar.
        - Lucro >= $5.00 → fecha com 2 sinais (protege agressivamente)
        - Lucro >= $1.50 → fecha com 3 sinais (precisa confirmar mais)

        Retorna: (deve_fechar: bool, motivo: str)
        """
        import MetaTrader5 as mt5

        warnings = 0
        details = []

        is_buy = pos.type == mt5.ORDER_TYPE_BUY

        # ── Sinal 1: RSI virando contra ──────────────────────────────────
        if "rsi" in df.columns and len(df) >= 3:
            rsi_now = df["rsi"].iloc[-1]
            rsi_prev = df["rsi"].iloc[-3]  # 3 candles atrás para evitar ruído

            if is_buy and rsi_now < rsi_prev and rsi_now < 55:
                # BUY: RSI caindo e abaixo de 55 = momentum de compra enfraquecendo
                warnings += 1
                details.append(f"RSI caindo ({rsi_prev:.0f}→{rsi_now:.0f})")
            elif not is_buy and rsi_now > rsi_prev and rsi_now > 45:
                # SELL: RSI subindo e acima de 45 = momentum de venda enfraquecendo
                warnings += 1
                details.append(f"RSI subindo ({rsi_prev:.0f}→{rsi_now:.0f})")

        # ── Sinal 2: MACD Histogram enfraquecendo ────────────────────
        if "macd_hist" in df.columns and len(df) >= 3:
            hist_now = df["macd_hist"].iloc[-1]
            hist_prev = df["macd_hist"].iloc[-3]

            if is_buy and hist_now < hist_prev and hist_now < 0:
                # BUY: histograma caindo e negativo = momentum comprador sumindo
                warnings += 1
                details.append(f"MACD enfraquecendo ({hist_prev:.5f}→{hist_now:.5f})")
            elif not is_buy and hist_now > hist_prev and hist_now > 0:
                # SELL: histograma subindo e positivo = momentum vendedor sumindo
                warnings += 1
                details.append(f"MACD enfraquecendo ({hist_prev:.5f}→{hist_now:.5f})")

        # ── Sinal 3: Sinal técnico oposto (mesmo fraco) ─────────────────
        if is_buy and tech_dir == "SELL" and tech_strength >= 0.20:
            warnings += 1
            details.append(f"Técnica oposta SELL ({tech_strength:.2f})")
        elif not is_buy and tech_dir == "BUY" and tech_strength >= 0.20:
            warnings += 1
            details.append(f"Técnica oposta BUY ({tech_strength:.2f})")

        # ── Decisão: threshold adaptativo baseado no lucro ───────────────
        # Mais lucro = mais agressivo na proteção
        if pos.profit >= 5.00:
            threshold = 2  # Lucro alto: fecha com 2 sinais
        else:
            threshold = 3  # Lucro moderado: fecha com 3 sinais (todos alinhados)

        if warnings >= threshold:
            reason = f"Smart Profit Guard: {warnings}/3 alertas ({', '.join(details)})"
            return True, reason

        return False, ""

    # ── Monitor Boom/Crash — Saída Rápida Pós-Spike ─────────────────────────

    def _monitor_synthetic_positions(self) -> None:
        """
        Monitora TODAS as posições sintéticas (Boom/Crash + Volatility).

        Boom/Crash (SL hard como safety net + soft IA monitoring):
        - Hard SL no broker: max(ATR×3.5, spike×1.2) — safety net real
        - Spike Recovery: IA analisa se drift está intacto (manter) ou quebrou (fechar)
        - Catastrófico: perda > 5× ATR → saída forçada (antes do hard SL)
        - Drawdown slope: fecha se PnL cai muito rápido (ATR/min)
        - Trailing baseado em pico de lucro
        - Breakeven após 2 velas M5 (10min) em lucro
        - Alvo: 5 velas M5 (25min) com lucro
        - Máximo: 15 velas M5 (75min) forçar saída
        - Move SL para proteger lucro quando em positivo

        Volatility:
        - Breakeven agressivo (após 0.1% de lucro em pontos)
        - Trailing progressivo (5 faixas: 25%/40%/55%/70%/80%)
        """
        import MetaTrader5 as mt5

        positions = self.executor.get_open_positions()
        if not positions:
            return

        synth_names = ("Boom", "Crash", "Volatility")

        # Tempos em segundos para M5 candles
        M5_SECS = 300           # 1 vela M5
        BE_TIME = M5_SECS * 2   # Breakeven após 2 velas (10min)
        TARGET_TIME = M5_SECS * 5   # Alvo: 5 velas (25min)

        for pos in positions:
            try:
                if not any(sn in pos.symbol for sn in synth_names):
                    continue

                tick = mt5.symbol_info_tick(pos.symbol)
                if not tick:
                    continue

                info = mt5.symbol_info(pos.symbol)
                if not info:
                    continue

                is_boom_crash = "Boom" in pos.symbol or "Crash" in pos.symbol
                is_buy = (pos.type == mt5.ORDER_TYPE_BUY)
                digits = info.digits
                min_dist = info.trade_stops_level * info.point

                # PnL em pontos
                if is_buy:
                    current_price = tick.bid
                    current_pnl_pts = current_price - pos.price_open
                else:
                    current_price = tick.ask
                    current_pnl_pts = pos.price_open - current_price

                age_seconds = time.time() - pos.time

                # ATR proxy: 0.1% do preço para Boom/Crash, 0.15% para Volatility
                atr_proxy = pos.price_open * (0.001 if is_boom_crash else 0.0015)

                # Na primeira checagem (< 30s), margem extra por spread de entrada
                if age_seconds < 30 and is_boom_crash:
                    atr_proxy *= 2.0

                # Track peak profit
                peak_key = f"_synth_peak_{pos.ticket}"
                prev_peak = getattr(self, peak_key, 0.0)
                current_peak = max(prev_peak, current_pnl_pts)
                setattr(self, peak_key, current_peak)

                # v4: Drawdown slope monitoring — fecha se PnL cai muito rápido
                slope_key = f"_synth_slope_{pos.ticket}"
                prev_snapshot = getattr(self, slope_key, None)
                now_ts = time.time()
                if prev_snapshot is not None:
                    prev_pnl, prev_ts = prev_snapshot
                    elapsed_min = (now_ts - prev_ts) / 60.0
                    if elapsed_min >= 0.5:  # mínimo 30s entre medições
                        pnl_drop = prev_pnl - current_pnl_pts  # positivo = piora
                        slope_atr_per_min = pnl_drop / (atr_proxy * elapsed_min) if atr_proxy > 0 else 0
                        max_slope = self._settings.automatic_synthetics.drawdown_slope_atr_per_min
                        if slope_atr_per_min > max_slope and current_pnl_pts < 0 and age_seconds > 60:
                            logger.warning(
                                "[%s] DRAWDOWN SLOPE #%d: PnL caindo %.2f ATR/min (max=%.1f). "
                                "PnL=%.2f pts, Profit=$%.2f — fechando.",
                                pos.symbol, pos.ticket, slope_atr_per_min, max_slope,
                                current_pnl_pts, pos.profit
                            )
                            self.executor.close_position(pos.ticket)
                            self.auto_synth_engine.record_trade_result(pos.symbol, "loss")
                            self._cleanup_peak(peak_key, pos.symbol)
                            if hasattr(self, slope_key):
                                delattr(self, slope_key)
                            continue
                        setattr(self, slope_key, (current_pnl_pts, now_ts))
                else:
                    setattr(self, slope_key, (current_pnl_pts, now_ts))

                # ═══ BOOM/CRASH: Anti-Spike Trend Continuation (SEM SL fixo) ═══
                if is_boom_crash:
                    # Regra 1: SPIKE RECOVERY — perda > 1 ATR → analisa se drift recupera
                    # Spikes são temporários; drift constante => maioria recupera
                    if current_pnl_pts < -atr_proxy:
                        # Catastrófico: perda > 5× ATR → saída forçada (evento anormal)
                        if current_pnl_pts < -atr_proxy * 5:
                            logger.warning(
                                "[%s] CATASTROPHIC EXIT #%d: Perda %.2f pts > 5×ATR (%.2f). Profit=$%.2f",
                                pos.symbol, pos.ticket, abs(current_pnl_pts), atr_proxy * 5, pos.profit
                            )
                            self.executor.close_position(pos.ticket)
                            self.auto_synth_engine.record_trade_result(pos.symbol, "catastrophic")
                            self._cleanup_peak(peak_key, pos.symbol)
                            continue

                        # Spike normal: analisar se drift está intacto
                        spike_key = f"_spike_analyzed_{pos.ticket}"
                        last_analysis = getattr(self, spike_key, 0)
                        # Re-analisa a cada 60s durante spike (não spam)
                        if time.time() - last_analysis > 60:
                            setattr(self, spike_key, time.time())
                            pos_dir = "BUY" if is_buy else "SELL"
                            should_keep, reason = self.auto_synth_engine.analyze_spike_recovery(
                                pos.symbol, pos_dir
                            )
                            if should_keep:
                                logger.info(
                                    "[%s] SPIKE HOLD #%d: Perda=%.2f pts, MANTENDO — %s",
                                    pos.symbol, pos.ticket, abs(current_pnl_pts), reason
                                )
                                # Reset peak para evitar trailing falso após spike
                                setattr(self, peak_key, 0.0)
                                continue  # IA decidiu MANTER → pular trailing/regras
                            else:
                                logger.warning(
                                    "[%s] SPIKE CLOSE #%d: Perda=%.2f pts, DRIFT QUEBRADO — %s. Profit=$%.2f",
                                    pos.symbol, pos.ticket, abs(current_pnl_pts), reason, pos.profit
                                )
                                self.executor.close_position(pos.ticket)
                                self.auto_synth_engine.record_trade_result(pos.symbol, "loss")
                                self._cleanup_peak(peak_key, pos.symbol)
                                if hasattr(self, spike_key):
                                    delattr(self, spike_key)
                                continue
                        else:
                            # Dentro do cooldown de 60s — spike já analisado, pular trailing
                            continue

                    # Regra 2: TRAILING — lucro > 0.5 ATR e perde 40% do pico
                    if current_peak > atr_proxy * 0.5 and current_pnl_pts < current_peak * 0.6:
                        logger.info(
                            "[%s] TRAILING EXIT #%d: Pico=%.2f, Atual=%.2f, Profit=$%.2f",
                            pos.symbol, pos.ticket, current_peak, current_pnl_pts, pos.profit
                        )
                        self.executor.close_position(pos.ticket)
                        self.auto_synth_engine.record_trade_result(pos.symbol, "win" if pos.profit > 0 else "loss")
                        self._cleanup_peak(peak_key, pos.symbol)
                        continue

                    # Regra 3: BREAKEVEN — após 2 velas M5 (10min) em lucro, seta SL de proteção
                    if age_seconds >= BE_TIME and current_pnl_pts > 0:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts, min_dist, digits, is_buy)

                    # Regra 4: TARGET — 5+ velas M5 (25min) com lucro → fechar
                    if age_seconds >= TARGET_TIME and pos.profit > 0:
                        logger.info(
                            "[%s] M5 TARGET #%d: %.0fs (%.0f velas M5), Profit=$%.2f — capturado!",
                            pos.symbol, pos.ticket, age_seconds, age_seconds / M5_SECS, pos.profit
                        )
                        self.executor.close_position(pos.ticket)
                        self.auto_synth_engine.record_trade_result(pos.symbol, "win")
                        self._cleanup_peak(peak_key, pos.symbol)
                        continue

                    # Regra 5: MAX TIME — 15+ velas M5 (75min) → fecha (ampliado para recovery)
                    if age_seconds >= M5_SECS * 15:
                        logger.warning(
                            "[%s] TIME MAX #%d: %.0fs (%.0f velas M5), Profit=$%.2f — fechando.",
                            pos.symbol, pos.ticket, age_seconds, age_seconds / M5_SECS, pos.profit
                        )
                        self.executor.close_position(pos.ticket)
                        self.auto_synth_engine.record_trade_result(pos.symbol, "win" if pos.profit > 0 else "loss")
                        self._cleanup_peak(peak_key, pos.symbol)
                        continue

                    # Regra 6: MOVER SL para proteger lucro (quando em lucro, se breakeven não já aplicou)
                    elif current_pnl_pts > atr_proxy * 0.5:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts, min_dist, digits, is_buy)

                # ═══ VOLATILITY: Trailing ULTRA-AGRESSIVO (5 faixas) ═══
                else:
                    # Faixa 0 (BREAKEVEN): lucro > 0.03% (~10 pts Vol75)
                    # Ativa CEDO — acima do spread → trava 25% (≈ breakeven)
                    micro_threshold = pos.price_open * 0.0003
                    if current_pnl_pts > micro_threshold:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.25)

                    # Faixa 1: lucro > 0.06% (~21 pts Vol75) → trava 40%
                    be_threshold = pos.price_open * 0.0006
                    if current_pnl_pts > be_threshold:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.40)

                    # Faixa 2: lucro > 0.15% (~52 pts Vol75) → trava 55%
                    mid_threshold = pos.price_open * 0.0015
                    if current_pnl_pts > mid_threshold:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.55)

                    # Faixa 3: lucro > 0.3% (~104 pts Vol75) → trava 70%
                    good_threshold = pos.price_open * 0.003
                    if current_pnl_pts > good_threshold:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.70)

                    # Faixa 4: lucro > 0.6% (~207 pts Vol75) → trava 80%
                    big_threshold = pos.price_open * 0.006
                    if current_pnl_pts > big_threshold:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.80)

                    # Trailing exit: perde 40% do pico (quando pico > 0.06%)
                    if current_peak > be_threshold and current_pnl_pts < current_peak * 0.60:
                        logger.info(
                            "[%s] VOL TRAILING EXIT #%d: Pico=%.2f, Atual=%.2f (%.0f%% do pico), Profit=$%.2f",
                            pos.symbol, pos.ticket, current_peak, current_pnl_pts,
                            (current_pnl_pts / current_peak * 100) if current_peak > 0 else 0, pos.profit
                        )
                        self.executor.close_position(pos.ticket)
                        self.auto_synth_engine.record_trade_result(pos.symbol, "win" if pos.profit > 0 else "loss")
                        self._cleanup_peak(peak_key, pos.symbol)
                        continue

            except Exception as exc:
                logger.debug("Erro monitor sintéticos [%s]: %s", pos.symbol, exc)

    def _move_sl_to_protect(self, pos, current_price: float, pnl_pts: float,
                            min_dist: float, digits: int, is_buy: bool,
                            lock_pct: float = 0.50) -> None:
        """Move SL para proteger lucro: trava lock_pct% do lucro em pontos.
        Threshold mínimo de 0.01% do preço para evitar spam de updates."""
        import MetaTrader5 as mt5

        lock_dist = pnl_pts * lock_pct

        # Threshold mínimo: só atualiza se mudança > 0.01% do preço de entrada
        # (~3.5 pts Vol75, suficiente para evitar spam mas permite tier upgrades)
        min_change = pos.price_open * 0.0001

        if is_buy:
            new_sl = round(pos.price_open + lock_dist, digits)
            max_allowed = round(current_price - min_dist, digits) if min_dist > 0 else current_price
            new_sl = min(new_sl, max_allowed)
            # Só move se acima do SL atual e acima da entrada
            if new_sl > pos.sl and new_sl > pos.price_open:
                sl_change = abs(new_sl - pos.sl)
                if sl_change >= min_change and round(new_sl, digits) != round(pos.sl, digits):
                    self.executor.modify_position(pos.ticket, sl=new_sl, tp=pos.tp)
                    logger.info(
                        "[%s] SL PROTECT BUY #%d: SL %.5f → %.5f (travou %.0f%% de %.2f pts, $%.2f)",
                        pos.symbol, pos.ticket, pos.sl, new_sl, lock_pct * 100, pnl_pts, pos.profit
                    )
        else:
            new_sl = round(pos.price_open - lock_dist, digits)
            min_allowed = round(current_price + min_dist, digits) if min_dist > 0 else current_price
            new_sl = max(new_sl, min_allowed)
            # Só move se abaixo do SL atual e abaixo da entrada
            if (new_sl < pos.sl or pos.sl == 0) and new_sl < pos.price_open:
                sl_change = abs(new_sl - pos.sl)
                if sl_change >= min_change and round(new_sl, digits) != round(pos.sl, digits):
                    self.executor.modify_position(pos.ticket, sl=new_sl, tp=pos.tp)
                    logger.info(
                        "[%s] SL PROTECT SELL #%d: SL %.5f → %.5f (travou %.0f%% de %.2f pts, $%.2f)",
                        pos.symbol, pos.ticket, pos.sl, new_sl, lock_pct * 100, pnl_pts, pos.profit
                    )

    def _cleanup_peak(self, peak_key: str, symbol: str) -> None:
        """Limpa tracking de pico, slope e registra trade time."""
        if hasattr(self, peak_key):
            delattr(self, peak_key)
        # Limpar slope tracking correspondente
        slope_key = peak_key.replace("_synth_peak_", "_synth_slope_")
        if hasattr(self, slope_key):
            delattr(self, slope_key)
        self._last_trade_time[symbol] = time.time()

    # ── Aguardar próximo candle ──────────────────────────────────────────────

    def _wait_next_candle(self) -> None:
        """Aguarda o próximo candle, mas checa trailing/breakeven a cada 10s."""
        tf_map = {"M1": 60, "M5": 300, "M15": 900, "M30": 1800,
                  "H1": 3600, "H4": 14400, "D1": 86400}
        interval = tf_map.get(self._settings.trading.timeframe, 300)

        now = time.time()
        next_candle = ((now // interval) + 1) * interval
        wait = max(1, next_candle - now + 2)  # +2s de margem

        logger.debug("Aguardando %.0fs até o próximo candle (risk check a cada 10s).", wait)

        # Em vez de dormir o tempo todo, checa trailing/breakeven periodicamente
        # Se tiver posições sintéticas, checa a cada 3s (proteção ativa)
        has_synth = False
        if self._settings.automatic_synthetics.enabled:
            import MetaTrader5 as mt5
            for p in (self.executor.get_open_positions() or []):
                if any(sn in p.symbol for sn in ("Boom", "Crash", "Volatility")):
                    has_synth = True
                    break
        check_interval = 3 if has_synth else 10
        elapsed = 0.0
        while elapsed < wait:
            sleep_time = min(check_interval, wait - elapsed)
            time.sleep(sleep_time)
            elapsed += sleep_time

            # Verificar trailing/breakeven entre candles (exceto último ciclo)
            if elapsed < wait:
                try:
                    self.risk.apply_breakeven()
                    self.risk.apply_trailing_stop()
                    self._check_early_exit()  # Consulta IA para ver reversões
                    # Monitor rápido de sintéticos (trailing + spike protection)
                    if self._settings.automatic_synthetics.enabled:
                        self._monitor_synthetic_positions()
                except Exception as exc:
                    logger.debug("Risk/Exit check entre candles: %s", exc)


# ═══════════════════════════ Train Mode ══════════════════════════════════════

def train_model(settings: Settings) -> None:
    """
    Modo de treinamento offline do modelo LSTM.
    Treina com múltiplos símbolos e custos reais de transação embutidos no label.
    Isso melhora drasticamente a generalização para conta real.
    """
    logger.info("Iniciando modo de TREINAMENTO com simulação de custo real ...")

    collector = DataCollector(settings)
    if not collector.connect():
        logger.critical("Falha na conexão.")
        return

    pipeline = DataPipeline(settings)
    brain = AIBrain(settings)

    # Calcular custo de transação percentual estimado (spread + slippage + comissão)
    # Valor típico para Forex/Gold em conta real: 0.02%–0.05%
    sim = settings.simulation
    transaction_cost_pct = 0.0
    if sim.training.spread_cost_in_training:
        # Estima custo baseado na configuração de simulação
        # Ex: XAUUSD spread=20pts=.020 × mult=2 + slip=8pts=.008 ≈ 0.028/preco_medio_ouro
        # Usando um custo percentual genérico conservador
        transaction_cost_pct = (sim.slippage_points * 0.00001) + (sim.commission_per_lot / 10000)
        transaction_cost_pct = max(0.0001, transaction_cost_pct)  # mínimo 0.01%
        logger.info("Custo de transação no treinamento: %.4f%% por trade",
                    transaction_cost_pct * 100)

    # Símbolos para treino: usa os mesmos configurados em trading.symbols
    # Filtra instrumentos sem histórico M5 suficiente no MT5 (índices, petróleo, etc.)
    # que podem causar falhas na coleta de dados
    # Prioridade: trading.symbols → simulation.training.symbols (fallback)
    _SUPPORTED_FOR_TRAINING = {
        # Forex majors
        "EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD",
        # Metals
        "XAUUSD", "XAUEUR", "XAGUSD",
        # Crypto (disponível 24/7)
        "BTCUSD", "ETHUSD", "LTCUSD",
        # Forex minor/exóticos que geralmente têm dados
        "EURGBP", "EURJPY", "GBPJPY", "AUDJPY", "CADJPY",
    }

    trading_symbols = [s for s in settings.trading.symbols if s in _SUPPORTED_FOR_TRAINING]
    fallback_symbols = sim.training.symbols

    if trading_symbols:
        train_symbols = trading_symbols
        logger.info("Usando símbolos de trading configurados para treino: %s", ", ".join(train_symbols))
    else:
        train_symbols = fallback_symbols
        logger.warning("Nenhum símbolo de trading compatível com treino. Usando fallback: %s",
                       ", ".join(train_symbols))

    bars_per_symbol = sim.training.bars_per_symbol

    # Avisar sobre símbolos ignorados
    ignored = [s for s in settings.trading.symbols if s not in _SUPPORTED_FOR_TRAINING]
    if ignored:
        logger.info("Símbolos ignorados no treino (sem histórico M5 suficiente): %s", ", ".join(ignored))

    logger.info("Coletando dados de %d símbolos (%d velas M5 cada): %s",
                len(train_symbols), bars_per_symbol, ", ".join(train_symbols))


    all_X, all_y = [], []
    for sym in train_symbols:
        logger.info("  └─ Processando %s ...", sym)
        df = collector.fetch_ohlcv(symbol=sym, bars=bars_per_symbol)
        if df.empty:
            logger.warning("  Sem dados para %s. Pulando.", sym)
            continue
        try:
            X_sym, y_sym = pipeline.run(df, transaction_cost_pct=transaction_cost_pct)
            all_X.append(X_sym)
            all_y.append(y_sym)
            logger.info("  %s: %d amostras | Sinal UP=%.1f%% DOWN=%.1f%%",
                        sym, len(X_sym),
                        float(y_sym.mean()) * 100,
                        (1 - float(y_sym.mean())) * 100)
        except Exception as exc:
            logger.error("  Erro ao processar %s: %s", sym, exc)

    if not all_X:
        logger.error("Nenhum dado coletado. Abortando treinamento.")
        collector.disconnect()
        return

    import numpy as np
    X = np.concatenate(all_X, axis=0)
    y = np.concatenate(all_y, axis=0)

    # Embaralhar (importante para mix de símbolos)
    idx = np.random.permutation(len(X))
    X, y = X[idx], y[idx]

    logger.info("Dataset final: X=%s | y=%s", X.shape, y.shape)
    logger.info("Taxa de labels UP: %.1f%% | DOWN: %.1f%%", float(y.mean()) * 100, (1 - float(y.mean())) * 100)

    # Treina modelo GLOBAL
    brain.lstm.build(input_shape=(X.shape[1], X.shape[2]))
    history = brain.lstm.train(X, y)

    # Salva modelo global
    brain.lstm.save()
    logger.info(
        "\n" + "=" * 60 + "\n"
        "  TREINAMENTO GLOBAL CONCLUÍDO\n"
        "  Acurácia final (val): %.4f\n"
        "  Símbolos: %s\n"
        "  Amostras: %d | Custo tx embutido: %.4f%%\n" +
        "=" * 60,
        history["val_accuracy"][-1],
        ", ".join(train_symbols),
        len(X),
        transaction_cost_pct * 100,
    )

    # ── Treinamento por CATEGORIA (metals / forex / crypto) ──────────────────
    # Cada categoria treina um LSTM especializado com dados específicos
    CATEGORY_SYMBOLS = {
        "metals":  [s for s in train_symbols if s in {"XAUUSD", "XAGUSD", "XAUEUR"}],
        "forex":   [s for s in train_symbols if s in {
            "EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD",
            "USDCHF", "NZDUSD", "EURGBP", "EURJPY", "GBPJPY",
        }],
        "crypto":  [s for s in train_symbols if s in {"BTCUSD", "ETHUSD", "LTCUSD"}],
    }
    CATEGORY_MODELS = {
        "metals": "models/lstm_metals.keras",
        "forex":  "models/lstm_forex.keras",
        "crypto": "models/lstm_crypto.keras",
    }

    for category, cat_symbols in CATEGORY_SYMBOLS.items():
        if not cat_symbols:
            logger.info("Categoria '%s': nenhum símbolo disponível, pulando.", category)
            continue

        logger.info("\nTreinando modelo especializado: %s (%s) [Transfer Learning]",
                    category, ", ".join(cat_symbols))

        cat_X, cat_y = [], []
        for sym in cat_symbols:
            logger.info("  └─ Coletando %s ...", sym)
            df_cat = collector.fetch_ohlcv(symbol=sym, bars=bars_per_symbol)
            if df_cat.empty:
                logger.warning("    Sem dados para %s — tentando com menos velas...", sym)
                df_cat = collector.fetch_ohlcv(symbol=sym, bars=3000)
            if df_cat.empty:
                continue
            try:
                X_sym, y_sym = pipeline.run(df_cat, transaction_cost_pct=transaction_cost_pct)
                cat_X.append(X_sym)
                cat_y.append(y_sym)
                logger.info("  %s: %d amostras", sym, len(X_sym))
            except Exception as exc:
                logger.error("  Erro em %s: %s", sym, exc)

        if not cat_X:
            logger.warning("Categoria '%s': sem dados suficientes. Copiando modelo global.", category)
            # Fallback: copia o modelo global como base para a categoria
            import shutil
            global_path = settings.ai.lstm.model_path
            cat_path = CATEGORY_MODELS[category]
            if Path(global_path).exists():
                Path(cat_path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(global_path, cat_path)
                logger.info("  Modelo global copiado para %s", cat_path)
            continue

        X_cat = np.concatenate(cat_X, axis=0)
        y_cat = np.concatenate(cat_y, axis=0)

        # ── TRANSFER LEARNING: Fine-tune do modelo global ──────────────────
        # Em vez de treinar do zero (~20min), carrega o modelo global e faz
        # fine-tune apenas das camadas recorrentes/densas (~3-5min por categoria).
        # A CNN já aprendeu padrões fundamentais — só precisamos especializar.
        from modules.ai_brain import LSTMPredictor
        cat_predictor = LSTMPredictor(settings)

        global_model_path = settings.ai.lstm.model_path
        if Path(global_model_path).exists():
            logger.info(
                "  [%s] Carregando modelo global para fine-tune (Transfer Learning)...",
                category
            )
            cat_predictor.load(global_model_path)
            cat_history = cat_predictor.fine_tune(
                X_cat, y_cat,
                freeze_cnn=True,    # Congela CNN, treina só recorrente+dense
                epochs_ft=20,       # Máximo 20 épocas (EarlyStopping interrompe antes)
                lr_ft=0.0002,       # LR menor para fine-tune
            )
        else:
            # Se não há modelo global, treina do zero
            logger.info("  [%s] Modelo global não encontrado — treinando do zero.", category)
            cat_predictor.build(input_shape=(X_cat.shape[1], X_cat.shape[2]))
            cat_history = cat_predictor.train(X_cat, y_cat)

        cat_predictor.save_as(CATEGORY_MODELS[category])

        best_acc = max(cat_history.get("val_accuracy", [0]))
        logger.info(
            "  [%s] Concluído — val_accuracy: %.4f | amostras: %d",
            category, best_acc, len(X_cat),
        )

    logger.info(
        "\n" + "=" * 60 + "\n"
        "  TREINAMENTO MULTI-ESTRATÉGIA CONCLUÍDO\n"
        "  Modelos salvos:\n"
        "    - models/lstm_model.keras  (global)\n"
        "    - models/lstm_metals.keras (ouro/prata)\n"
        "    - models/lstm_forex.keras  (forex)\n"
        "    - models/lstm_crypto.keras (cripto)\n" +
        "=" * 60,
    )

    collector.disconnect()


# ── Treinamento especializado para Sintéticos ────────────────────────────────

def train_synthetics_model(settings: Settings) -> None:
    """
    Treina modelo LSTM especializado para índices sintéticos (Deriv).
    Usa as credenciais MT5 configuradas em Configurações.
    Salva em models/lstm_synthetics.keras.
    """
    logger.info("=" * 60)
    logger.info("  TREINAMENTO LSTM PARA SINTÉTICOS")
    logger.info("=" * 60)
    logger.info("  Usando credenciais MT5 de Configurações (conta: %s, servidor: %s)",
                settings.mt5.account, settings.mt5.server)

    collector = DataCollector(settings)
    if not collector.connect():
        logger.critical("Falha na conexão MT5. Configure as credenciais da Deriv em Configurações → MetaTrader 5.")
        return
        return

    pipeline = DataPipeline(settings)
    brain = AIBrain(settings)

    synth_cfg = settings.automatic_synthetics
    train_symbols = list(synth_cfg.active_symbols)

    if not train_symbols:
        # Fallback: treinar com todos os disponíveis
        train_symbols = list(synth_cfg.symbols_boom_crash) + list(synth_cfg.symbols_volatility)

    logger.info("Símbolos sintéticos para treino: %s", ", ".join(train_symbols))

    sim = settings.simulation
    transaction_cost_pct = 0.0
    if sim.training.spread_cost_in_training:
        transaction_cost_pct = max(0.0001, (sim.slippage_points * 0.00001) + (sim.commission_per_lot / 10000))

    bars_per_symbol = sim.training.bars_per_symbol
    all_X, all_y = [], []

    for sym in train_symbols:
        logger.info("  └─ Processando %s ...", sym)
        df = collector.fetch_ohlcv(symbol=sym, bars=bars_per_symbol)
        if df.empty or len(df) < 100:
            logger.warning("  %s: dados insuficientes (%d barras). Pulando.", sym, len(df) if not df.empty else 0)
            continue
        try:
            X_sym, y_sym = pipeline.run(df, transaction_cost_pct=transaction_cost_pct)
            all_X.append(X_sym)
            all_y.append(y_sym)
            logger.info("  %s: %d amostras | UP=%.1f%% DOWN=%.1f%%",
                        sym, len(X_sym), float(y_sym.mean()) * 100, (1 - float(y_sym.mean())) * 100)
        except Exception as exc:
            logger.error("  Erro ao processar %s: %s", sym, exc)

    if not all_X:
        logger.error("Nenhum dado coletado para sintéticos. Abortando.")
        collector.disconnect()
        return

    import numpy as np
    X = np.concatenate(all_X, axis=0)
    y = np.concatenate(all_y, axis=0)

    idx = np.random.permutation(len(X))
    X, y = X[idx], y[idx]

    logger.info("Dataset sintéticos: X=%s | y=%s", X.shape, y.shape)

    # Tenta transfer learning do modelo global
    from modules.ai_brain import LSTMPredictor
    synth_predictor = LSTMPredictor(settings)

    global_model_path = settings.ai.lstm.model_path
    synth_model_path = "models/lstm_synthetics.keras"

    if Path(global_model_path).exists():
        logger.info("Carregando modelo global para Transfer Learning em sintéticos...")
        synth_predictor.load(global_model_path)
        history = synth_predictor.fine_tune(
            X, y,
            freeze_cnn=True,
            epochs_ft=25,
            lr_ft=0.0003,
        )
    else:
        logger.info("Modelo global não encontrado — treinando sintéticos do zero.")
        synth_predictor.build(input_shape=(X.shape[1], X.shape[2]))
        history = synth_predictor.train(X, y)

    Path(synth_model_path).parent.mkdir(parents=True, exist_ok=True)
    synth_predictor.save_as(synth_model_path)

    best_acc = max(history.get("val_accuracy", [0]))
    logger.info(
        "\n" + "=" * 60 + "\n"
        "  TREINAMENTO SINTÉTICOS CONCLUÍDO\n"
        "  Modelo: %s\n"
        "  Acurácia (val): %.4f\n"
        "  Símbolos: %s\n"
        "  Amostras: %d\n" +
        "=" * 60,
        synth_model_path, best_acc, ", ".join(train_symbols), len(X),
    )

    collector.disconnect()


# ═══════════════════════════ Entry Point ═════════════════════════════════════

def main() -> None:
    settings = load_settings()
    setup_logging(settings)

    # Flag: --train para modo de treino
    if "--train" in sys.argv:
        train_model(settings)
        return

    # Flag: --train-synthetics para treino de sintéticos
    if "--train-synthetics" in sys.argv:
        train_synthetics_model(settings)
        return

    engine = TradingEngine(settings)

    # Graceful shutdown
    def _signal_handler(sig, frame):
        engine.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    engine.start()


if __name__ == "__main__":
    main()
