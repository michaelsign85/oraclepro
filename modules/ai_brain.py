"""
Oracle Pro — Núcleo de Inteligência Artificial
Modelo LSTM (TensorFlow/Keras), Análise de Sentimento (Anthropic/OpenAI)
e Algoritmo Adaptativo de detecção de regime.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from config.config import Settings

logger = logging.getLogger("oracle_pro.ai_brain")


# ═══════════════════════════ Market Regime ════════════════════════════════════

class MarketRegime(Enum):
    TRENDING_UP = auto()
    TRENDING_DOWN = auto()
    RANGING = auto()


@dataclass
class Signal:
    """Sinal gerado pelo Núcleo de IA."""
    direction: str          # "BUY" | "SELL" | "NEUTRAL"
    strength: float         # 0.0 – 1.0
    regime: MarketRegime
    sentiment_score: float  # -1.0 (negativo) a 1.0 (positivo)
    confidence: float       # 0.0 – 1.0
    metadata: dict


# ═══════════════════════════ LSTM Model ══════════════════════════════════════

class LSTMPredictor:
    """Construção, treino e inferência do modelo LSTM."""

    def __init__(self, settings: Settings) -> None:
        self._cfg = settings.ai.lstm
        self._model = None

    # ── Construção ───────────────────────────────────────────────────────────

    def build(self, input_shape: tuple[int, int]) -> None:
        """Cria a arquitetura LSTM com Batch Normalization."""
        # Import tardio para evitar carregamento pesado no boot
        from tensorflow.keras import Sequential
        from tensorflow.keras.layers import (
            LSTM, BatchNormalization, Dense, Dropout, Input,
        )
        from tensorflow.keras.optimizers import Adam

        model = Sequential(name="OraclePro_LSTM")
        model.add(Input(shape=input_shape))

        for i, units in enumerate(self._cfg.hidden_units):
            return_seq = i < len(self._cfg.hidden_units) - 1
            model.add(LSTM(units, return_sequences=return_seq, name=f"lstm_{i}"))
            model.add(BatchNormalization(name=f"bn_{i}"))
            model.add(Dropout(self._cfg.dropout, name=f"drop_{i}"))

        model.add(Dense(32, activation="relu", name="dense_hidden"))
        model.add(Dense(1, activation="sigmoid", name="output"))

        model.compile(
            optimizer=Adam(learning_rate=self._cfg.learning_rate),
            loss="binary_crossentropy",
            metrics=["accuracy"],
        )

        self._model = model
        logger.info("Modelo LSTM construído: %s", model.summary(print_fn=lambda x: x))

    # ── Treinamento ──────────────────────────────────────────────────────────

    def train(self, X: np.ndarray, y: np.ndarray, validation_split: float = 0.15) -> dict:
        """Treina o modelo e retorna o histórico."""
        if self._model is None:
            self.build(input_shape=(X.shape[1], X.shape[2]))

        from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau

        callbacks = [
            EarlyStopping(patience=5, restore_best_weights=True),
            ReduceLROnPlateau(factor=0.5, patience=3, min_lr=1e-6),
        ]

        history = self._model.fit(
            X, y,
            epochs=self._cfg.epochs,
            batch_size=self._cfg.batch_size,
            validation_split=validation_split,
            callbacks=callbacks,
            verbose=1,
        )
        logger.info("Treinamento finalizado — val_accuracy: %.4f",
                     history.history["val_accuracy"][-1])
        return history.history

    # ── Previsão ─────────────────────────────────────────────────────────────

    def predict(self, X: np.ndarray) -> tuple[float, float]:
        """
        Retorna (probabilidade_sobe, confiança).
        probabilidade > 0.5 → tendência de alta; < 0.5 → baixa.
        """
        if self._model is None:
            raise RuntimeError("Modelo não treinado / carregado.")
        prob = float(self._model.predict(X, verbose=0)[0][0])
        confidence = abs(prob - 0.5) * 2  # 0 = incerto, 1 = máxima confiança
        return prob, confidence

    # ── Salvar / Carregar ────────────────────────────────────────────────────

    def save(self, path: Optional[str] = None) -> None:
        path = path or self._cfg.model_path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._model.save(path)
        logger.info("Modelo salvo em %s", path)

    def load(self, path: Optional[str] = None) -> None:
        from tensorflow.keras.models import load_model
        path = path or self._cfg.model_path
        self._model = load_model(path)
        logger.info("Modelo carregado de %s", path)


# ═══════════════════════════ Análise de Sentimento ═══════════════════════════

class SentimentAnalyzer:
    """
    Consome headlines / notícias e retorna um score de sentimento
    usando a API da Anthropic ou OpenAI.
    """

    def __init__(self, settings: Settings) -> None:
        self._cfg = settings.ai.sentiment
        self._client = None

    def _get_client(self):
        """Inicialização preguiçosa do client de IA."""
        if self._client is not None:
            return self._client

        api_key = os.getenv(self._cfg.api_key_env)
        if not api_key:
            raise EnvironmentError(
                f"Variável de ambiente '{self._cfg.api_key_env}' não definida."
            )

        if self._cfg.provider == "anthropic":
            import anthropic
            self._client = anthropic.Anthropic(api_key=api_key)
        elif self._cfg.provider == "openai":
            import openai
            self._client = openai.OpenAI(api_key=api_key)
        else:
            raise ValueError(f"Provider de sentimento desconhecido: {self._cfg.provider}")

        return self._client

    def analyze(self, headlines: list[str]) -> float:
        """
        Recebe lista de headlines e retorna score [-1.0, 1.0].
        -1 = fortemente negativo  |  0 = neutro  |  +1 = fortemente positivo
        """
        if not self._cfg.enabled or not headlines:
            return 0.0

        text = "\n".join(f"- {h}" for h in headlines[:20])  # limita custo
        prompt = (
            "Você é um analista de mercado financeiro. Analise as seguintes manchetes "
            "e retorne APENAS um número decimal entre -1.0 e 1.0 representando o "
            "sentimento geral do mercado (negativo = bearish, positivo = bullish).\n\n"
            f"{text}\n\nScore:"
        )

        try:
            score = self._call_llm(prompt)
            clamped = max(-1.0, min(1.0, float(score)))
            logger.info("Sentimento analisado: %.2f (%d headlines)", clamped, len(headlines))
            return clamped
        except Exception as exc:
            logger.error("Erro na análise de sentimento: %s", exc)
            return 0.0

    def _call_llm(self, prompt: str) -> str:
        client = self._get_client()

        if self._cfg.provider == "anthropic":
            response = client.messages.create(
                model=self._cfg.model,
                max_tokens=self._cfg.max_tokens,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.content[0].text.strip()

        # OpenAI
        response = client.chat.completions.create(
            model=self._cfg.model,
            max_tokens=self._cfg.max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content.strip()


# ═══════════════════════════ Algoritmo Adaptativo ════════════════════════════

class AdaptiveEngine:
    """
    Detecta o regime de mercado (tendência vs. lateralização) e ajusta
    dinamicamente os parâmetros da estratégia.
    """

    def __init__(self, settings: Settings) -> None:
        self._cfg = settings.ai.adaptive
        self._risk_cfg = settings.risk

    def detect_regime(self, df: pd.DataFrame) -> MarketRegime:
        """
        Usa ADX simplificado (via ATR + direção) para classificar o regime.
        """
        lookback = min(self._cfg.regime_lookback, len(df))
        recent = df.tail(lookback)

        # EMA rápida vs lenta (mais responsiva que SMA em M1)
        sma_short = recent["close"].ewm(span=8, adjust=False).mean().iloc[-1]
        sma_long  = recent["close"].ewm(span=20, adjust=False).mean().iloc[-1]

        atr = recent["atr"].iloc[-1] if "atr" in recent.columns else 0
        avg_range = recent["close"].std()

        # Coeficiente de variação normalizado pelo ATR
        if avg_range == 0:
            return MarketRegime.RANGING

        trend_strength = abs(sma_short - sma_long) / avg_range

        if trend_strength > self._cfg.trend_threshold:
            return (
                MarketRegime.TRENDING_UP
                if sma_short > sma_long
                else MarketRegime.TRENDING_DOWN
            )
        return MarketRegime.RANGING

    def adapt_parameters(self, regime: MarketRegime) -> dict:
        """
        Retorna parâmetros ajustados conforme o regime detectado.
        Em tendência: TP e trailing mais agressivos.
        Em lateralização: SL mais apertado, TP curto, sem trailing.
        """
        base = {
            "atr_sl_mult": self._risk_cfg.atr_sl_multiplier,
            "atr_tp_mult": self._risk_cfg.atr_tp_multiplier,
            "trailing_enabled": self._risk_cfg.trailing_stop.enabled,
            "trailing_activation": self._risk_cfg.trailing_stop.activation_pct,
        }

        if regime in (MarketRegime.TRENDING_UP, MarketRegime.TRENDING_DOWN):
            base["atr_tp_mult"] *= 1.2   # TP mais largo em tendência (ajustado de 1.4 para 1.2)
            base["trailing_enabled"] = True
            base["trailing_activation"] *= 0.8  # ativa antes
            logger.debug("Parâmetros adaptados para TENDÊNCIA")
        else:
            base["atr_sl_mult"] *= 0.9   # SL levemente apertado em range (era 0.8, ruído M1 muito alto)
            base["atr_tp_mult"] *= 0.75  # TP curto em range
            base["trailing_enabled"] = False
            logger.debug("Parâmetros adaptados para LATERALIZAÇÃO")

        return base


# ═══════════════════════════ Orquestrador do Cérebro ═════════════════════════

class AIBrain:
    """Fachada que coordena LSTM, Sentimento e Motor Adaptativo."""

    def __init__(self, settings: Settings) -> None:
        self.lstm = LSTMPredictor(settings)
        self.sentiment = SentimentAnalyzer(settings)
        self.adaptive = AdaptiveEngine(settings)
        self._settings = settings

    # ── Análise Técnica complementar ao LSTM ─────────────────────────────────

    def _technical_signal(self, df: pd.DataFrame) -> tuple[str, float]:
        """
        Estratégia de SCALPING M5 — Indicadores calibrados para M5.

        Indicadores usados:
          - EMA 5 / 13   → crossover rápido (principal sinal direcional)
          - EMA 13 / 34  → tendência de curto prazo (filtro)
          - RSI(10)      → sobrecompra/sobrevenda
          - MACD(8,21,5) → momentum de curto prazo
          - BB(20,2)     → posição no canal de preço
          - Stochastic(8,3) → confirmação de reversão/continuação
          - Momentum(8)  → velocidade do preço

        REGRA CRÍTICA Bollinger:
          - BB superior (>85%) BLOQUEIA BUY (retorna NEUTRAL imediatamente)
          - BB inferior (<15%) BLOQUEIA SELL
          Isso evita comprar no topo e vender no fundo do canal.

        Retorna (direção, força) onde força = 0.0 a 1.0.
        """

        if len(df) < 30:
            return "NEUTRAL", 0.0

        close = df["close"].values
        high  = df["high"].values
        low   = df["low"].values
        s     = pd.Series(close)

        # ── EMAs para scalping M5 ─────────────────────────────────────────────
        ema5  = s.ewm(span=5,  adjust=False).mean().values
        ema13 = s.ewm(span=13, adjust=False).mean().values
        ema34 = s.ewm(span=34, adjust=False).mean().values

        # Crossover 5/13 (primário) – diferença em %
        cross_fast = (ema5[-1] - ema13[-1]) / ema13[-1] * 100
        # Crossover 13/34 (filtro de tendência) – diferença em %
        cross_slow = (ema13[-1] - ema34[-1]) / ema34[-1] * 100
        # EMA 5 inclinação — está subindo ou caindo?
        ema3_slope = ema5[-1] - ema5[-3]  # delta de 3 candles

        # ── RSI rápido (7 períodos) ───────────────────────────────────────────
        rsi = df["rsi"].iloc[-1] if "rsi" in df.columns else 50.0

        # ── MACD rápido (5/13/4) ─────────────────────────────────────────────
        macd      = df["macd"].iloc[-1]      if "macd" in df.columns else 0.0
        macd_prev = df["macd"].iloc[-3]      if "macd" in df.columns and len(df) > 3 else 0.0
        macd_hist = df["macd_hist"].iloc[-1] if "macd_hist" in df.columns else (macd - macd_prev)
        macd_hist_prev = df["macd_hist"].iloc[-2] if "macd_hist" in df.columns and len(df) > 2 else macd_hist

        # ── Bollinger Bands (20 períodos, 2σ) — M5 BAND ──────────────────────
        bb_len    = 20
        sma_bb    = s.rolling(bb_len).mean().values[-1]
        std_bb    = s.rolling(bb_len).std().values[-1]
        upper_bb  = sma_bb + 2 * std_bb
        lower_bb  = sma_bb - 2 * std_bb
        bb_range  = upper_bb - lower_bb
        bb_pos    = (close[-1] - lower_bb) / bb_range if bb_range > 0 else 0.5

        # ────────────────────────────────────────────────────────────────────
        # BLOQUEIO IMEDIATO: Bollinger extrema → proibir entrada na direção errada
        # Isso corrige o bug onde o bot comprava na banda superior
        # ────────────────────────────────────────────────────────────────────
        bb_block_buy  = bb_pos > 0.88   # preço muito perto da banda superior
        bb_block_sell = bb_pos < 0.12   # preço muito perto da banda inferior

        # ── Stochastic (8,3) para M5 ─────────────────────────────────────────
        stoch_k_val = 50.0
        try:
            hi_max = pd.Series(high).rolling(8).max()
            lo_min = pd.Series(low).rolling(8).min()
            denom  = hi_max - lo_min
            stoch_k_raw = ((s - lo_min) / denom.replace(0, np.nan)) * 100
            stoch_k     = stoch_k_raw.rolling(3).mean()  # suavização
            stoch_k_val = float(stoch_k.iloc[-1]) if not pd.isna(stoch_k.iloc[-1]) else 50.0
        except Exception:
            stoch_k_val = 50.0

        # ── Momentum (velocidade do preço, 8 candles M5 ≈ 40 min) ─────────────
        mom = (close[-1] - close[-9]) / close[-9] * 100 if len(close) >= 9 else 0.0

        # ────────────────────────────────────────────────────────────────────
        # SISTEMA DE VOTOS — SCALPING M1
        # Pesos ajustados para sinais mais frequentes e rápidos
        # ────────────────────────────────────────────────────────────────────
        votes_buy  = 0.0
        votes_sell = 0.0

        # ── 1. EMA 5/13 crossover primário (peso 0.30) ────────────────────────
        if cross_fast > 0.005 and ema3_slope > 0:        # EMA5 acima e subindo
            votes_buy  += 0.30
        elif cross_fast > 0:                              # EMA5 acima mas sem impulso
            votes_buy  += 0.15
        elif cross_fast < -0.005 and ema3_slope < 0:     # EMA5 abaixo e caindo
            votes_sell += 0.30
        elif cross_fast < 0:
            votes_sell += 0.15

        # ── 2. EMA 13/34 filtro de tendência (peso 0.15) ──────────────────────
        if cross_slow > 0.002:
            votes_buy  += 0.15
        elif cross_slow < -0.002:
            votes_sell += 0.15

        # ── 3. RSI(7) — zonas rápidas (peso 0.20) ────────────────────────────
        if rsi < 28:                    # fortemente oversold
            votes_buy  += 0.20
        elif rsi < 38:
            votes_buy  += 0.10
        elif rsi > 72:                  # fortemente overbought
            votes_sell += 0.20
        elif rsi > 62:
            votes_sell += 0.10

        # ── 4. MACD histograma — reversão de momentum (peso 0.20) ────────────
        # CRUZAMENTO DO HISTOGRAMA = sinal mais precoce em M1
        if macd_hist > 0 and macd_hist > macd_hist_prev:
            votes_buy  += 0.20          # histograma positivo crescendo
        elif macd_hist > 0:
            votes_buy  += 0.08
        elif macd_hist < 0 and macd_hist < macd_hist_prev:
            votes_sell += 0.20          # histograma negativo caindo
        elif macd_hist < 0:
            votes_sell += 0.08

        # ── 5. Stochastic (5,3) (peso 0.10) ─────────────────────────────────
        if stoch_k_val < 25:
            votes_buy  += 0.10
        elif stoch_k_val > 75:
            votes_sell += 0.10

        # ── 6. Momentum do preço (peso 0.05) ─────────────────────────────────
        if mom > 0.03:
            votes_buy  += 0.05
        elif mom < -0.03:
            votes_sell += 0.05

        # ── Bollinger: voto FRACO para posições favoráveis (peso 0.10) ───────
        # NOTA: a Bollinger aqui APENAS vota levemente — o BLOQUEIO já é feito acima
        if bb_pos < 0.20:
            votes_buy  += 0.10          # perto da banda inferior = potencial de alta
        elif bb_pos > 0.80:
            votes_sell += 0.10          # perto da banda superior = potencial de queda

        # ────────────────────────────────────────────────────────────────────
        # DECISÃO FINAL
        # Limiares calibrados: net > 0.08 em vez de 0.12 para mais sinais
        # ────────────────────────────────────────────────────────────────────
        net      = votes_buy - votes_sell
        strength = abs(net)

        if net > 0.08:
            # BLOQUEIO: não comprar se preço já está na banda superior
            if bb_block_buy:
                logger.debug(
                    "SCALP BUY bloqueado — preço grudado na BB superior (bb_pos=%.2f)", bb_pos
                )
                return "NEUTRAL", 0.0
            return "BUY", strength
        elif net < -0.08:
            # BLOQUEIO: não vender se preço já está na banda inferior
            if bb_block_sell:
                logger.debug(
                    "SCALP SELL bloqueado — preço grudado na BB inferior (bb_pos=%.2f)", bb_pos
                )
                return "NEUTRAL", 0.0
            return "SELL", strength

        return "NEUTRAL", strength

    def generate_signal(
        self,
        df: pd.DataFrame,
        X_latest: np.ndarray,
        headlines: Optional[list[str]] = None,
    ) -> Signal:
        """
        Pipeline completa: LSTM → Técnica → Sentimento → Regime → Sinal final.
        Sistema HÍBRIDO: LSTM + indicadores técnicos se complementam.
        """
        # 1. Previsão da LSTM
        prob, lstm_confidence = self.lstm.predict(X_latest)

        # 2. Análise técnica
        tech_direction, tech_strength = self._technical_signal(df)

        # 3. Regime de mercado
        regime = self.adaptive.detect_regime(df)

        # 4. Sentimento (se headlines disponíveis)
        sentiment_score = self.sentiment.analyze(headlines or [])

        # 5. Combinar LSTM + Técnica (peso: 40% LSTM, 50% técnica, 10% sentimento)
        adjusted_prob = prob + (sentiment_score * 0.1)
        adjusted_prob = max(0.0, min(1.0, adjusted_prob))

        th = self._settings.ai.signal_thresholds
        buy_threshold = 0.5 + th.prob_offset
        sell_threshold = 0.5 - th.prob_offset

        # LSTM signal
        if adjusted_prob > buy_threshold:
            lstm_dir = "BUY"
        elif adjusted_prob < sell_threshold:
            lstm_dir = "SELL"
        else:
            lstm_dir = "NEUTRAL"

        # Lógica de combinação:
        # A) LSTM concorda com técnica → sinal forte (confiança alta)
        # B) LSTM é NEUTRAL mas técnica é forte → usa técnica (confiança média)
        # C) LSTM e técnica discordam → NEUTRAL (conflito)
        # D) Ambos NEUTRAL → NEUTRAL

        if lstm_dir == tech_direction and lstm_dir != "NEUTRAL":
            # A) Concordância total — sinal forte
            direction = lstm_dir
            confidence = min(1.0, lstm_confidence + tech_strength * 0.5)
        elif lstm_dir != "NEUTRAL" and lstm_confidence >= th.min_confidence:
            # LSTM tem confiança suficiente sozinho
            if tech_direction == "NEUTRAL":
                direction = lstm_dir
                confidence = lstm_confidence
            elif tech_direction != lstm_dir:
                # Conflito — ser conservador
                direction = "NEUTRAL"
                confidence = 0.0
            else:
                direction = lstm_dir
                confidence = lstm_confidence
        elif tech_direction != "NEUTRAL" and tech_strength >= 0.15:
            # B) Técnica forte, LSTM indeciso — usa técnica
            direction = tech_direction
            confidence = tech_strength * 0.8  # desconto por falta de LSTM
        elif tech_direction != "NEUTRAL" and tech_strength >= 0.08:
            # Técnica moderada — só em tendência confirmada
            if regime in (MarketRegime.TRENDING_UP, MarketRegime.TRENDING_DOWN):
                direction = tech_direction
                confidence = tech_strength * 0.65
            else:
                direction = "NEUTRAL"
                confidence = 0.0
        else:
            # D) Sem sinal claro
            direction = "NEUTRAL"
            confidence = 0.0

        # Em lateralização (RANGING), exige confiança um pouco maior
        # mas sem bloquear completamente — apenas eleva o bar
        if regime == MarketRegime.RANGING and confidence < th.ranging_confidence:
            # Se técnica é forte mesmo em ranging, ainda permite (evita neutralidade excessiva)
            if tech_strength >= 0.25 and direction != "NEUTRAL":
                confidence = max(confidence, th.ranging_confidence)  # eleva ao mínimo
            else:
                direction = "NEUTRAL"

        # ── Filtro FINAL de confiança mínima ──────────────────────────
        # Nenhum sinal com confiança abaixo do threshold passa
        if direction != "NEUTRAL" and confidence < th.min_confidence:
            direction = "NEUTRAL"

        # Força combinada
        combined_strength = abs(adjusted_prob - 0.5) * 2 * 0.4 + tech_strength * 0.6

        signal = Signal(
            direction=direction,
            strength=combined_strength,
            regime=regime,
            sentiment_score=sentiment_score,
            confidence=confidence,
            metadata=self.adaptive.adapt_parameters(regime),
        )

        logger.info(
            "Sinal: %s | LSTM: %.2f (%.2f) | Técnica: %s (%.2f) | Regime: %s | Conf: %.2f",
            signal.direction, prob, lstm_confidence,
            tech_direction, tech_strength,
            signal.regime.name, signal.confidence,
        )
        return signal
