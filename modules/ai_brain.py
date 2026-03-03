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

        # Inclinação da média móvel curta vs. longa
        sma_short = recent["close"].rolling(10).mean().iloc[-1]
        sma_long = recent["close"].rolling(30).mean().iloc[-1]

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
            base["atr_tp_mult"] *= 1.4   # TP mais largo em tendência
            base["trailing_enabled"] = True
            base["trailing_activation"] *= 0.8  # ativa antes
            logger.debug("Parâmetros adaptados para TENDÊNCIA")
        else:
            base["atr_sl_mult"] *= 0.8   # SL apertado em range
            base["atr_tp_mult"] *= 0.7   # TP curto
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

    def generate_signal(
        self,
        df: pd.DataFrame,
        X_latest: np.ndarray,
        headlines: Optional[list[str]] = None,
    ) -> Signal:
        """
        Pipeline completa: LSTM → Sentimento → Regime → Sinal final.
        """
        # 1. Previsão da LSTM
        prob, confidence = self.lstm.predict(X_latest)

        # 2. Regime de mercado
        regime = self.adaptive.detect_regime(df)

        # 3. Sentimento (se headlines disponíveis)
        sentiment_score = self.sentiment.analyze(headlines or [])

        # 4. Compor sinal — usando thresholds da config
        adjusted_prob = prob + (sentiment_score * 0.1)  # sentimento influencia levemente
        adjusted_prob = max(0.0, min(1.0, adjusted_prob))

        th = self._settings.ai.signal_thresholds
        buy_threshold = 0.5 + th.prob_offset
        sell_threshold = 0.5 - th.prob_offset

        if adjusted_prob > buy_threshold and confidence > th.min_confidence:
            direction = "BUY"
        elif adjusted_prob < sell_threshold and confidence > th.min_confidence:
            direction = "SELL"
        else:
            direction = "NEUTRAL"

        # Em lateralização, exigir confiança maior
        if regime == MarketRegime.RANGING and confidence < th.ranging_confidence:
            direction = "NEUTRAL"

        signal = Signal(
            direction=direction,
            strength=abs(adjusted_prob - 0.5) * 2,
            regime=regime,
            sentiment_score=sentiment_score,
            confidence=confidence,
            metadata=self.adaptive.adapt_parameters(regime),
        )

        logger.info(
            "Sinal gerado: %s | Força: %.2f | Regime: %s | Confiança: %.2f",
            signal.direction, signal.strength, signal.regime.name, signal.confidence,
        )
        return signal
