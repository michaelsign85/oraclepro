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
from zoneinfo import ZoneInfo

import pandas as pd
from dotenv import load_dotenv
load_dotenv()  # Carrega variáveis do .env

# Adiciona raiz do projeto ao path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config.config import load_settings, Settings
from modules.data_collector import DataCollector, DataPipeline
from modules.ai_brain import AIBrain, Signal
from modules import forex_trial
from modules.execution import OrderExecutor
from modules.risk_manager import RiskManager
from modules.orchestrator import Orchestrator
from modules.automatic_gold import AutomaticGoldEngine
from modules.automatic_synthetics import AutomaticSyntheticsEngine
from modules.synthetic_protection import SyntheticGuard
from modules.resilience import (
    setup_logging,
    ConnectionGuardian,
    HeartbeatMonitor,
    ErrorClassifier,
)

logger = logging.getLogger("oracle_pro.main")


# ═══════════════════════════ Trading Engine ═══════════════════════════════════

def automatic_gold(settings, symbol):
    cfg = settings.automatic_gold
    return (cfg.enabled and cfg.tradingMode == "automatic_gold" and
            symbol in (cfg.symbol, settings.resolve_broker_symbol(cfg.symbol)))


def latest_gold_bar(last):
    stamp = int(last.value // 10**9) if isinstance(last, pd.Timestamp) else int(last)
    return stamp + 300 == int(time.time()) // 300 * 300


def trial_pair(engine, symbol):
    trial = getattr(getattr(engine, 'brain', None), 'forex_trial', None)
    return isinstance(trial, forex_trial.ForexTrial) and symbol in trial.symbols


def signal_frame(engine, symbol):
    """Automatic Gold and trial pairs require the latest completed M5."""
    trial = trial_pair(engine, symbol)
    if not trial and not automatic_gold(engine._settings, symbol):
        return engine.collector.fetch_ohlcv(symbol=symbol, bars=500)
    frame = engine.collector.fetch_ohlcv(symbol=symbol, timeframe="M5", bars=800 if trial else 500, closed_only=True)
    if frame.empty:
        return frame
    last = frame.index[-1]
    if not latest_gold_bar(last):
        logger.warning("[%s] Sinal bloqueado | Aguardando última M5 fechada, recebida %s", symbol, last)
        return frame.iloc[:0]
    return frame


def trial_features(engine, frame):
    # Duplicated prices at distinct times are valid. Never fill missing OHLC.
    enriched = engine.pipeline.add_indicators(frame)
    if enriched.empty or enriched.index[-1] != frame.index[-1] or not latest_gold_bar(enriched.index[-1]):
        raise ValueError('Última M5 fechada ausente para o candidato Forex')
    return enriched, forex_trial.sequence(enriched)


def prediction_input(engine, symbol, normalized):
    config = engine._settings.ai.lstm
    if automatic_gold(engine._settings, symbol):
        return engine.pipeline.latest_closed_sequence(normalized, config.features, config.sequence_length)
    features = [f for f in config.features if f in normalized.columns]
    sequences, _ = engine.pipeline.create_sequences(normalized, features, seq_length=config.sequence_length)
    return sequences[-1:].copy()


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
        self.gold_demo = None
        self.btc_demo = None
        btc_root = Path(__file__).parent/'btc-demo'
        self.btc_trial = (btc_root/'enabled').is_file()
        if self.btc_trial:
            try:
                import MetaTrader5 as mt5
                if (btc_root/'gen529').is_dir():
                    from modules.btc529_demo import Demo529 as BitcoinDemo
                else:
                    from modules.btc_demo import BitcoinDemo
                self.btc_demo = BitcoinDemo(mt5, Path('/state'), btc_root)
                self.risk.btc_managed = self.btc_demo.managed
            except Exception:
                logger.exception('[BTCUSD] Estratégia BTC indisponível. Novas entradas bloqueadas.')
        if settings.automatic_gold.xgbDemo and automatic_gold(settings, 'XAUUSD'):
            try:
                import MetaTrader5 as mt5
                from modules.gold_xgb import GoldDemo
                root = Path(__file__).parent/'xgb-demo'
                if (root/'gen114').exists():
                    from modules.gold114_demo import Gold114
                    self.gold_demo = Gold114(root/'gen114', Path('/state'), mt5, settings.trading.magic_number)
                    self.risk.gold_managed = self.gold_demo.managed
                else:
                    self.gold_demo = GoldDemo(root, Path('/state'), mt5, settings.trading.magic_number)
            except Exception:
                logger.exception('[XAUUSD] XGBoost indisponível. Novas entradas bloqueadas.')

        # ── Motor Sintéticos (Sidecar) ─────────────────
        self.auto_synth_engine = AutomaticSyntheticsEngine(settings, self.collector, self.risk)
        if settings.automatic_synthetics.enabled:
            self.synthetic_guard = SyntheticGuard(
                Path(settings.resilience.log_file).with_name("synthetic-protection.json"),
                settings.trading.magic_number,
            )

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
        active_symbols = self._settings.get_active_symbols() if hasattr(self._settings, "get_active_symbols") else self._settings.trading.symbols
        logger.info("  Símbolos: %s | Timeframe: %s",
                     ", ".join(active_symbols),
                     self._settings.trading.timeframe)
        active_profile = self._settings.get_active_profile() if hasattr(self._settings, "get_active_profile") else None
        logger.info("Horários de entrada (Manaus) | Forex e ouro %s–%s conforme mercado | BTCUSD 24h | Sintéticos habilitados apenas no fim de semana",
                    self._settings.trading.allowed_hours['start'], self._settings.trading.allowed_hours['end'])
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

    def _monitor_btc_demo(self):
        if self.btc_demo is not None:
            try:
                self.btc_demo.review(self.executor)
            except Exception:
                logger.exception('[BTCUSD] Falha ao monitorar stops. Stops do MT5 preservados.')

    def _monitor_gold_demo(self):
        if self.gold_demo is not None:
            try:
                self.gold_demo.monitor(self.collector, self.executor)
            except Exception:
                logger.exception('[XAUUSD] Falha na avaliação XGBoost. Stops técnicos preservados.')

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
                may_open = self.risk.check_daily_loss_limit()
                self._track_closed_trades()
                self._monitor_btc_demo()
                if not may_open:
                    logger.warning("Novas entradas bloqueadas pelo limite diário.")
                    self.orchestrator.on_risk_alert(self.risk.risk_summary())

                # ── 3. Iterar sobre cada símbolo ─────────────────────────────
                active_symbols = self._settings.get_active_symbols() if hasattr(self._settings, "get_active_symbols") else self._settings.trading.symbols
                # After a reload, manage existing trades until the next M5 open.
                if cycle == 1 and self.gold_demo is not None and time.time() % 300 > 20:
                    logger.info('[XAUUSD] XGBoost iniciado. Novas entradas no próximo ciclo M5.')
                    may_open = False
                if may_open:
                    for symbol in active_symbols:
                        self._process_symbol(symbol, cycle)

                # ── 3b. Processar sintéticos (se ativado) ────────────────────
                if may_open and self._settings.automatic_synthetics.enabled:
                    for synth_sym in self.auto_synth_engine.get_active_symbols():
                        self._process_synthetic_symbol(synth_sym, cycle)

                if self._settings.automatic_synthetics.enabled:
                    self._monitor_synthetic_positions()

                # ── 4. Breakeven nas posições abertas ──────────────────────
                self.risk.apply_breakeven()

                # ── 5. Trailing Stop em TODAS as posições abertas ────────────
                self.risk.apply_trailing_stop()

                # ── 5b. Smart Position Monitor (gestão ativa com IA) ─────────
                self.risk.smart_position_monitor()

                # ── 5c. AI Position Re-Analyzer (AIRA) ──────────────────────
                self._ai_position_reanalyze()
                self._monitor_gold_demo()

                # ── 7. Aguardar próximo ciclo ────────────────────────────────
                debate = getattr(self.executor, 'bull_bear', None)
                if debate is not None:
                    debate.scan(active_symbols)
                    head = getattr(self.executor, 'head_trader', None)
                    if head is not None:
                        head.scan(active_symbols, debate)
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

    def _track_closed_trades(self) -> bool:
        """Verifica histórico recente e atualiza _last_trade_result / _consecutive_losses."""
        import MetaTrader5 as mt5
        from datetime import datetime, timedelta

        try:
            synthetic = self._settings.automatic_synthetics.enabled
            positions = mt5.positions_get() if synthetic else ()
            if positions is None:
                return False
            open_ids = {getattr(p, "identifier", p.ticket) for p in positions}
            now = datetime.utcnow()
            restore = getattr(self, 'gold_demo', None) is not None and not hasattr(self, '_tracked_deals')
            since = now - timedelta(minutes=65 if synthetic or restore else 30)
            deals = mt5.history_deals_get(since, now)
            if deals is None:
                return False
            if synthetic and not self.auto_synth_engine.sync_closed_positions(
                    deals, open_ids, self._settings.trading.magic_number):
                return False

            # Filtrar apenas fechamentos (entry == 1 = saída)
            if not hasattr(self, "_tracked_deals"):
                self._tracked_deals: dict = {}

            for deal in sorted(deals, key=lambda row: (row.time, row.ticket)):
                if restore and deal.entry == 0 and deal.magic == self._settings.trading.magic_number:
                    self._last_trade_time[deal.symbol] = max(self._last_trade_time.get(deal.symbol, 0), deal.time)
                if deal.entry not in (1, 2, 3) or deal.magic != self._settings.trading.magic_number:
                    continue
                if deal.ticket in self._tracked_deals:
                    continue
                self._tracked_deals[deal.ticket] = deal.time

                sym = deal.symbol
                profit = deal.profit + deal.swap + deal.commission + deal.fee
                if profit >= 0:
                    self._last_trade_result[sym] = "win"
                    self._consecutive_losses[sym] = 0
                else:
                    self._last_trade_result[sym] = "loss"
                    self._consecutive_losses[sym] = self._consecutive_losses.get(sym, 0) + 1
                    logger.info(
                        "[%s] Loss registrado (%.2f). Losses consecutivos: %d → cooldown aumentado.",
                        sym, profit, self._consecutive_losses[sym],
                    )

            cutoff = (since - datetime(1970, 1, 1)).total_seconds()
            self._tracked_deals = {ticket: closed_at for ticket, closed_at in self._tracked_deals.items()
                                   if closed_at >= cutoff}
            return True

        except Exception as exc:
            logger.debug("Histórico de fechamentos indisponível: %s", exc)
            return False

    # ── Processar um símbolo ─────────────────────────────────────────────────

    def _process_symbol(self, symbol: str, cycle: int) -> None:
        """Executa o ciclo completo de análise e decisão para um símbolo."""
        try:
            # ── Cooldown adaptativo: mais tempo após losses ─────────────
            last_time = self._last_trade_time.get(symbol, 0)
            adaptive_cd = self._get_adaptive_cooldown(symbol)
            eligible_at = last_time + adaptive_cd
            if time.time() < eligible_at:
                logger.info("[%s] Intervalo entre operações ativo até %s. Nova análise no próximo ciclo após esse horário.",
                            symbol, datetime.fromtimestamp(eligible_at).strftime("%H:%M:%S"))
                return

            if symbol == 'BTCUSD' and getattr(self, 'btc_trial', False):
                if self.btc_demo is None:
                    logger.error('[BTCUSD] Sinal bloqueado | Estratégia BTC indisponível')
                elif self.btc_demo.enter(self._settings, self.executor):
                    self._last_trade_time[symbol] = time.time()
                return

            # Coletar dados
            df = signal_frame(self, symbol)
            if df.empty:
                logger.warning("[%s] Sem dados. Pulando.", symbol)
                return

            # ── Proteção contra dados stale ──────────────────────────────
            last_bar = df.index[-1]
            from datetime import datetime as _dt
            data_age_min = (_dt.utcnow() - last_bar.to_pydatetime()).total_seconds() / 60
            _stale_limits = {"M1": 5, "M5": 15, "M15": 45, "M30": 90, "H1": 180, "H4": 480}
            max_age = _stale_limits.get(self._settings.trading.timeframe, 15)
            if data_age_min > max_age:
                logger.warning(
                    "[%s] ⚠️ DADOS STALE (%.0f min). Pulando para evitar decisões com dados velhos.",
                    symbol, data_age_min,
                )
                return

            # Pipeline de pré-processamento
            if trial_pair(self, symbol):
                df_enriched, X_latest = trial_features(self, df)
            else:
                df_clean = self.pipeline.clean(df)
                df_enriched = self.pipeline.add_indicators(df_clean)
                df_normalized = self.pipeline.normalize(df_enriched, fit=True)
                if automatic_gold(self._settings, symbol) and (
                        df_normalized.empty or df_normalized.index[-1] != df.index[-1]):
                    logger.warning("[%s] Sinal bloqueado | Última M5 ausente após normalização", symbol)
                    return
                X_latest = prediction_input(self, symbol, df_normalized)
            if len(X_latest) == 0:
                logger.warning("[%s] Sequência insuficiente para predição.", symbol)
                return

            # Gerar sinal IA
            signal = self.brain.generate_signal(
                df=df_enriched,
                X_latest=X_latest,
                headlines=None,
                symbol=symbol,
            )
            head = getattr(self.executor, 'head_trader', None)
            if head is not None and trial_pair(self, symbol):
                votes = signal.metadata
                head.observe(symbol, signal.direction, df.index[-1].value//10**9 + 300,
                             'CNN-GRU '+votes['forex_candidate'] if votes.get('forex_candidate') else None,
                             f"Rede {votes.get('network_vote','—')} · técnica {votes.get('technical_vote','—')}",
                             votes.get('network_vote','UNKNOWN'))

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
            if automatic_gold(self._settings, symbol):
                policy = getattr(self, 'gold_demo', None)
                if self._settings.automatic_gold.xgbDemo and (policy is None or self._settings.trading.timeframe != 'M5'):
                    logger.error("[%s] Entrada bloqueada. XGBoost requer modelos válidos e M5.", symbol)
                    return
                logger.info("[%s] Automatic Gold | Força combinada=%.2f | Direção=%s", symbol, signal.confidence, signal.direction)
                
                gen114 = hasattr(policy, 'decide')
                decision = policy.decide(self.auto_gold_engine, df) if gen114 else self.auto_gold_engine.generate_decision(
                    ai_confidence=signal.confidence,
                    ai_direction=signal.direction if signal.direction in ("BUY", "SELL") else None,
                    closed_m5=df,
                )
                if not decision.allowed:
                    if gen114:
                        logger.info('[XAUUSD] Gen 1.14 | Sinal: NEUTRAL | %s', decision.blockReason)
                        if head is not None:
                            head.observe(symbol, 'NEUTRAL', df.index[-1].value//10**9 + 300,
                                         'Individual '+policy.version, decision.blockReason)
                    if policy:
                        policy.record('filtered',bar=int(df.index[-1].value//10**9)+300,
                                      technical=signal.metadata["technical_vote"],reason=decision.blockReason)
                    logger.info("[%s] Auto Gold Bloqueado: %s", symbol, decision.blockReason)
                    return

                if not self.risk.check_daily_loss_limit(
                    symbol=symbol, limit_pct=self._settings.automatic_gold.dailyLossLimitPct,
                ):
                    return
                
                if not latest_gold_bar(df.index[-1]):
                    logger.warning("[%s] Sinal bloqueado | M5 expirou durante a análise", symbol)
                    return
                logger.info("[%s] Sinal: %s | Regra=%s | Rede=%s | Técnica=%s | Combinado=%s | Aguardando MT5",
                            symbol, decision.direction, decision.selectedStrategy, signal.metadata["network_vote"],
                            signal.metadata["technical_vote"], signal.direction)
                
                proposal = None
                def gate(tick):
                    nonlocal proposal
                    proposal = policy.proposal(df, decision, tick)
                    if head is not None:
                        version = ('Candidato exclusivo ' if policy.reference is not None else 'Individual ')+policy.version
                        head.observe(symbol, decision.direction if proposal is not None else 'NEUTRAL',
                                     df.index[-1].value//10**9 + 300, version,
                                     'XGBoost aprovou' if proposal is not None else 'XGBoost vetou')
                    return proposal is not None

                # Score the same quote used to build the order request.
                try:
                    result = self.executor.open_position(
                        direction=decision.direction,
                        volume=decision.recommendedLot,
                        sl=decision.stopLoss,
                        tp=decision.takeProfit,
                        comment=f"{'XGB114' if gen114 else 'XGB' if policy else 'AutoGold'}_{decision.selectedStrategy}_{decision.direction}",
                        entry_gate=gate if policy else None,
                        symbol=symbol,
                    )
                    if not result.success:
                        if result.retcode == -2:
                            return
                        if policy:
                            policy.record('rejected',retcode=result.retcode)
                        logger.warning("[%s] Sinal bloqueado | Ordem rejeitada | código=%s | %s | Sem iniciar intervalo", symbol, result.retcode, result.comment)
                        return
                    logger.info("[%s] Ordem executada | %s #%s | Preço=%s | Lote=%s", symbol,
                                decision.direction, result.ticket, result.price, result.volume)
                    self.auto_gold_engine.record_open(decision)
                    self._last_trade_time[symbol] = time.time()
                    if policy:
                        policy.filled(result, proposal)
                except Exception as e:
                    logger.error("[%s] Falha Crítica ao tentar executar via Auto Gold: %s", symbol, e)
                return  # Interrompe o fluxo legadonormal

            # ════════════════════════════════════════════════════════════════════
            # ── FLUXO PADRÃO LEGADO (MANUAL) ────────────────────────────────────
            # ════════════════════════════════════════════════════════════════════

            # Executar se sinal válido + filtro de qualidade
            if signal.direction in ("BUY", "SELL"):
                # ── Smart Position Scaling: 2ª posição só se 1ª em lucro ──
                if trial_pair(self, symbol) and forex_trial.entry_conflict(
                        signal.direction, signal.metadata["network_vote"]):
                    logger.info("[%s] Sinal bloqueado | Forex demo | %s contra voto %s da rede",
                                symbol, signal.direction, signal.metadata["network_vote"])
                    return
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
                    _macd_h = df_enriched["macd_hist"].iloc[-1]
                    if (signal.direction == "BUY" and _macd_h < 0) or \
                       (signal.direction == "SELL" and _macd_h > 0):
                        logger.info(
                            "[%s] Sinal bloqueado | %s — MACD histogram (%.5f) contrário à direção.",
                            symbol, signal.direction, _macd_h,
                        )
                        return

                # ── Consistência: não inverter direção rapidamente ────────
                last_dir = self._last_direction.get(symbol)
                if last_dir and last_dir != signal.direction:
                    # Modo agressivo M1: permite inversão com conf >= 0.18 (alinhado com min_confidence)
                    if signal.confidence < 0.18:
                        logger.info(
                            "[%s] Sinal bloqueado | %s — última operação foi %s (evitar flip-flop).",
                            symbol, signal.direction, last_dir,
                        )
                        return

                filter_result = self._signal_quality_filter(
                    signal.direction, df_enriched, symbol
                )
                if filter_result in ("ALLOW", "REVERSAL"):
                    filled = self._execute_signal(signal, df_enriched, symbol)
                    if filled and filter_result == "REVERSAL":
                        logger.info("[%s] Sinal: %s | SCALP contra-tendência executado e confirmado pelo MT5.",
                                    symbol, signal.direction)
                else:
                    logger.info(
                        "[%s] Sinal bloqueado | %s contra tendência superior sem reversão RSI.",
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
            if existing is None or existing:
                return  # Já tem posição aberta, pula silenciosamente
            if not self._track_closed_trades():
                return

            decision = self.auto_synth_engine.generate_decision(
                symbol=symbol,
                ai_confidence=0.5,   # Sintéticos operam primariamente por técnico
                ai_direction=None,
            )

            if not decision.allowed:
                if decision.blockReason and "cooldown" not in decision.blockReason.lower():
                    logger.info("[Synth:%s] Bloqueado: %s", symbol, decision.blockReason)
                return

            if (self._settings.automatic_synthetics.weekend_only
                    and datetime.now(ZoneInfo("America/Manaus")).weekday() < 5):
                logger.info("[Synth:%s] Entrada bloqueada: sintéticos operam aos sábados e domingos (Manaus).", symbol)
                return

            logger.info(
                "[Synth:%s] EXECUTANDO: %s | Strat=%s | Lote=%.2f | SL=%.5f TP=%.5f",
                symbol, decision.direction, decision.selectedStrategy,
                decision.recommendedLot, decision.stopLoss, decision.takeProfit,
            )

            result = self.executor.open_position(
                direction=decision.direction,
                volume=decision.recommendedLot,
                sl=decision.stopLoss,
                tp=decision.takeProfit,
                comment=f"Synth_{decision.selectedStrategy}_{decision.direction}",
                symbol=symbol,
            )
            if not result.success:
                return
            if hasattr(self.auto_synth_engine, "record_open"):
                self.auto_synth_engine.record_open(decision)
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
                    if direction == "BUY" and rsi_val <= 35:
                        logger.debug(
                            "[%s] BUY contra M15 (%s) mas RSI=%.1f (oversold) → REVERSAL",
                            symbol, m15_trend, rsi_val,
                        )
                        return "REVERSAL"
                    if direction == "SELL" and rsi_val >= 65:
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
                logger.info(
                    "[%s] %s REJEITADO — H1 (%s) E M15 (%s) ambos contra. BLOCK definitivo.",
                    symbol, direction, htf_trend, m15_trend,
                )
                return "BLOCK"

            # H1 contra mas M15 alinhado → RSI reversal check (M15 dá suporte)
            if h1_contra and m15_aligned:
                if rsi_val is not None:
                    if direction == "BUY" and rsi_val <= 35:
                        logger.debug(
                            "[%s] BUY contra %s (%s) mas M15 (%s) + RSI=%.1f → REVERSAL",
                            symbol, htf_label, htf_trend, m15_trend, rsi_val,
                        )
                        return "REVERSAL"
                    if direction == "SELL" and rsi_val >= 65:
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

    def _execute_signal(self, signal: Signal, df, symbol: str = None) -> bool:
        """Calcula risk levels e envia a ordem."""
        import MetaTrader5 as mt5

        symbol = symbol or self._settings.trading.symbol
        broker_sym = self._settings.resolve_broker_symbol(symbol)
        info = mt5.symbol_info(broker_sym)
        tick = mt5.symbol_info_tick(broker_sym)
        if tick is None or info is None:
            logger.warning("[%s] Sinal bloqueado | Sem cotação ou especificação do MT5.", symbol)
            return False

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
            "[%s] Níveis de risco [%s]: SL=%.5f | TP=%.5f | Size=%.2f | RR=%.2f",
            symbol, levels.method, levels.stop_loss, levels.take_profit,
            levels.position_size, levels.risk_reward_ratio,
        )

        # Só executa se Risk/Reward for favorável
        min_rr = self._settings.ai.signal_thresholds.min_rr
        if levels.risk_reward_ratio < min_rr:
            logger.info("[%s] Sinal bloqueado | R/R insuficiente (%.2f < %.2f). Operação descartada.", symbol, levels.risk_reward_ratio, min_rr)
            return False

        # ── Rejeitar se position_size = 0 (volume_min excede risco) ────
        if levels.position_size <= 0:
            logger.info("[%s] Sinal bloqueado — volume mínimo do broker excede orçamento de risco.", symbol)
            return False

        # ── Filtro de spread: SL deve ser ≥ 1.5× spread ─────────────────
        spread_price = info.spread * info.point if info else 0
        sl_dist = abs(price - levels.stop_loss)
        if spread_price > 0 and sl_dist < spread_price * 1.5:
            logger.info(
                "[%s] Sinal bloqueado — SL (%.5f) < 1.5× spread (%.5f). Spread muito alto.",
                symbol, sl_dist, spread_price * 1.5,
            )
            return False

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

        else:
            logger.warning("[%s] Sinal bloqueado | %s sem execução confirmada | código=%s | %s",
                           symbol, signal.direction, result.retcode, result.comment)
        self.orchestrator.on_order(result)
        return bool(result.success)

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
                if getattr(self,'btc_demo',None) is not None and self.btc_demo.managed(pos):
                    continue
                if getattr(getattr(self,'risk',None),'gold_managed',None) and self.risk.gold_managed(pos):
                    continue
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

        _tf_sec = {"M1": 60, "M5": 300, "M15": 900, "M30": 1800, "H1": 3600}
        min_open_time = _tf_sec.get(self._settings.trading.timeframe, 300) * 2

        positions = self.executor.get_open_positions()
        if not positions:
            return

        import MetaTrader5 as mt5

        for pos in positions:
            if getattr(self,'btc_demo',None) is not None and self.btc_demo.managed(pos):
                continue
            if getattr(getattr(self,'risk',None),'gold_managed',None) and self.risk.gold_managed(pos):
                continue
            sym = pos.symbol

            if (now - self._last_aira_check.get(sym, 0)) < recheck_interval:
                continue

            gold = automatic_gold(self._settings, sym)
            observe_only = gold and now - pos.time < 600
            if observe_only:
                if now - pos.time < 180 or pos.profit >= 0:
                    continue
            elif not gold and now - pos.time < min_open_time:
                continue

            if any(s in sym for s in ("Boom", "Crash", "Volatility")):
                continue

            # A shadow reading must never suppress a later actionable check.
            if not observe_only:
                self._last_aira_check[sym] = now

            try:
                df = signal_frame(self, sym)
                if df.empty or len(df) < 60:
                    continue

                if trial_pair(self, sym):
                    df_enriched, X_latest = trial_features(self, df)
                else:
                    df_clean = self.pipeline.clean(df)
                    df_enriched = self.pipeline.add_indicators(df_clean)
                    df_normalized = self.pipeline.normalize(df_enriched, fit=True)
                    if gold and (df_normalized.empty or df_normalized.index[-1] != df.index[-1]):
                        logger.warning("[AIRA] [%s] Última M5 ausente após normalização", sym)
                        continue
                    X_latest = prediction_input(self, sym, df_normalized)
                if len(X_latest) == 0:
                    continue

                signal = self.brain.generate_signal(
                    df=df_enriched,
                    X_latest=X_latest,
                    headlines=None,
                    symbol=sym,
                )

                is_buy = pos.type == mt5.ORDER_TYPE_BUY
                pos_dir = "BUY" if is_buy else "SELL"

                ai_contradicts = (
                    (is_buy and signal.direction == "SELL")
                    or (not is_buy and signal.direction == "BUY")
                )

                if observe_only:
                    logger.info("[AIRA] [%s] Observação antecipada #%d | Rede=%s | Técnica=%s | "
                                "Combinado=%s | Resultado=%.2f | Sem enviar ordem",
                                sym, pos.ticket, signal.metadata["network_vote"],
                                signal.metadata["technical_vote"], signal.direction, pos.profit)
                    continue

                if not ai_contradicts:
                    logger.debug(
                        "[AIRA] [%s] combinado=%s (conf=%.2f) sem oposição a %s #%d (P&L: $%.2f) — mantendo",
                        sym, signal.direction, signal.confidence, pos_dir, pos.ticket, pos.profit,
                    )
                    continue

                should_close = False
                reason = ""

                if pos.profit > 0.50:
                    if signal.confidence >= 0.20:
                        should_close = True
                        reason = (
                            f"AIRA Profit Protect: combinado={signal.direction} "
                            f"(conf={signal.confidence:.2f}), P&L=${pos.profit:.2f}"
                        )

                elif pos.profit < -0.50:
                    if signal.confidence >= 0.30:
                        should_close = True
                        reason = (
                            f"AIRA Smart Cut: combinado={signal.direction} "
                            f"(conf={signal.confidence:.2f}), P&L=${pos.profit:.2f} "
                            f"— cortando antes do SL"
                        )

                if should_close:
                    logger.warning(
                        "[%s] 🧠 %s [Pos: %s #%d]",
                        sym, reason, pos_dir, pos.ticket,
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
                        "[AIRA] [%s] combinado=%s (conf=%.2f) contradiz %s, mas P&L=$%.2f "
                        "abaixo do threshold — mantendo #%d",
                        sym, signal.direction, signal.confidence, pos_dir,
                        pos.profit, pos.ticket,
                    )

            except Exception as exc:
                logger.error("[AIRA] Erro ao reanalisar %s: %s", sym, exc)

    # ── Monitor Boom/Crash — Saída Rápida Pós-Spike ─────────────────────────

    def _monitor_synthetic_positions(self) -> None:
        """
        Monitora TODAS as posições sintéticas (Boom/Crash + Volatility).

        Boom/Crash — DUAS estratégias:
        1. MICRO-SCALP (Anti-Spike, pós-spike, COM drift):
           - Target: $1 | Stop: $1.50 | Max: 8 min
        2. SPIKE_CATCH (pré-spike, CONTRA drift):
           - Target: $3 | Stop: $2 | Max: 5 min
        - Trailing e breakeven adaptativos por estratégia
        - Detecta estratégia via pos.comment

        Na demo, o guard combina o risco inicial com as faixas de ATR.
        Replays antigos sem guard continuam com a proteção física original.
        """
        import MetaTrader5 as mt5

        positions = self.executor.get_open_positions()
        if not positions:
            return

        guard = getattr(self, "synthetic_guard", None)
        if guard is not None:
            guard.prune(positions)
        synth_names = ("Boom", "Crash", "Volatility")

        # Scalp config (Boom/Crash)
        scalp_cfg = self._settings.automatic_synthetics.boom_crash_strategy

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

                if guard is not None:
                    atr = getattr(self, "_entry_atr", {}).get(pos.symbol, 0.0)
                    if guard.check(pos, tick, info, self.executor, atr=atr,
                                   boom=scalp_cfg if is_boom_crash else None):
                        continue

                    if is_boom_crash:
                        # A estratégia atual de Boom usa ATR e SL/TP no MT5.
                        # Os parâmetros de micro-scalp pertencem ao simulador legado.
                        continue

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

                # ═══ BOOM/CRASH: MICRO-SCALP $1 ou SPIKE_CATCH $3 ═══
                if is_boom_crash:
                    profit_usd = pos.profit  # PnL em dólares (direto do MT5)
                    is_spike_catch = "SPIKE_CATCH" in (pos.comment or "")

                    # Parâmetros variam por estratégia
                    if is_spike_catch:
                        target_usd = scalp_cfg.spike_catch_target_usd      # $3
                        max_loss_usd = scalp_cfg.spike_catch_max_loss_usd  # $2
                        max_seconds = scalp_cfg.spike_catch_max_seconds    # 5 min
                        trail_trigger = scalp_cfg.spike_catch_trail_trigger_usd  # $1.50
                        trail_lock = scalp_cfg.spike_catch_trail_lock_pct  # 50%
                        tag = "SPIKE_CATCH"
                    else:
                        target_usd = scalp_cfg.scalp_target_usd            # $1
                        max_loss_usd = scalp_cfg.scalp_max_loss_usd        # $1.50
                        max_seconds = scalp_cfg.scalp_max_seconds           # 8 min
                        trail_trigger = scalp_cfg.scalp_trail_trigger_usd   # $0.60
                        trail_lock = scalp_cfg.scalp_trail_lock_pct         # 40%
                        tag = "SCALP"

                    # Regra 1: TARGET
                    if profit_usd >= target_usd:
                        logger.info(
                            "[%s] %s TARGET #%d: $%.2f >= $%.2f target (%ds). LUCRO!",
                            pos.symbol, tag, pos.ticket, profit_usd,
                            target_usd, int(age_seconds)
                        )
                        self.executor.close_position(pos.ticket)
                        self._cleanup_peak(peak_key, pos.symbol)
                        continue

                    # Regra 2: STOP LOSS
                    if profit_usd <= -max_loss_usd:
                        logger.warning(
                            "[%s] %s STOP #%d: $%.2f <= -$%.2f max_loss (%ds). CORTE.",
                            pos.symbol, tag, pos.ticket, profit_usd,
                            max_loss_usd, int(age_seconds)
                        )
                        self.executor.close_position(pos.ticket)
                        self._cleanup_peak(peak_key, pos.symbol)
                        continue

                    # Regra 3: MAX TIME
                    if age_seconds >= max_seconds:
                        result = "win" if profit_usd > 0 else "loss"
                        logger.info(
                            "[%s] %s TIMEOUT #%d: %ds >= %ds. Profit=$%.2f — %s.",
                            pos.symbol, tag, pos.ticket, int(age_seconds),
                            max_seconds, profit_usd, result.upper()
                        )
                        self.executor.close_position(pos.ticket)
                        self._cleanup_peak(peak_key, pos.symbol)
                        continue

                    # Regra 4: TRAILING
                    if current_peak >= trail_trigger:
                        lock_value = current_peak * trail_lock
                        if profit_usd < lock_value:
                            logger.info(
                                "[%s] %s TRAIL #%d: Peak=$%.2f, Atual=$%.2f < Lock=$%.2f (%ds)",
                                pos.symbol, tag, pos.ticket, current_peak, profit_usd,
                                lock_value, int(age_seconds)
                            )
                            self.executor.close_position(pos.ticket)
                            self._cleanup_peak(peak_key, pos.symbol)
                            continue

                    # Regra 5: BREAKEVEN — se chegou a $0.15+, proteger via SL
                    if guard is None and profit_usd >= scalp_cfg.scalp_breakeven_usd and current_pnl_pts > 0:
                        self._move_sl_to_protect(pos, current_price, current_pnl_pts,
                                                 min_dist, digits, is_buy, lock_pct=0.30)

                # ═══ VOLATILITY: Max loss proporcional + Trailing por faixas ═══
                # V7.6: Removido corte $5 fixo (contraprodutivo: matava trades antes do SL)
                # Agora o SL server-side 3×ATR é o principal, monitoring é backup
                else:
                    vol_profit_usd = pos.profit
                    _acct_info = mt5.account_info()
                    vol_max_loss = max(15.0, _acct_info.balance * 0.003) if _acct_info else 20.0  # V7.14: 0.3% bal, min $15

                    # Regra 0: MAX LOSS — backup do SL server-side (só corta se SL falhar)
                    if vol_profit_usd <= -vol_max_loss:
                        logger.warning(
                            "[%s] VOL MAX_LOSS #%d: $%.2f <= -$%.2f max_loss (%ds). CORTE.",
                            pos.symbol, pos.ticket, vol_profit_usd,
                            vol_max_loss, int(age_seconds)
                        )
                        self.executor.close_position(pos.ticket)
                        self._cleanup_peak(peak_key, pos.symbol)
                        continue

                    if guard is not None:
                        continue  # A proteção integrada já aplicou a maior faixa válida.

                    # V7.15: Faixas de trailing baseadas em ATR (não mais %)
                    # Resolvem o problema de % ser muito apertado para Vol 100 (0.03%=0.2pts)
                    # ATR padrão ~5pts Vol100, ~120pts Vol75 — faixas escalam corretamente
                    entry_atr = getattr(self, '_entry_atr', {}).get(pos.symbol, pos.price_open * 0.007)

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
                logger.exception("Erro monitor sintéticos [%s]: %s", pos.symbol, exc)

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

        logger.info("Motor monitorando. Próximo ciclo previsto para %s.",
                    datetime.fromtimestamp(next_candle + 2).strftime("%H:%M:%S"))

        # Em vez de dormir o tempo todo, checa trailing/breakeven periodicamente
        # Se tiver posições sintéticas, checa a cada 3s (proteção ativa)
        has_synth = False
        synth_enabled = self._settings.automatic_synthetics.enabled
        if synth_enabled:
            import MetaTrader5 as mt5
            for p in (self.executor.get_open_positions() or []):
                if any(sn in p.symbol for sn in ("Boom", "Crash", "Volatility")):
                    has_synth = True
                    break
        check_interval = 3 if has_synth else 10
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
                if synth_enabled:
                    try:
                        self._monitor_synthetic_positions()
                    except Exception:
                        logger.exception("Falha na consulta de proteção dos sintéticos")
                self._monitor_btc_demo()
                try:
                    self.risk.apply_breakeven()
                    self.risk.apply_trailing_stop()
                    self.risk.smart_position_monitor()
                    self._check_early_exit()  # Consulta IA para ver reversões
                    self._monitor_gold_demo()

                    # Reavaliar sintéticos a cada ~60s (spikes M1 não esperam M5)
                    if synth_enabled and last_synth_eval >= synth_eval_interval:
                        last_synth_eval = 0.0
                        if self.risk.check_daily_loss_limit():
                            for synth_sym in self.auto_synth_engine.get_active_symbols():
                                self._process_synthetic_symbol(synth_sym, 0)
                            # Uma entrada entre velas não pode esperar o próximo M5 para acelerar.
                            if any(p.symbol.startswith(("Boom ", "Crash ", "Volatility "))
                                   for p in self.executor.get_open_positions()):
                                check_interval = 3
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
