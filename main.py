"""
Oracle Pro — Main Entry Point
Loop principal de trading automatizado.
"""

from __future__ import annotations

import argparse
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
        self._cooldown_seconds = 900  # base cooldown (auto-ajustado por timeframe)
        self._last_trade_result: dict[str, str] = {}    # symbol → "win"/"loss"
        self._consecutive_losses: dict[str, int] = {}   # symbol → count

    @property
    def _effective_cooldown(self) -> int:
        """Cooldown adaptativo: base do timeframe + penalidade por losses."""
        tf_intervals = {"M1": 120, "M5": 900, "M15": 2700, "M30": 3600, "H1": 7200, "H4": 28800}
        return tf_intervals.get(self._settings.trading.timeframe, 900)

    # ── UTC fix: offset por broker/símbolo ────────────────────────
    _SYNTH_NAMES = ("Boom", "Crash", "Volatility")

    @staticmethod
    def _get_position_age_sec(pos) -> float:
        """Calcula idade real da posição corrigindo UTC do broker."""
        if any(sn in pos.symbol for sn in TradingEngine._SYNTH_NAMES):
            server_offset = 0          # Deriv = UTC+0
        else:
            server_offset = 3 * 3600   # Tickmill = UTC+3
        open_utc = pos.time - server_offset
        return time.time() - open_utc

    def _get_adaptive_cooldown(self, symbol: str) -> int:
        """Cooldown adaptativo por símbolo: win→base, loss→2×base, 3+losses→4×base."""
        base = self._effective_cooldown
        last_result = self._last_trade_result.get(symbol, "none")
        consec = self._consecutive_losses.get(symbol, 0)
        if consec >= 3:
            return base * 4   # 3+ losses: 60 min em M5
        if last_result == "loss":
            return base * 2   # 1-2 losses: 30 min em M5
        if last_result == "win":
            return base        # win: cooldown normal (15 min)
        return base

    # ── Inicialização ────────────────────────────────────────────────────────

    def start(self) -> None:
        """Conecta ao MT5 e inicia o loop de trading."""
        logger.info("=" * 60)
        logger.info("  ORACLE PRO — Sistema de Trading Automatizado")
        logger.info("  Símbolos: %s | Timeframe: %s",
                     ", ".join(self._settings.get_active_symbols()),
                     self._settings.trading.timeframe)
        active_profile = self._settings.get_active_profile()
        if active_profile:
            logger.info("  Perfil: %s", active_profile.name)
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
                for symbol in self._settings.get_active_symbols():
                    self._process_symbol(symbol, cycle)

                # ── 3b. Processar sintéticos (se ativado) ────────────────────
                if self._settings.automatic_synthetics.enabled:
                    for synth_sym in self.auto_synth_engine.get_active_symbols():
                        self._process_synthetic_symbol(synth_sym, cycle)

                # ── 4. Breakeven nas posições abertas ──────────────────────
                self.risk.apply_breakeven()

                # ── 5. Trailing Stop em TODAS as posições abertas ────────────
                self.risk.apply_trailing_stop()

                # ── 5b. Smart Position Monitor (gestão ativa com IA) ─────────
                self.risk.smart_position_monitor()

                # ── 5c. AI Position Re-Analyzer (AIRA) ──────────────────────
                self._ai_position_reanalyze()

                # ── 5d. Rastrear resultados para cooldown adaptativo ─────────
                self._track_closed_trades()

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

    # ── Rastrear fechamentos para cooldown adaptativo ────────────────────────

    def _track_closed_trades(self) -> None:
        """Verifica histórico recente e atualiza _last_trade_result / _consecutive_losses."""
        import MetaTrader5 as mt5
        from datetime import datetime, timedelta

        try:
            # Consultar deals fechados nos últimos 30 min
            now = datetime.utcnow()
            since = now - timedelta(minutes=30)
            deals = mt5.history_deals_get(since, now)
            if not deals:
                return

            # Filtrar apenas fechamentos (entry == 1 = saída)
            if not hasattr(self, "_tracked_deals"):
                self._tracked_deals: set = set()

            for deal in deals:
                if deal.entry != 1:  # 1 = deal de saída (close)
                    continue
                if deal.deal in self._tracked_deals:
                    continue
                self._tracked_deals.add(deal.deal)

                sym = deal.symbol
                if deal.profit >= 0:
                    self._last_trade_result[sym] = "win"
                    self._consecutive_losses[sym] = 0
                else:
                    self._last_trade_result[sym] = "loss"
                    self._consecutive_losses[sym] = self._consecutive_losses.get(sym, 0) + 1
                    logger.info(
                        "[%s] Loss registrado (%.2f). Losses consecutivos: %d → cooldown aumentado.",
                        sym, deal.profit, self._consecutive_losses[sym],
                    )

            # Limpar deals antigos para não acumular memória
            if len(self._tracked_deals) > 500:
                self._tracked_deals = set(list(self._tracked_deals)[-200:])

        except Exception:
            pass  # Não interromper loop por falha no tracking

    # ── Processar um símbolo ─────────────────────────────────────────────────

    def _process_symbol(self, symbol: str, cycle: int) -> None:
        """Executa o ciclo completo de análise e decisão para um símbolo."""
        try:
            # ── Cooldown adaptativo: mais tempo após losses ─────────────
            last_time = self._last_trade_time.get(symbol, 0)
            adaptive_cd = self._get_adaptive_cooldown(symbol)
            if time.time() - last_time < adaptive_cd:
                return  # silencioso — aguardar cooldown

            # Coletar dados
            df = self.collector.fetch_ohlcv(symbol=symbol, bars=500)
            if df.empty:
                logger.warning("[%s] Sem dados. Pulando.", symbol)
                return

            # ── Proteção contra dados stale ──────────────────────────────
            last_bar = df.index[-1]
            from datetime import datetime as _dt, timedelta as _td
            _SYNTH = ("Boom", "Crash", "Volatility")
            _off_h = 0 if any(s in symbol for s in _SYNTH) else 3
            _now_server = _dt.utcnow() + _td(hours=_off_h)
            data_age_min = (_now_server - last_bar.to_pydatetime()).total_seconds() / 60
            _stale_limits = {"M1": 5, "M5": 15, "M15": 45, "M30": 90, "H1": 180, "H4": 480}
            max_age = _stale_limits.get(self._settings.trading.timeframe, 15)
            if data_age_min > max_age:
                logger.warning(
                    "[%s] ⚠️ DADOS STALE (%.0f min). Pulando para evitar decisões com dados velhos.",
                    symbol, data_age_min,
                )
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
                # ── Smart Position Scaling: 2ª posição só se 1ª em lucro ──
                import MetaTrader5 as _mt5_check
                _broker_sym = self._settings.resolve_broker_symbol(symbol)
                _existing = _mt5_check.positions_get(symbol=_broker_sym)
                if _existing and len(_existing) > 0:
                    # Já tem posição aberta — verificar condições para add
                    _same_dir = [p for p in _existing if
                                 (p.type == 0 and signal.direction == "BUY") or
                                 (p.type == 1 and signal.direction == "SELL")]
                    _contra = [p for p in _existing if
                               (p.type == 0 and signal.direction == "SELL") or
                               (p.type == 1 and signal.direction == "BUY")]

                    if _contra:
                        logger.info(
                            "[%s] %s BLOQUEADO — posição %s aberta em direção oposta.",
                            symbol, signal.direction,
                            "BUY" if _contra[0].type == 0 else "SELL",
                        )
                        return

                    if _same_dir:
                        # Só permite add se TODAS as posições existentes estão em lucro
                        _all_profit = all(p.profit >= 0 for p in _same_dir)
                        if not _all_profit:
                            logger.info(
                                "[%s] %s ADD BLOQUEADO — posição existente em prejuízo (aguardando confirmação).",
                                symbol, signal.direction,
                            )
                            return
                        logger.info(
                            "[%s] %s ADD permitido — %d posição(ões) em lucro confirmam tendência.",
                            symbol, signal.direction, len(_same_dir),
                        )

                # ── Filtro MACD: confirmar momentum no timeframe operacional ──
                if "macd_hist" in df_enriched.columns and len(df_enriched) >= 2:
                    symbol_cfg = self._settings.get_symbol_strategy(symbol)
                    category_name = getattr(symbol_cfg, "category", "forex") if symbol_cfg else "forex"
                    _macd_h = df_enriched["macd_hist"].iloc[-1]
                    _macd_deadzone = 0.00005 if category_name in {"forex", "forex_volatile"} else 0.0
                    if (signal.direction == "BUY" and _macd_h < -_macd_deadzone) or \
                       (signal.direction == "SELL" and _macd_h > _macd_deadzone):
                        logger.info(
                            "[%s] %s REJEITADO — MACD histogram (%.5f) contrário à direção.",
                            symbol, signal.direction, _macd_h,
                        )
                        return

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
            # V7.6: Bloquear se já existe posição aberta no mesmo símbolo
            # Evita cluster de posições (ex: 7 Crash 300 simultâneos, todos SL pelo spike)
            import MetaTrader5 as mt5
            broker_sym = self._settings.resolve_broker_symbol(symbol)
            existing = mt5.positions_get(symbol=broker_sym)
            if existing and len(existing) > 0:
                return  # Já tem posição aberta, pula silenciosamente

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

            # V7.15: Armazenar ATR de entrada para trailing baseado em ATR
            if not hasattr(self, '_entry_atr'):
                self._entry_atr = {}
            if decision.entryATR > 0:
                self._entry_atr[symbol] = decision.entryATR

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

    def _btc_multi_tf_extreme_context(self, symbol: str, df_current: pd.DataFrame) -> dict:
        """
        BTC-only guard for exhausted moves near Bollinger extremes.

        Isolated from forex/metals. A SELL after BTC has already stretched into
        the lower band on several timeframes is usually a late continuation
        entry, not a high-quality short.
        """
        if symbol.upper() != "BTCUSD":
            return {"oversold_count": 0, "overbought_count": 0, "details": []}

        import MetaTrader5 as mt5_mod

        def _frame_state(label: str, frame: pd.DataFrame) -> dict | None:
            if frame is None or len(frame) < 30:
                return None

            close = frame["close"]
            high = frame["high"]
            low = frame["low"]

            if "rsi" in frame.columns:
                rsi = float(frame["rsi"].iloc[-1])
            else:
                delta = close.diff()
                gain = delta.where(delta > 0, 0.0).rolling(14).mean()
                loss = (-delta.where(delta < 0, 0.0)).rolling(14).mean()
                rs = gain / loss.replace(0, float("nan"))
                rsi_s = 100 - (100 / (1 + rs))
                rsi = float(rsi_s.iloc[-1]) if not pd.isna(rsi_s.iloc[-1]) else 50.0

            if "bb_upper" in frame.columns and "bb_lower" in frame.columns:
                bb_upper = float(frame["bb_upper"].iloc[-1])
                bb_lower = float(frame["bb_lower"].iloc[-1])
            else:
                mid = close.rolling(20).mean()
                std = close.rolling(20).std()
                bb_upper = float((mid + 2 * std).iloc[-1])
                bb_lower = float((mid - 2 * std).iloc[-1])

            bb_width = bb_upper - bb_lower
            if bb_width <= 0 or pd.isna(bb_width):
                return None

            last_close = float(close.iloc[-1])
            last_low = float(low.iloc[-1])
            last_high = float(high.iloc[-1])
            bb_pos = (last_close - bb_lower) / bb_width

            near_lower = bb_pos <= 0.22 or last_low <= bb_lower + bb_width * 0.08
            near_upper = bb_pos >= 0.78 or last_high >= bb_upper - bb_width * 0.08
            return {
                "label": label,
                "rsi": rsi,
                "bb_pos": bb_pos,
                "oversold": rsi <= 40 and near_lower,
                "overbought": rsi >= 60 and near_upper,
            }

        states = []
        current = _frame_state(self._settings.trading.timeframe, df_current)
        if current:
            states.append(current)

        for label, tf in (
            ("M15", mt5_mod.TIMEFRAME_M15),
            ("M30", mt5_mod.TIMEFRAME_M30),
            ("H1", mt5_mod.TIMEFRAME_H1),
        ):
            try:
                rates = mt5_mod.copy_rates_from_pos(symbol, tf, 0, 80)
                if rates is None or len(rates) < 30:
                    continue
                state = _frame_state(label, pd.DataFrame(rates))
                if state:
                    states.append(state)
            except Exception:
                continue

        details = [
            f"{s['label']}:RSI={s['rsi']:.0f},BB={s['bb_pos']:.2f}"
            for s in states
            if s["oversold"] or s["overbought"]
        ]
        return {
            "oversold_count": sum(1 for s in states if s["oversold"]),
            "overbought_count": sum(1 for s in states if s["overbought"]),
            "details": details,
        }

    def _signal_quality_filter(
        self, direction: str, df_m1: pd.DataFrame, symbol: str
    ) -> str:
        """
        Filtro de confirmação dual-timeframe: H1 (macro) + M15 (intermediário).

        Lógica de decisão:
          - H1 + M15 alinhados → ALLOW
          - H1 NEUTRAL + M15 alinhado → ALLOW
          - H1 alinhado + M15 NEUTRAL → ALLOW
          - H1 NEUTRAL + M15 contra → BLOCK (caso GBPUSD)
          - H1 contra + M15 alinhado → RSI reversal check
          - H1 contra + M15 contra → BLOCK definitivo
          - RSI em zona extrema (35/65) permite scalps contra-tendência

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

            # ── 1. Tendência no HTF de confirmação (H1) ─────────────────
            htf_trend = "NEUTRAL"
            try:
                rates_htf = mt5_mod.copy_rates_from_pos(symbol, htf, 0, 100)
                if rates_htf is not None and len(rates_htf) >= 60:
                    df_htf = pd.DataFrame(rates_htf)
                    close_htf = df_htf["close"]
                    high_htf = df_htf["high"]
                    low_htf = df_htf["low"]
                    ema20 = close_htf.ewm(span=20, adjust=False).mean()
                    ema50 = close_htf.ewm(span=50, adjust=False).mean()

                    slope = ema20.iloc[-1] - ema20.iloc[-3]
                    ema_gap_pct = abs(ema20.iloc[-1] - ema50.iloc[-1]) / close_htf.iloc[-1]

                    # Gap reduzido para detectar tendências H1 mais cedo
                    min_gap = 0.00015
                    if ema_gap_pct > min_gap and ema20.iloc[-1] > ema50.iloc[-1] and slope > 0:
                        htf_trend = "UP"
                    elif ema_gap_pct > min_gap and ema20.iloc[-1] < ema50.iloc[-1] and slope < 0:
                        htf_trend = "DOWN"

            except Exception:
                pass

            # ── 1.5 Tendência no M15 (confirmação intermediária) ─────────
            m15_trend = "NEUTRAL"
            try:
                rates_m15 = mt5_mod.copy_rates_from_pos(symbol, mt5_mod.TIMEFRAME_M15, 0, 60)
                if rates_m15 is not None and len(rates_m15) >= 30:
                    df_m15 = pd.DataFrame(rates_m15)
                    close_m15 = df_m15["close"]

                    ema8_m15 = close_m15.ewm(span=8, adjust=False).mean()
                    ema21_m15 = close_m15.ewm(span=21, adjust=False).mean()

                    slope_m15 = ema8_m15.iloc[-1] - ema8_m15.iloc[-3]
                    gap_m15_pct = abs(ema8_m15.iloc[-1] - ema21_m15.iloc[-1]) / close_m15.iloc[-1]

                    min_gap_m15 = 0.00015
                    if gap_m15_pct > min_gap_m15 and ema8_m15.iloc[-1] > ema21_m15.iloc[-1] and slope_m15 > 0:
                        m15_trend = "UP"
                    elif gap_m15_pct > min_gap_m15 and ema8_m15.iloc[-1] < ema21_m15.iloc[-1] and slope_m15 < 0:
                        m15_trend = "DOWN"

                    logger.debug(
                        "[%s] M15 trend: %s (EMA8/21 gap=%.5f%%, slope=%.6f)",
                        symbol, m15_trend, gap_m15_pct * 100, slope_m15,
                    )
            except Exception:
                pass

            # ── 2. RSI do timeframe operacional ──────────────────────────
            rsi_val = None
            if "rsi" in df_m1.columns:
                rsi_val = df_m1["rsi"].iloc[-1]

            current_tf_trend = "NEUTRAL"
            try:
                close_cur = df_m1["close"]
                ema8_cur = close_cur.ewm(span=8, adjust=False).mean()
                ema21_cur = close_cur.ewm(span=21, adjust=False).mean()
                slope_cur = ema8_cur.iloc[-1] - ema8_cur.iloc[-3]
                gap_cur_pct = abs(ema8_cur.iloc[-1] - ema21_cur.iloc[-1]) / close_cur.iloc[-1]
                if gap_cur_pct > 0.00015 and ema8_cur.iloc[-1] > ema21_cur.iloc[-1] and slope_cur > 0:
                    current_tf_trend = "UP"
                elif gap_cur_pct > 0.00015 and ema8_cur.iloc[-1] < ema21_cur.iloc[-1] and slope_cur < 0:
                    current_tf_trend = "DOWN"
            except Exception:
                pass

            btc_extreme = self._btc_multi_tf_extreme_context(symbol, df_m1)
            btc_oversold_stack = btc_extreme.get("oversold_count", 0) >= 2
            btc_overbought_stack = btc_extreme.get("overbought_count", 0) >= 2
            if direction == "SELL" and btc_oversold_stack:
                logger.info(
                    "[%s] SELL BLOQUEADO - BTC exausto na BB inferior em multi-TF (%s)",
                    symbol, ", ".join(btc_extreme.get("details", [])),
                )
                return "BLOCK"
            if direction == "BUY" and btc_overbought_stack:
                logger.info(
                    "[%s] BUY BLOQUEADO - BTC exausto na BB superior em multi-TF (%s)",
                    symbol, ", ".join(btc_extreme.get("details", [])),
                )
                return "BLOCK"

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

                if symbol.upper() == "BTCUSD" and rsi_val is not None:
                    bb_pos = (close_price - bb_lower) / bb_width if bb_width > 0 else 0.5
                    if direction == "BUY" and rsi_val >= 62 and bb_pos >= 0.65:
                        logger.info(
                            "[%s] BUY BLOQUEADO - BTC esticado no operacional (RSI=%.1f, BB=%.2f)",
                            symbol, rsi_val, bb_pos,
                        )
                        return "BLOCK"
                    if direction == "SELL" and rsi_val <= 38 and bb_pos <= 0.35:
                        logger.info(
                            "[%s] SELL BLOQUEADO - BTC esticado no operacional (RSI=%.1f, BB=%.2f)",
                            symbol, rsi_val, bb_pos,
                        )
                        return "BLOCK"

            # ── 3. Decisão dual-timeframe (H1 + M15) ────────────────────
            h1_aligned = (
                (direction == "BUY" and htf_trend in ("UP", "NEUTRAL"))
                or (direction == "SELL" and htf_trend in ("DOWN", "NEUTRAL"))
            )
            m15_aligned = (
                (direction == "BUY" and m15_trend in ("UP", "NEUTRAL"))
                or (direction == "SELL" and m15_trend in ("DOWN", "NEUTRAL"))
            )
            h1_contra = (
                (direction == "BUY" and htf_trend == "DOWN")
                or (direction == "SELL" and htf_trend == "UP")
            )
            m15_contra = (
                (direction == "BUY" and m15_trend == "DOWN")
                or (direction == "SELL" and m15_trend == "UP")
            )

            if symbol.upper() == "BTCUSD":
                trend_votes = 0
                trend_labels = []
                for label, trend in (
                    ("M5", current_tf_trend),
                    ("M15", m15_trend),
                    (htf_label, htf_trend),
                ):
                    if direction == "BUY" and trend == "UP":
                        trend_votes += 1
                        trend_labels.append(f"{label}=UP")
                    elif direction == "SELL" and trend == "DOWN":
                        trend_votes += 1
                        trend_labels.append(f"{label}=DOWN")
                    elif trend != "NEUTRAL":
                        trend_labels.append(f"{label}={trend}(contra)")
                    else:
                        trend_labels.append(f"{label}=NEUTRAL")

                if trend_votes < 2:
                    logger.info(
                        "[%s] %s BLOQUEADO - BTC exige 2/3 TFs alinhados (%s)",
                        symbol, direction, ", ".join(trend_labels),
                    )
                    return "BLOCK"

            # Ambos alinhados ou neutros → ALLOW
            if h1_aligned and m15_aligned:
                logger.debug(
                    "[%s] %s alinhado com %s (%s) + M15 (%s) → ALLOW",
                    symbol, direction, htf_label, htf_trend, m15_trend,
                )
                return "ALLOW"

            # H1 neutro mas M15 contra → BLOCK (caso GBPUSD: H1 não detectou, M15 mostra)
            if htf_trend == "NEUTRAL" and m15_contra:
                if rsi_val is not None:
                    if direction == "BUY" and (rsi_val <= 35 or btc_oversold_stack):
                        logger.debug(
                            "[%s] BUY contra M15 (%s) mas RSI=%.1f (oversold) → REVERSAL",
                            symbol, m15_trend, rsi_val,
                        )
                        return "REVERSAL"
                    if direction == "SELL" and (rsi_val >= 65 or btc_overbought_stack):
                        logger.debug(
                            "[%s] SELL contra M15 (%s) mas RSI=%.1f (overbought) → REVERSAL",
                            symbol, m15_trend, rsi_val,
                        )
                        return "REVERSAL"
                logger.info(
                    "[%s] %s REJEITADO — M15 contra (%s), H1 neutro, RSI=%.1f",
                    symbol, direction, m15_trend, rsi_val or 50,
                )
                return "BLOCK"

            # H1 contra + M15 contra → BLOCK definitivo (sem RSI override)
            if h1_contra and m15_contra:
                if (direction == "BUY" and btc_oversold_stack) or (direction == "SELL" and btc_overbought_stack):
                    logger.info(
                        "[%s] %s contra H1/M15, mas BTC em reversao multi-TF (%s) - REVERSAL",
                        symbol, direction, ", ".join(btc_extreme.get("details", [])),
                    )
                    return "REVERSAL"
                logger.info(
                    "[%s] %s REJEITADO — H1 (%s) E M15 (%s) ambos contra. BLOCK definitivo.",
                    symbol, direction, htf_trend, m15_trend,
                )
                return "BLOCK"

            # H1 contra mas M15 alinhado → RSI reversal check (M15 dá suporte)
            if h1_contra and m15_aligned:
                if rsi_val is not None:
                    if direction == "BUY" and (rsi_val <= 35 or btc_oversold_stack):
                        logger.debug(
                            "[%s] BUY contra %s (%s) mas M15 (%s) + RSI=%.1f → REVERSAL",
                            symbol, htf_label, htf_trend, m15_trend, rsi_val,
                        )
                        return "REVERSAL"
                    if direction == "SELL" and (rsi_val >= 65 or btc_overbought_stack):
                        logger.debug(
                            "[%s] SELL contra %s (%s) mas M15 (%s) + RSI=%.1f → REVERSAL",
                            symbol, htf_label, htf_trend, m15_trend, rsi_val,
                        )
                        return "REVERSAL"
                logger.info(
                    "[%s] %s contra %s (%s), M15 (%s) suporta mas RSI=%.1f insuficiente → BLOCK",
                    symbol, direction, htf_label, htf_trend, m15_trend, rsi_val or 50,
                )
                return "BLOCK"

            # Fallback: H1 alinhado mas M15 contra → permite (H1 tem prioridade)
            if h1_aligned and m15_contra:
                logger.debug(
                    "[%s] %s alinhado com %s (%s) mas M15 contra (%s) → ALLOW (H1 prioridade)",
                    symbol, direction, htf_label, htf_trend, m15_trend,
                )
                return "ALLOW"

            # Caso residual
            logger.debug(
                "[%s] %s — H1=%s M15=%s RSI=%.1f → BLOCK (residual)",
                symbol, direction, htf_trend, m15_trend, rsi_val or 50,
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
                # V8.2b: Pular sintéticos — têm monitor dedicado
                if any(sn in pos.symbol for sn in ("Boom", "Crash", "Volatility")):
                    continue
                synth_cfg = self._settings.automatic_synthetics
                if synth_cfg.enabled and pos.symbol == "BTCUSD" and "BTCUSD" in synth_cfg.active_symbols:
                    continue

                # ── Cooldown: ignorar posições abertas há menos de 10 min ────
                pos_age = self._get_position_age_sec(pos)
                if pos_age < 600:  # 2 candles M5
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
                    elif current_high >= bb_upper and pos.profit > 1.00:
                        # BB + RSI overbought = reversão provável
                        rsi_ee = df_enriched["rsi"].iloc[-1] if "rsi" in df_enriched.columns else 50
                        if rsi_ee >= 70:
                            reversal = True
                            reason = f"BB Superior + RSI overbought (RSI={rsi_ee:.0f}, High={current_high:.5f})"
                elif pos.type == mt5.ORDER_TYPE_SELL:
                    if tech_direction == "BUY" and tech_strength >= 0.45:
                        if pos.profit > 0:
                            reversal = True
                            reason = f"Tendência rev (Força: {tech_strength:.2f})"
                        elif pos.profit < -3.0 and tech_strength >= 0.60:
                            reversal = True
                            reason = f"Corte de perda — reversão forte (Força: {tech_strength:.2f}, Lucro: ${pos.profit:.2f})"
                    elif current_low <= bb_lower and pos.profit > 1.00:
                        # BB + RSI oversold = reversão provável
                        rsi_ee = df_enriched["rsi"].iloc[-1] if "rsi" in df_enriched.columns else 50
                        if rsi_ee <= 30:
                            reversal = True
                            reason = f"BB Inferior + RSI oversold (RSI={rsi_ee:.0f}, Low={current_low:.5f})"

                # ── Camada 2: Smart Profit Guard (perda de momentum) ─────
                if not reversal and pos.profit >= 3.00:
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

    # ── AI Position Re-Analyzer (AIRA) — Helper: Tri-Timeframe Loss Verdict ──

    def _aira_loss_tri_tf_check(self, pos, sym: str) -> tuple[bool, str]:
        """
        Verifica M5 + M15 + H1 para uma posição EM LOSS.
        Vota quantos timeframes estão contra a posição.

        Retorna (should_close, reason)
        - Metals/Crypto: fecha se 2/3 ou mais contra (mais agressivo)
        - Forex:         fecha se 3/3 contra (mais conservador)
        """
        import MetaTrader5 as mt5_mod
        import pandas as pd

        is_buy = pos.type == mt5_mod.ORDER_TYPE_BUY
        pos_dir = "BUY" if is_buy else "SELL"
        votes_against = 0
        details = []

        # ── M5: sinal completo do brain (LSTM + Técnica) ─────────────────────
        try:
            df = self.collector.fetch_ohlcv(symbol=sym, bars=120)
            if not df.empty and len(df) >= 60:
                df_clean    = self.pipeline.clean(df)
                df_enriched = self.pipeline.add_indicators(df_clean)
                df_norm     = self.pipeline.normalize(df_enriched, fit=True)
                features    = [f for f in self._settings.ai.lstm.features
                               if f in df_norm.columns]
                X, _ = self.pipeline.create_sequences(
                    df_norm, features,
                    seq_length=self._settings.ai.lstm.sequence_length,
                )
                if len(X) > 0:
                    sig = self.brain.generate_signal(
                        df=df_enriched, X_latest=X[-1:],
                        headlines=None, symbol=sym,
                    )
                    m5_against = (
                        (is_buy and sig.direction == "SELL")
                        or (not is_buy and sig.direction == "BUY")
                    )
                    if m5_against and sig.confidence >= 0.20:
                        votes_against += 1
                        details.append(f"M5={sig.direction}({sig.confidence:.2f})")
                    else:
                        details.append(f"M5={sig.direction}(ok)")
        except Exception:
            details.append("M5=err")

        # ── M15: tendência EMA8/21 ────────────────────────────────────────────
        try:
            rates_m15 = mt5_mod.copy_rates_from_pos(sym, mt5_mod.TIMEFRAME_M15, 0, 60)
            if rates_m15 is not None and len(rates_m15) >= 30:
                df_m15    = pd.DataFrame(rates_m15)
                close_m15 = df_m15["close"]
                ema8  = close_m15.ewm(span=8,  adjust=False).mean()
                ema21 = close_m15.ewm(span=21, adjust=False).mean()
                slope_m15 = ema8.iloc[-1] - ema8.iloc[-3]
                gap_m15   = abs(ema8.iloc[-1] - ema21.iloc[-1]) / close_m15.iloc[-1]
                if gap_m15 > 0.00008:  # tendência detectável
                    m15_down = ema8.iloc[-1] < ema21.iloc[-1] and slope_m15 < 0
                    m15_up   = ema8.iloc[-1] > ema21.iloc[-1] and slope_m15 > 0
                    m15_against = (is_buy and m15_down) or (not is_buy and m15_up)
                    if m15_against:
                        votes_against += 1
                        details.append(f"M15={'DOWN' if m15_down else 'UP'}(contra)")
                    else:
                        details.append("M15=ok")
                else:
                    details.append("M15=neutro")
        except Exception:
            details.append("M15=err")

        # ── H1: tendência EMA20/50 ────────────────────────────────────────────
        try:
            rates_h1 = mt5_mod.copy_rates_from_pos(sym, mt5_mod.TIMEFRAME_H1, 0, 100)
            if rates_h1 is not None and len(rates_h1) >= 60:
                df_h1    = pd.DataFrame(rates_h1)
                close_h1 = df_h1["close"]
                ema20 = close_h1.ewm(span=20, adjust=False).mean()
                ema50 = close_h1.ewm(span=50, adjust=False).mean()
                slope_h1 = ema20.iloc[-1] - ema20.iloc[-3]
                gap_h1   = abs(ema20.iloc[-1] - ema50.iloc[-1]) / close_h1.iloc[-1]
                if gap_h1 > 0.00015:  # tendência detectável
                    h1_down = ema20.iloc[-1] < ema50.iloc[-1] and slope_h1 < 0
                    h1_up   = ema20.iloc[-1] > ema50.iloc[-1] and slope_h1 > 0
                    h1_against = (is_buy and h1_down) or (not is_buy and h1_up)
                    if h1_against:
                        votes_against += 1
                        details.append(f"H1={'DOWN' if h1_down else 'UP'}(contra)")
                    else:
                        details.append("H1=ok")
                else:
                    details.append("H1=neutro")
        except Exception:
            details.append("H1=err")

        # ── Votação: threshold por categoria ─────────────────────────────────
        # Metals/Crypto: 2/3 basta (movimentos rápidos, losses grandes)
        # Forex:         3/3 necessários (mais conservador)
        _volatile_kw = ("XAU", "GOLD", "BTC", "ETH", "LTC", "XRP")
        is_volatile = any(kw in sym.upper() for kw in _volatile_kw)
        threshold = 2 if is_volatile else 3

        logger.info(
            "[AIRA TRI-TF] [%s] %s #%d | LOSS $%.2f | Votos contra: %d/%d "
            "(threshold=%d) | %s",
            sym, pos_dir, pos.ticket, pos.profit,
            votes_against, 3, threshold, ", ".join(details),
        )

        if votes_against >= threshold:
            reason = (
                f"AIRA Tri-TF: {votes_against}/3 TFs contra {pos_dir} "
                f"[{', '.join(details)}] P&L=${pos.profit:.2f}"
            )
            return True, reason

        return False, ""

    # ── AI Position Re-Analyzer (AIRA) ──────────────────────────────────────

    def _ai_position_reanalyze(self) -> None:
        """
        AI Position Re-Analyzer (AIRA) — Reavalia posições abertas com pipeline
        completo (LSTM + Técnica + Regime).

        Decisões:
        - WIN  + IA contrária (conf >= 0.20) → Fecha para proteger lucro
        - LOSS + IA contrária (conf >= 0.30) → Corte inteligente antes do SL
        - IA concorda ou NEUTRAL → Mantém posição
        """
        now = time.time()
        if not hasattr(self, "_last_aira_check"):
            self._last_aira_check: dict[str, float] = {}

        recheck_interval = 60

        # WIN: cooldown 2 candles (10 min no M5) — lógica M5 original
        _tf_sec = {"M1": 60, "M5": 300, "M15": 900, "M30": 1800, "H1": 3600}
        min_open_time_win = _tf_sec.get(self._settings.trading.timeframe, 300) * 2

        # LOSS: cooldown curto adaptativo (2 min no M5) — AIRA Tri-TF
        _loss_cd_map = {"M1": 60, "M5": 120, "M15": 300, "M30": 600, "H1": 900}
        min_open_time_loss_default = _loss_cd_map.get(self._settings.trading.timeframe, 120)

        positions = self.executor.get_open_positions()
        if not positions:
            return

        import MetaTrader5 as mt5

        for pos in positions:
            sym = pos.symbol

            if (now - self._last_aira_check.get(sym, 0)) < recheck_interval:
                continue

            if any(s in sym for s in ("Boom", "Crash", "Volatility")):
                continue
            synth_cfg = self._settings.automatic_synthetics
            if synth_cfg.enabled and sym == "BTCUSD" and "BTCUSD" in synth_cfg.active_symbols:
                continue

            self._last_aira_check[sym] = now

            try:
                pos_age = self._get_position_age_sec(pos)
                is_buy  = pos.type == mt5.ORDER_TYPE_BUY
                pos_dir = "BUY" if is_buy else "SELL"
                category = self._settings.get_symbol_strategy(sym)
                category_name = getattr(category, "category", "forex") if category else "forex"
                min_open_time_loss = 300 if category_name in {"forex", "forex_volatile"} else min_open_time_loss_default

                # ════════════════════════════════════════════════════════════
                # ── AIRA LOSS: Tri-Timeframe (M5+M15+H1) — ativa em 2 min ─
                # ════════════════════════════════════════════════════════════
                if pos.profit < -0.50:
                    if pos_age < min_open_time_loss:
                        logger.debug(
                            "[AIRA TRI-TF] [%s] #%d LOSS $%.2f — cooldown (%.0fs/%ds)",
                            sym, pos.ticket, pos.profit, pos_age, min_open_time_loss,
                        )
                        continue

                    should_close, reason = self._aira_loss_tri_tf_check(pos, sym)
                    if should_close:
                        logger.warning(
                            "[%s] AIRA TRI-TF LOSS CUT [%s #%d] — %s",
                            sym, pos_dir, pos.ticket, reason,
                        )
                        close_res = self.executor.close_position(pos.ticket)
                        if close_res:
                            self._last_trade_time[sym] = time.time() + 90
                            self.orchestrator.on_error(
                                f"AIRA Tri-TF cortou loss em {sym}",
                                {"symbol": sym, "ticket": pos.ticket, "reason": reason},
                            )
                    continue  # sempre sai — não cai na lógica WIN abaixo

                # ════════════════════════════════════════════════════════════
                # ── AIRA WIN: Lógica M5 original (inalterada) ────────────
                # ════════════════════════════════════════════════════════════
                if pos_age < min_open_time_win:
                    continue

                df = self.collector.fetch_ohlcv(symbol=sym, bars=500)
                if df.empty or len(df) < 60:
                    continue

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
                    continue

                X_latest = X[-1:].copy()

                signal = self.brain.generate_signal(
                    df=df_enriched,
                    X_latest=X_latest,
                    headlines=None,
                    symbol=sym,
                )

                ai_contradicts = (
                    (is_buy and signal.direction == "SELL")
                    or (not is_buy and signal.direction == "BUY")
                )

                if not ai_contradicts:
                    logger.debug(
                        "[AIRA] [%s] IA=%s (conf=%.2f) concorda com %s #%d (P&L: $%.2f) — mantendo",
                        sym, signal.direction, signal.confidence, pos_dir, pos.ticket, pos.profit,
                    )
                    continue

                should_close = False
                reason = ""

                if pos.profit > 0.50:
                    if signal.confidence >= 0.20:
                        should_close = True
                        reason = (
                            f"AIRA Profit Protect: IA={signal.direction} "
                            f"(conf={signal.confidence:.2f}), P&L=${pos.profit:.2f}"
                        )

                if should_close:
                    logger.warning(
                        "[%s] AIRA WIN PROTECT [%s #%d] — %s",
                        sym, pos_dir, pos.ticket, reason,
                    )
                    close_res = self.executor.close_position(pos.ticket)
                    if close_res:
                        self._last_trade_time[sym] = time.time() + 90
                        self.orchestrator.on_error(
                            f"AIRA fechou posição em {sym}",
                            {"symbol": sym, "ticket": pos.ticket, "reason": reason},
                        )
                else:
                    logger.info(
                        "[AIRA] [%s] IA=%s (conf=%.2f) contradiz %s, mas P&L=$%.2f "
                        "abaixo do threshold — mantendo #%d",
                        sym, signal.direction, signal.confidence, pos_dir,
                        pos.profit, pos.ticket,
                    )

            except Exception as exc:
                logger.error("[AIRA] Erro ao reanalisar %s: %s", sym, exc)

    # ── Monitor Boom/Crash - Smart Exit / Position Monitor

    def _monitor_synthetic_positions(self) -> None:
        """
        Monitora TODAS as posições sintéticas (Boom/Crash + Volatility).

        Boom/Crash:
        - Hybrid Trend Shift + Pullback + Anti-Spike
        - Hard SL/TP no broker, breakeven por ATR e trailing progressivo
        - Thesis invalidation conservadora quando a estrutura M5 quebra

        Volatility:
        - Breakeven agressivo (após 0.1% de lucro em pontos)
        - Trailing progressivo (5 faixas: 25%/40%/55%/70%/80%)
        """
        import MetaTrader5 as mt5

        positions = self.executor.get_open_positions()
        if not positions:
            return

        synth_cfg = self._settings.automatic_synthetics
        synthetic_btc_active = (
            synth_cfg.enabled and "BTCUSD" in getattr(synth_cfg, "active_symbols", [])
        )
        synth_names = ("Boom", "Crash", "Volatility")

        # Boom/Crash strategy config
        boom_crash_cfg = self._settings.automatic_synthetics.boom_crash_strategy

        for pos in positions:
            try:
                is_synthetic_position = (
                    any(sn in pos.symbol for sn in synth_names)
                    or (synthetic_btc_active and pos.symbol == "BTCUSD")
                )
                if not is_synthetic_position:
                    continue

                tick = mt5.symbol_info_tick(pos.symbol)
                if not tick:
                    continue

                info = mt5.symbol_info(pos.symbol)
                if not info:
                    continue

                is_boom_crash = "Boom" in pos.symbol or "Crash" in pos.symbol
                is_synth_btc = pos.symbol == "BTCUSD"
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

                age_seconds = self._get_position_age_sec(pos)

                # ATR proxy (usado para Volatility e drawdown slope)
                atr_proxy = pos.price_open * (0.001 if is_boom_crash else 0.0015)

                # Track peak profit (em $ para Boom/Crash, em pts para Vol)
                peak_key = f"_synth_peak_{pos.ticket}"
                if is_boom_crash:
                    prev_peak = getattr(self, peak_key, 0.0)
                    current_peak = max(prev_peak, pos.profit)  # peak em $
                    setattr(self, peak_key, current_peak)
                else:
                    prev_peak = getattr(self, peak_key, 0.0)
                    current_peak = max(prev_peak, current_pnl_pts)  # peak em pts
                    setattr(self, peak_key, current_peak)

                if is_boom_crash:
                    cfg = boom_crash_cfg
                    profit_usd = pos.profit
                    entry_atr = getattr(self, '_entry_atr', {}).get(pos.symbol, 0.0)

                    rates_m5 = mt5.copy_rates_from_pos(pos.symbol, mt5.TIMEFRAME_M5, 0, 60)
                    if rates_m5 is not None and len(rates_m5) >= 20:
                        tr_src = rates_m5[-20:]
                        tr_vals = [max(tr_src[i]['high'] - tr_src[i]['low'],
                                       abs(tr_src[i]['high'] - tr_src[i - 1]['close']),
                                       abs(tr_src[i]['low'] - tr_src[i - 1]['close']))
                                   for i in range(1, len(tr_src))]
                        live_atr = sum(tr_vals) / len(tr_vals) if tr_vals else 0.0
                        entry_atr = live_atr if entry_atr <= 0 else entry_atr
                    else:
                        live_atr = entry_atr

                    if entry_atr <= 0:
                        entry_atr = max(abs(pos.price_open) * 0.001, info.point * 50)

                    # Broker-side SL is primary. This is a backup only if a loss grows beyond plan.
                    backup_loss_usd = max(5.0, abs(entry_atr * pos.volume * cfg.hard_sl_atr_mult))
                    if profit_usd <= -backup_loss_usd:
                        logger.warning(
                            "[%s] HYBRID BACKUP_SL #%d: $%.2f <= -$%.2f (%ds). Corte de protecao.",
                            pos.symbol, pos.ticket, profit_usd, backup_loss_usd, int(age_seconds)
                        )
                        self.executor.close_position(pos.ticket)
                        self.auto_synth_engine.record_trade_result(pos.symbol, "loss")
                        self._cleanup_peak(peak_key, pos.symbol)
                        continue

                    # Breakeven: after a meaningful ATR move, protect the trade without choking it.
                    if current_pnl_pts > entry_atr * cfg.breakeven_atr_trigger:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.10)

                    # Progressive trailing: lock part of the open move after continuation is confirmed.
                    if current_pnl_pts > entry_atr * cfg.trailing_start_atr:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=cfg.trailing_lock_pct)

                    # Conservative thesis invalidation: only close if loss is meaningful and structure flipped.
                    if age_seconds >= cfg.thesis_min_age_seconds and current_pnl_pts < -(entry_atr * cfg.thesis_loss_atr):
                        trend_against = False
                        rsi_val = 50.0
                        if rates_m5 is not None and len(rates_m5) >= 25:
                            closes = [float(r['close']) for r in rates_m5]

                            def _ema(vals, period):
                                k = 2.0 / (period + 1)
                                value = vals[0]
                                for val in vals[1:]:
                                    value = val * k + value * (1 - k)
                                return value

                            ema20 = _ema(closes[-40:], 20) if len(closes) >= 40 else _ema(closes, 20)
                            ema50 = _ema(closes[-60:], 50) if len(closes) >= 60 else _ema(closes, 50)
                            diffs = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
                            gains = [max(d, 0.0) for d in diffs[-14:]]
                            losses = [max(-d, 0.0) for d in diffs[-14:]]
                            avg_gain = sum(gains) / 14 if len(gains) == 14 else 0.0
                            avg_loss = sum(losses) / 14 if len(losses) == 14 else 0.0
                            if avg_loss > 0:
                                rsi_val = 100 - 100 / (1 + avg_gain / avg_loss)
                            elif avg_gain > 0:
                                rsi_val = 100.0
                            last_close = closes[-1]
                            if is_buy:
                                trend_against = ema20 < ema50 and last_close < ema20 and rsi_val < 45
                            else:
                                trend_against = ema20 > ema50 and last_close > ema20 and rsi_val > 55

                        if trend_against:
                            logger.warning(
                                "[%s] HYBRID THESIS_INVALID #%d: pnl_pts=%.2f (< -%.2f ATR), RSI=%.1f. Fechando antes do SL.",
                                pos.symbol, pos.ticket, current_pnl_pts, cfg.thesis_loss_atr, rsi_val
                            )
                            self.executor.close_position(pos.ticket)
                            self.auto_synth_engine.record_trade_result(pos.symbol, "loss")
                            self._cleanup_peak(peak_key, pos.symbol)
                            continue

                    max_seconds = cfg.max_candles * 300
                    if age_seconds >= max_seconds and profit_usd <= 0:
                        logger.info(
                            "[%s] HYBRID TIMEOUT #%d: %ds >= %ds, Profit=$%.2f. Encerrando trade sem continuacao.",
                            pos.symbol, pos.ticket, int(age_seconds), max_seconds, profit_usd
                        )
                        self.executor.close_position(pos.ticket)
                        self.auto_synth_engine.record_trade_result(pos.symbol, "loss")
                        self._cleanup_peak(peak_key, pos.symbol)
                        continue
                # --- VOLATILITY: Max loss proporcional + Trailing por faixas ═══
                # V7.6: Removido corte $5 fixo (contraprodutivo: matava trades antes do SL)
                # Agora o SL server-side 3×ATR é o principal, monitoring é backup
                else:
                    vol_profit_usd = pos.profit
                    _acct_info = mt5.account_info()
                    vol_max_loss = (
                        max(10.0, _acct_info.balance * 0.0025)
                        if is_synth_btc and _acct_info
                        else max(15.0, _acct_info.balance * 0.003) if _acct_info else 20.0
                    )
                    monitor_label = "BTC" if is_synth_btc else "VOL"

                    # Regra 0: MAX LOSS — backup do SL server-side (só corta se SL falhar)
                    if vol_profit_usd <= -vol_max_loss:
                        logger.warning(
                            "[%s] %s MAX_LOSS #%d: $%.2f <= -$%.2f max_loss (%ds). CORTE.",
                            pos.symbol, monitor_label, pos.ticket, vol_profit_usd,
                            vol_max_loss, int(age_seconds)
                        )
                        self.executor.close_position(pos.ticket)
                        self.auto_synth_engine.record_trade_result(pos.symbol, "loss")
                        self._cleanup_peak(peak_key, pos.symbol)
                        continue

                    # V8.3: ATR REAL-TIME — evita fallback errado após restart do bot.
                    # Fallback pos.price_open*0.007 dava 238pts para V75@34000 vs ATR real ~65pts
                    # → faixas de trailing triggavam tarde demais e BB_CENTRAL_EXIT fechava antes.
                    # Busca 25 velas para: ATR (últimas 15) + EMA21 (21+) + check candles (últimas 3)
                    _rates_live = mt5.copy_rates_from_pos(pos.symbol, mt5.TIMEFRAME_M5, 0, 25)
                    if _rates_live is not None and len(_rates_live) >= 14:
                        _tr_src = _rates_live[-15:]
                        _tr = [max(_tr_src[i]['high'] - _tr_src[i]['low'],
                                   abs(_tr_src[i]['high'] - _tr_src[i-1]['close']),
                                   abs(_tr_src[i]['low'] - _tr_src[i-1]['close']))
                               for i in range(1, len(_tr_src))]
                        entry_atr = sum(_tr) / len(_tr)
                    else:
                        entry_atr = getattr(self, '_entry_atr', {}).get(pos.symbol, pos.price_open * 0.003)

                    # ── AIRA LOSS EXIT ────────────────────────────────────────────────────────────
                    # Corte inteligente: loss > 1.5×ATR×lot E 2+ velas adversas E age >= 120s
                    # AIRA confirma: só corta se EMA virou contra (sem recuperação)
                    # Se EMA ainda alinhado = pullback em tendência → aguarda recuperação
                    _early_loss_usd = -(entry_atr * pos.volume * 1.5)
                    _early_loss_usd = max(_early_loss_usd, -6.0)  # Mínimo -$6
                    if vol_profit_usd < _early_loss_usd and age_seconds >= 120:
                        _adv = 0
                        if _rates_live is not None and len(_rates_live) >= 3:
                            _adv = sum(1 for r in _rates_live[-3:]
                                       if (is_buy and r['close'] < r['open']) or
                                          (not is_buy and r['close'] > r['open']))
                        if _adv >= 2:
                            _tech_loss = self._synth_m5_tech_check(_rates_live, is_buy) \
                                if _rates_live is not None else {'ema_aligned': False, 'rsi': 50.0}
                            if not _tech_loss['ema_aligned']:
                                # EMA virou contra: momentum confirmado, sem chance de recuperação
                                logger.warning(
                                    "[%s] VOL AIRA_LOSS_CUT #%d: Loss=$%.2f (lim=$%.2f), "
                                    "%d velas adversas, EMA contra (RSI=%.1f). CORTE.",
                                    pos.symbol, pos.ticket, vol_profit_usd,
                                    _early_loss_usd, _adv, _tech_loss['rsi']
                                )
                                self.executor.close_position(pos.ticket)
                                self.auto_synth_engine.record_trade_result(pos.symbol, "loss")
                                self._cleanup_peak(peak_key, pos.symbol)
                                continue
                            else:
                                # EMA ainda alinhado: pullback em tendência, pode recuperar
                                logger.info(
                                    "[%s] VOL AIRA_HOLD #%d: Loss=$%.2f, %d velas adversas "
                                    "MAS EMA ainda alinhado (RSI=%.1f). Aguardando recuperação.",
                                    pos.symbol, pos.ticket, vol_profit_usd, _adv, _tech_loss['rsi']
                                )

                    # ── VOLATILITY SMA20 SMART EXIT (AIRA WIN) ──────────────────────────────────
                    # Antes: fechava qualquer toque na SMA20 → micro wins de $1.50-$2.50
                    # Agora: verifica EMA8/21 — se trend intacto → move SL para BE e deixa rodar
                    #        só fecha quando EMA virou contra (reversão técnica confirmada)
                    if vol_profit_usd > 1.50:
                        rates22 = mt5.copy_rates_from_pos(pos.symbol, mt5.TIMEFRAME_M5, 0, 22)
                        if rates22 is not None and len(rates22) >= 20:
                            sma20 = sum(r['close'] for r in rates22[-20:]) / 20.0
                            price_at_sma20 = (
                                (not is_buy and current_price >= sma20) or
                                (is_buy and current_price <= sma20)
                            )
                            if price_at_sma20:
                                _tech_win = self._synth_m5_tech_check(rates22, is_buy)
                                if _tech_win['ema_aligned']:
                                    # EMA ainda alinhado: SMA20 é suporte/resistência, não reversão
                                    # Move SL para próximo da entrada e deixa trade continuar
                                    logger.info(
                                        "[%s] VOL SMA20_HOLD #%d: Tocou SMA20 (%.5f) mas EMA "
                                        "alinhado (RSI=%.1f, $%.2f). SL→BE, trade continua.",
                                        pos.symbol, pos.ticket, sma20,
                                        _tech_win['rsi'], vol_profit_usd
                                    )
                                    self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                             min_dist, digits, is_buy, lock_pct=0.10)
                                else:
                                    # EMA virou contra: reversão confirmada — fechar e garantir lucro
                                    logger.warning(
                                        "[%s] VOL SMA20_REV_EXIT #%d: Tocou SMA20 (%.5f) + "
                                        "EMA virou contra (RSI=%.1f). Fechando $%.2f.",
                                        pos.symbol, pos.ticket, sma20,
                                        _tech_win['rsi'], vol_profit_usd
                                    )
                                    self.executor.close_position(pos.ticket)
                                    self.auto_synth_engine.record_trade_result(pos.symbol, "win")
                                    self._cleanup_peak(peak_key, pos.symbol)
                                    continue

                    # Faixa 0 (BREAKEVEN): lucro > 0.5×ATR → trava 25%
                    if current_pnl_pts > entry_atr * 0.5:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.25)

                    # Faixa 1: lucro > 1×ATR → trava 40%
                    if current_pnl_pts > entry_atr * 1.0:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.40)

                    # Faixa 2: lucro > 2×ATR → trava 55%
                    if current_pnl_pts > entry_atr * 2.0:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.55)

                    # Faixa 3: lucro > 3.5×ATR → trava 70%
                    if current_pnl_pts > entry_atr * 3.5:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.70)

                    # Faixa 4: lucro > 6×ATR → trava 80%
                    if current_pnl_pts > entry_atr * 6.0:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.80)

                    # V7.6: Trailing exit DESATIVADO para Volatility
                    # O SL server-side (3×ATR) + faixas de proteção acima já gerenciam
                    # Trailing matava trades lucrativos em pullbacks normais (Vol 100 cortado a -$0.38)
                    # As faixas de lock_pct acima cuidam de proteger lucro via SL move

            except Exception as exc:
                logger.debug("Erro monitor sintéticos [%s]: %s", pos.symbol, exc)

    def _synth_m5_tech_check(self, rates: list, is_buy: bool) -> dict:
        """
        Análise técnica leve (EMA8/21 + RSI7) sobre rates M5 já carregados.
        Usada pelo AIRA Sintético para decisões de loss e win sem nova chamada MT5.
        Retorna: {ema_aligned, rsi_aligned, rsi, ema8, ema21}
        """
        closes = [r['close'] for r in rates]

        def _calc_ema(data, n):
            k = 2.0 / (n + 1)
            v = data[0]
            for x in data[1:]:
                v = x * k + v * (1 - k)
            return v

        ema8  = _calc_ema(closes, 8)  if len(closes) >= 8  else closes[-1]
        ema21 = _calc_ema(closes, 21) if len(closes) >= 21 else closes[-1]

        # RSI(7) simples
        rsi = 50.0
        if len(closes) >= 8:
            diffs  = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
            gains  = [max(d, 0)  for d in diffs[-7:]]
            losses = [max(-d, 0) for d in diffs[-7:]]
            ag = sum(gains)  / 7
            al = sum(losses) / 7
            if al > 0:
                rsi = 100 - 100 / (1 + ag / al)
            elif ag > 0:
                rsi = 100.0

        ema_aligned = (ema8 > ema21) if is_buy else (ema8 < ema21)
        rsi_aligned = (rsi > 50)     if is_buy else (rsi < 50)

        return {'ema_aligned': ema_aligned, 'rsi_aligned': rsi_aligned,
                'rsi': rsi, 'ema8': ema8, 'ema21': ema21}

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
        """Aguarda o próximo candle, mas checa trailing/breakeven a cada 10s.
        Sintéticos Boom/Crash são RE-AVALIADOS a cada ~60s (spikes acontecem em M1).
        """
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
        has_forex = False
        synth_cfg = self._settings.automatic_synthetics
        synthetic_btc_active = (
            synth_cfg.enabled and "BTCUSD" in getattr(synth_cfg, "active_symbols", [])
        )
        open_positions = self.executor.get_open_positions() or []
        for p in open_positions:
            if any(sn in p.symbol for sn in ("Boom", "Crash", "Volatility")) or (
                synthetic_btc_active and p.symbol == "BTCUSD"
            ):
                has_synth = True
            else:
                has_forex = True  # posição forex / metals / crypto aberta
        # Sintéticos: 3s (spikes imediatos) | Forex scalping: 5s | Sem posições: 10s
        if has_synth:
            check_interval = 3
        elif has_forex:
            check_interval = 5
        else:
            check_interval = 10
        elapsed = 0.0
        last_synth_eval = 0.0  # tempo desde última reavaliação de sintéticos
        synth_eval_interval = 60  # reavaliar Boom/Crash a cada 60s
        while elapsed < wait:
            sleep_time = min(check_interval, wait - elapsed)
            time.sleep(sleep_time)
            elapsed += sleep_time
            last_synth_eval += sleep_time

            # Verificar trailing/breakeven entre candles (exceto último ciclo)
            if elapsed < wait:
                try:
                    self.risk.apply_breakeven()
                    self.risk.apply_trailing_stop()
                    self.risk.smart_position_monitor()
                    self._check_early_exit()  # Consulta IA para ver reversões
                    # Monitor rápido de sintéticos (trailing + spike protection)
                    if synth_enabled:
                        self._monitor_synthetic_positions()

                    # Reavaliar sintéticos a cada ~60s (spikes M1 não esperam M5)
                    if synth_enabled and last_synth_eval >= synth_eval_interval:
                        last_synth_eval = 0.0
                        for synth_sym in self.auto_synth_engine.get_active_symbols():
                            self._process_synthetic_symbol(synth_sym, 0)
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
    parser = argparse.ArgumentParser(description="Oracle Pro Trading Bot")
    parser.add_argument("--profile", type=str, default=None,
                      help="Perfil de trading: forex_metal_crypto, synthetic")
    parser.add_argument("--train", action="store_true",
                      help="Modo treinamento LSTM")
    parser.add_argument("--train-synthetics", action="store_true",
                      help="Modo treinamento sintéticos")
    args = parser.parse_args()

    base_settings = load_settings()

    if args.profile:
        profile = base_settings.trading_profiles.profiles.get(args.profile)
        if not profile:
            print(f"Perfil '{args.profile}' não encontrado!")
            print(f"Perfis disponíveis: {list(base_settings.trading_profiles.profiles.keys())}")
            sys.exit(1)

        base_settings.trading.symbols = profile.symbols
        base_settings.trading.timeframe = profile.timeframe
        base_settings.trading.max_positions_per_symbol = profile.max_positions_per_symbol
        base_settings.trading.max_positions_total = profile.max_positions_total
        base_settings.risk.max_risk_per_trade_pct = profile.risk_per_trade_pct
        base_settings.risk.max_daily_loss_pct = profile.daily_loss_limit_pct
        base_settings.ai.signal_thresholds.min_confidence = profile.min_confidence
        base_settings.automatic_synthetics.enabled = profile.enable_synthetics

        print(f"Perfil ATIVADO: {profile.name} - {profile.description}")
        print(f"Símbolos: {profile.symbols + profile.symbols_synthetics}")
    else:
        active_profile = base_settings.trading_profiles.get_active()
        if active_profile:
            print(f"Perfil ativo: {active_profile.name}")

    settings = base_settings
    setup_logging(settings)

    if args.train:
        train_model(settings)
        return

    if args.train_synthetics:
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
