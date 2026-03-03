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

    # ── Inicialização ────────────────────────────────────────────────────────

    def start(self) -> None:
        """Conecta ao MT5 e inicia o loop de trading."""
        logger.info("=" * 60)
        logger.info("  ORACLE PRO — Sistema de Trading Automatizado")
        logger.info("  Símbolos: %s | Timeframe: %s",
                     ", ".join(self._settings.trading.symbols),
                     self._settings.trading.timeframe)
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

                # ── 4. Breakeven nas posições abertas ──────────────────────
                self.risk.apply_breakeven()

                # ── 5. Trailing Stop em TODAS as posições abertas ────────────
                self.risk.apply_trailing_stop()

                # ── 6. Aguardar próximo ciclo ────────────────────────────────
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

            # Executar se sinal válido + filtro de qualidade
            if signal.direction in ("BUY", "SELL"):
                filter_result = self._signal_quality_filter(
                    signal.direction, df_enriched, symbol
                )
                if filter_result == "ALLOW":
                    self._execute_signal(signal, df_enriched, symbol)
                elif filter_result == "REVERSAL":
                    # Mean-reversion scalp: TP mais curto para lucro rápido
                    self._execute_signal(signal, df_enriched, symbol)
                    logger.info(
                        "[%s] %s executado como SCALP contra-tendência (RSI extremo).",
                        symbol, signal.direction,
                    )
                else:
                    logger.info(
                        "[%s] Sinal %s REJEITADO — contra tendência M15 sem reversão RSI.",
                        symbol, signal.direction,
                    )

        except Exception as exc:
            logger.error("[%s] Erro ao processar: %s", symbol, exc)

    # ── Filtro de Qualidade Multi-Timeframe ──────────────────────────────────

    def _signal_quality_filter(
        self, direction: str, df_m1: pd.DataFrame, symbol: str
    ) -> str:
        """
        Filtro leve de confirmação multi-timeframe.

        Só bloqueia sinais CLARAMENTE contra a tendência M15 forte.
        A tendência M15 precisa ser FORTE (EMAs bem separadas + slope)
        para que um bloqueio ocorra. Caso contrário, o sinal passa.

        RSI em extremo moderado (≤35 ou ≥65) já permite contra-tendência
        como scalp de reversão.

        Retorna: "ALLOW" | "REVERSAL" | "BLOCK"
        """
        import MetaTrader5 as mt5_mod

        try:
            if len(df_m1) < 30:
                return "ALLOW"

            # ── 1. Tendência MACRO no M15 ────────────────────────────────
            htf_trend = "NEUTRAL"
            try:
                rates_m15 = mt5_mod.copy_rates_from_pos(
                    symbol, mt5_mod.TIMEFRAME_M15, 0, 100
                )
                if rates_m15 is not None and len(rates_m15) >= 60:
                    df_m15 = pd.DataFrame(rates_m15)
                    close_m15 = df_m15["close"]
                    ema20_m15 = close_m15.ewm(span=20, adjust=False).mean()
                    ema50_m15 = close_m15.ewm(span=50, adjust=False).mean()

                    # Inclinação da EMA20 M15 (últimas 3 velas = 45 min)
                    ema20_slope = ema20_m15.iloc[-1] - ema20_m15.iloc[-3]

                    # Distância relativa entre EMAs (% do preço)
                    ema_gap_pct = abs(ema20_m15.iloc[-1] - ema50_m15.iloc[-1]) / close_m15.iloc[-1]

                    # Só declara tendência se EMAs estiverem BEM separadas (> 0.05%)
                    # Antes era qualquer cruzamento — agora precisa de divergência real
                    if ema_gap_pct > 0.0005 and ema20_m15.iloc[-1] > ema50_m15.iloc[-1] and ema20_slope > 0:
                        htf_trend = "UP"
                    elif ema_gap_pct > 0.0005 and ema20_m15.iloc[-1] < ema50_m15.iloc[-1] and ema20_slope < 0:
                        htf_trend = "DOWN"
                    # EMAs próximas ou slope contra → NEUTRAL (mercado indeciso)
            except Exception:
                pass  # falha ao buscar M15, trata como neutro

            # ── 2. RSI do M1 para detectar extremos ─────────────────────
            rsi_val = None
            if "rsi" in df_m1.columns:
                rsi_val = df_m1["rsi"].iloc[-1]

            # ── 3. Decisão ───────────────────────────────────────────────
            aligned = (
                (direction == "BUY" and htf_trend in ("UP", "NEUTRAL"))
                or (direction == "SELL" and htf_trend in ("DOWN", "NEUTRAL"))
            )

            if aligned:
                logger.debug(
                    "[%s] %s alinhado com M15 (%s) → ALLOW",
                    symbol, direction, htf_trend,
                )
                return "ALLOW"

            # Contra-tendência: permite se RSI estiver em zona de reversão
            # Limiares amplos (35/65) para permitir mais scalps
            if rsi_val is not None:
                if direction == "BUY" and rsi_val <= 35:
                    logger.debug(
                        "[%s] BUY contra M15 (%s) mas RSI=%.1f (oversold) → REVERSAL",
                        symbol, htf_trend, rsi_val,
                    )
                    return "REVERSAL"
                if direction == "SELL" and rsi_val >= 65:
                    logger.debug(
                        "[%s] SELL contra M15 (%s) mas RSI=%.1f (overbought) → REVERSAL",
                        symbol, htf_trend, rsi_val,
                    )
                    return "REVERSAL"

            logger.debug(
                "[%s] %s contra M15 forte (%s), RSI=%.1f → BLOCK",
                symbol, direction, htf_trend, rsi_val or 50,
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
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            return

        price = tick.ask if signal.direction == "BUY" else tick.bid
        atr = df["atr"].iloc[-1] if "atr" in df.columns else 0

        # Escolhe método de SL/TP: ATR se houver ATR, Fibonacci caso contrário
        if atr > 0:
            levels = self.risk.calculate_levels_atr(
                direction=signal.direction,
                current_price=price,
                atr=atr,
                adapted_params=signal.metadata,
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

        result = self.executor.open_position(
            direction=signal.direction,
            volume=levels.position_size,
            sl=levels.stop_loss,
            tp=levels.take_profit,
            comment=f"Oracle_{signal.regime.name}_{signal.direction}",
            symbol=symbol,
        )

        self.orchestrator.on_order(result)

    # ── Aguardar próximo candle ──────────────────────────────────────────────

    def _wait_next_candle(self) -> None:
        """Calcula o tempo até o próximo candle e aguarda."""
        tf_map = {"M1": 60, "M5": 300, "M15": 900, "M30": 1800,
                  "H1": 3600, "H4": 14400, "D1": 86400}
        interval = tf_map.get(self._settings.trading.timeframe, 300)

        now = time.time()
        next_candle = ((now // interval) + 1) * interval
        wait = max(1, next_candle - now + 2)  # +2s de margem

        logger.debug("Aguardando %.0fs até o próximo candle.", wait)
        time.sleep(wait)


# ═══════════════════════════ Train Mode ══════════════════════════════════════

def train_model(settings: Settings) -> None:
    """Modo de treinamento offline do modelo LSTM."""
    logger.info("Iniciando modo de TREINAMENTO ...")

    collector = DataCollector(settings)
    if not collector.connect():
        logger.critical("Falha na conexão.")
        return

    pipeline = DataPipeline(settings)
    brain = AIBrain(settings)

    # Coleta dados históricos (máximo possível)
    df = collector.fetch_ohlcv(bars=10_000)
    if df.empty:
        logger.error("Sem dados para treino.")
        collector.disconnect()
        return

    # Pipeline
    X, y = pipeline.run(df)
    logger.info("Dados de treino: X=%s | y=%s", X.shape, y.shape)

    # Treina
    brain.lstm.build(input_shape=(X.shape[1], X.shape[2]))
    history = brain.lstm.train(X, y)

    # Salva
    brain.lstm.save()
    logger.info("Modelo salvo. Acurácia final: %.4f", history["val_accuracy"][-1])

    collector.disconnect()


# ═══════════════════════════ Entry Point ═════════════════════════════════════

def main() -> None:
    settings = load_settings()
    setup_logging(settings)

    # Flag: --train para modo de treino
    if "--train" in sys.argv:
        train_model(settings)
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
