"""
Oracle Pro — Núcleo de Inteligência Artificial v2.0
Arquitetura CNN-LSTM Híbrida (Conv1D + GRU/LSTM) multi-estratégia.

Melhorias v2.0:
  - CNN-LSTM híbrido: Conv1D extrai padrões locais (candlestick) antes do GRU
    → treinamento 3-5× mais rápido, melhor generalização
  - Transfer Learning: fine-tune por categoria reutilizando pesos globais
  - Mixed Precision (float16) em GPU: até 2× mais rápido com GPU moderna
  - EarlyStopping agressivo + ModelCheckpoint (salva melhor época, não a última)
  - Validação cronológica (sem shuffle) — mais realista para time-series

Estrutura por categoria:
  - Metals  (XAUUSD): EMA 8/21/55, RSI 25/75, BB largas, SL/TP amplos
  - Forex   (EURUSD, GBPUSD, etc.): EMA 5/13/34, RSI 28/72, padrão
  - Crypto  (BTCUSD, ETHUSD): EMA 10/25/60, RSI 20/80, alta volatilidade
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import pandas as pd

from config.config import Settings, SymbolStrategyConfig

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
    """
    Predictor CNN-LSTM Híbrido v2.0.

    Arquitetura: Conv1D (feature extractor) → GRU/LSTM → Dense
    - Conv1D extrai padrões locais (como se fosse reconhecer padrões de candles)
    - GRU modela as dependências temporais (mais leve que LSTM, treinamento ~30% mais rápido)
    - Transfer Learning: fine_tune() congela CNN e treina só as camadas recorrentes/densas
    - Mixed Precision: usa float16 em GPU para dobrar a velocidade
    - EarlyStopping com patience=7 + ModelCheckpoint salva a MELHOR época
    - Validação cronológica (shuffle=False) — realista para time-series financeiras
    """

    def __init__(self, settings: Settings) -> None:
        self._cfg = settings.ai.lstm
        self._model = None
        self._model_cache: Dict[str, object] = {}
        self._setup_gpu()

    def _setup_gpu(self) -> None:
        """Configura GPU e mixed precision se disponível."""
        try:
            import tensorflow as tf
            gpus = tf.config.list_physical_devices('GPU')
            if gpus:
                # Mixed precision: float16 computation, float32 weights
                tf.keras.mixed_precision.set_global_policy('mixed_float16')
                logger.info("GPU detectada (%d dispositivo(s)) — Mixed Precision ativado", len(gpus))
            else:
                logger.info("Sem GPU detectada — treinamento em CPU")
        except Exception as exc:
            logger.debug("GPU setup: %s", exc)

    # ── Construção CNN-LSTM Híbrida ──────────────────────────────────────────

    def build(self, input_shape: tuple[int, int], use_gru: bool = True) -> None:
        """
        Constrói arquitetura CNN-LSTM híbrida.

        Conv1D → MaxPool → GRU (ou LSTM) → Dense

        O Conv1D age como extrator de features locais (detecta padrões de candles),
        reduzindo a sequência antes do GRU — isso acelera muito o treinamento.

        use_gru=True usa GRU (30% mais rápido que LSTM, performance similar).
        """
        from tensorflow.keras import Model
        from tensorflow.keras.layers import (
            Input, Conv1D, MaxPooling1D, BatchNormalization,
            GRU, LSTM, Dense, Dropout, GlobalAveragePooling1D,
        )
        from tensorflow.keras.optimizers import Adam
        import tensorflow as tf

        seq_len, n_features = input_shape
        inp = Input(shape=input_shape, name="input_seq")

        # ── Bloco CNN: extração de padrões locais ────────────────────────────
        x = Conv1D(filters=64, kernel_size=3, activation="relu",
                   padding="same", name="conv1")(inp)
        x = BatchNormalization(name="bn_conv1")(x)
        x = Conv1D(filters=128, kernel_size=3, activation="relu",
                   padding="same", name="conv2")(x)
        x = BatchNormalization(name="bn_conv2")(x)
        x = MaxPooling1D(pool_size=2, name="pool1")(x)   # reduz seq pela metade
        x = Dropout(self._cfg.dropout, name="drop_cnn")(x)

        # ── Bloco Recorrente: dependências temporais ──────────────────────────
        hidden_units = self._cfg.hidden_units
        RecurrentLayer = GRU if use_gru else LSTM
        layer_name = "gru" if use_gru else "lstm"

        for i, units in enumerate(hidden_units):
            return_seq = (i < len(hidden_units) - 1)
            x = RecurrentLayer(
                units, return_sequences=return_seq,
                name=f"{layer_name}_{i}"
            )(x)
            x = BatchNormalization(name=f"bn_{layer_name}_{i}")(x)
            x = Dropout(self._cfg.dropout, name=f"drop_{layer_name}_{i}")(x)

        # ── Camadas densas ───────────────────────────────────────────────────
        x = Dense(32, activation="relu", name="dense_hidden")(x)
        x = Dropout(0.1, name="drop_dense")(x)

        # Output: float32 explícito (necessário com mixed precision)
        out = Dense(1, activation="sigmoid", dtype="float32", name="output")(x)

        model = Model(inputs=inp, outputs=out, name="OraclePro_CNN_GRU_v2")
        model.compile(
            optimizer=Adam(learning_rate=self._cfg.learning_rate),
            loss="binary_crossentropy",
            metrics=["accuracy"],
        )

        self._model = model
        n_params = model.count_params()
        logger.info(
            "Modelo CNN-%s construído | Parâmetros: %s | Input: %s",
            "GRU" if use_gru else "LSTM",
            f"{n_params:,}", input_shape
        )

    # ── Treinamento Principal ─────────────────────────────────────────────────

    def train(
        self,
        X: np.ndarray,
        y: np.ndarray,
        validation_split: float = 0.15,
        checkpoint_path: Optional[str] = None,
    ) -> dict:
        """
        Treina com validação cronológica (sem shuffle).
        EarlyStopping + ModelCheckpoint salva o melhor modelo, não o último.
        Batch size maior para acelerar treinamento em CPU.
        """
        if self._model is None:
            self.build(input_shape=(X.shape[1], X.shape[2]))

        from tensorflow.keras.callbacks import (
            EarlyStopping, ReduceLROnPlateau, ModelCheckpoint,
        )
        import tempfile, os

        # Checkpoint temporário se não especificado
        ckpt_path = checkpoint_path or os.path.join(
            tempfile.gettempdir(), "oracle_best_model.keras"
        )

        callbacks = [
            EarlyStopping(
                monitor="val_accuracy",
                patience=7,                    # mais paciente — evita parar cedo demais
                restore_best_weights=True,
                mode="max",
                verbose=1,
            ),
            ReduceLROnPlateau(
                monitor="val_loss",
                factor=0.5,
                patience=4,
                min_lr=1e-6,
                verbose=1,
            ),
            ModelCheckpoint(
                ckpt_path,
                monitor="val_accuracy",
                save_best_only=True,
                mode="max",
                verbose=0,
            ),
        ]

        # Validação cronológica: últimos 15% dos dados (não aleatório!)
        n_val = int(len(X) * validation_split)
        X_train, X_val = X[:-n_val], X[-n_val:]
        y_train, y_val = y[:-n_val], y[-n_val:]

        logger.info(
            "Iniciando treinamento | Train=%d | Val=%d | Epochs=%d | Batch=%d",
            len(X_train), len(X_val), self._cfg.epochs, self._cfg.batch_size,
        )

        history = self._model.fit(
            X_train, y_train,
            validation_data=(X_val, y_val),
            epochs=self._cfg.epochs,
            batch_size=self._cfg.batch_size,
            callbacks=callbacks,
            shuffle=False,    # NÃO embaralha — respeita ordem cronológica
            verbose=1,
        )

        best_acc = max(history.history.get("val_accuracy", [0]))
        epochs_run = len(history.history["val_accuracy"])
        logger.info(
            "Treinamento finalizado — val_accuracy: %.4f | Épocas: %d/%d",
            best_acc, epochs_run, self._cfg.epochs,
        )
        return history.history

    # ── Fine-Tuning (Transfer Learning) ─────────────────────────────────────

    def fine_tune(
        self,
        X: np.ndarray,
        y: np.ndarray,
        freeze_cnn: bool = True,
        epochs_ft: int = 15,
        lr_ft: float = 0.0002,
    ) -> dict:
        """
        Fine-tune rápido: congela camadas CNN (pesos fundamentais já aprendidos)
        e treina apenas as camadas recorrentes e densas com dados específicos.

        Isso é 5-10× mais rápido que treinar do zero e aproveita o conhecimento
        do modelo global para especializar em forex/metals/crypto.
        """
        if self._model is None:
            raise RuntimeError("Fine-tune requer modelo pré-carregado (use load() primeiro).")

        from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau
        import tensorflow as tf

        # Congelar layers CNN
        if freeze_cnn:
            frozen = 0
            for layer in self._model.layers:
                if "conv" in layer.name or "bn_conv" in layer.name or "pool" in layer.name:
                    layer.trainable = False
                    frozen += 1
                else:
                    layer.trainable = True
            logger.info(
                "Fine-tune: %d camadas CNN congeladas — treinando apenas recorrentes/densas",
                frozen,
            )

        # Re-compilar com LR menor para ajuste fino
        self._model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=lr_ft),
            loss="binary_crossentropy",
            metrics=["accuracy"],
        )

        callbacks = [
            EarlyStopping(monitor="val_accuracy", patience=5, restore_best_weights=True, mode="max"),
            ReduceLROnPlateau(factor=0.5, patience=3, min_lr=1e-7),
        ]

        n_val = max(1, int(len(X) * 0.15))
        X_tr, X_vl = X[:-n_val], X[-n_val:]
        y_tr, y_vl = y[:-n_val], y[-n_val:]

        history = self._model.fit(
            X_tr, y_tr,
            validation_data=(X_vl, y_vl),
            epochs=epochs_ft,
            batch_size=self._cfg.batch_size,
            callbacks=callbacks,
            shuffle=False,
            verbose=1,
        )

        # Descongela para próximos usos
        for layer in self._model.layers:
            layer.trainable = True

        best_acc = max(history.history.get("val_accuracy", [0]))
        logger.info("Fine-tune concluído — val_accuracy: %.4f", best_acc)
        return history.history

    # ── Previsão ─────────────────────────────────────────────────────────────

    def predict(self, X: np.ndarray, model_path: Optional[str] = None) -> tuple[float, float]:
        """
        Retorna (probabilidade_sobe, confiança).
        Se model_path fornecido, usa o modelo específico (com cache).
        Fallback automático para o modelo global.
        """
        if model_path and model_path != self._cfg.model_path:
            specific_model = self._load_cached(model_path)
            if specific_model is not None:
                prob = float(specific_model.predict(X, verbose=0)[0][0])
                confidence = abs(prob - 0.5) * 2
                return prob, confidence
            logger.debug("Modelo específico '%s' não disponível, usando global.", model_path)

        if self._model is None:
            raise RuntimeError("Modelo não treinado / carregado.")
        prob = float(self._model.predict(X, verbose=0)[0][0])
        confidence = abs(prob - 0.5) * 2
        return prob, confidence

    def _load_cached(self, path: str) -> Optional[object]:
        """Carrega modelo do cache ou do disco. Retorna None se não existir."""
        if path in self._model_cache:
            return self._model_cache[path]
        if not Path(path).exists():
            return None
        try:
            from tensorflow.keras.models import load_model
            model = load_model(path)
            self._model_cache[path] = model
            logger.info("Modelo específico carregado: %s", path)
            return model
        except Exception as exc:
            logger.warning("Erro ao carregar modelo '%s': %s", path, exc)
            return None

    # ── Salvar / Carregar ────────────────────────────────────────────────────

    def save(self, path: Optional[str] = None) -> None:
        path = path or self._cfg.model_path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._model.save(path)
        logger.info("Modelo salvo em %s", path)

    def save_as(self, path: str) -> None:
        """Salva o modelo atual num path alternativo."""
        if self._model is None:
            raise RuntimeError("Nenhum modelo para salvar.")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._model.save(path)
        logger.info("Modelo salvo como: %s", path)

    def load(self, path: Optional[str] = None) -> None:
        from tensorflow.keras.models import load_model
        path = path or self._cfg.model_path
        self._model = load_model(path)
        logger.info("Modelo global carregado de %s", path)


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
    Detecta o regime de mercado e ajusta parâmetros dinamicamente.
    Suporta threshold de tendência por símbolo (metals têm tendências mais nítidas).
    """

    def __init__(self, settings: Settings) -> None:
        self._cfg = settings.ai.adaptive
        self._risk_cfg = settings.risk

    def detect_regime(
        self, df: pd.DataFrame,
        symbol_strategy: Optional[SymbolStrategyConfig] = None,
    ) -> MarketRegime:
        """
        Detecta o regime usando EMAs do perfil do símbolo.
        Metals usam EMAs mais lentas (8/21); Forex usa 8/20; Crypto usa 10/25.
        """
        lookback = min(self._cfg.regime_lookback, len(df))
        recent = df.tail(lookback)

        # EMA spans do perfil do símbolo (ou padrão)
        if symbol_strategy and len(symbol_strategy.ema_spans) >= 2:
            span_fast = symbol_strategy.ema_spans[0]
            span_slow = symbol_strategy.ema_spans[1]
            threshold  = symbol_strategy.trend_threshold
        else:
            span_fast, span_slow = 8, 20
            threshold = self._cfg.trend_threshold

        sma_short = recent["close"].ewm(span=span_fast, adjust=False).mean().iloc[-1]
        sma_long  = recent["close"].ewm(span=span_slow, adjust=False).mean().iloc[-1]
        avg_range = recent["close"].std()

        if avg_range == 0:
            return MarketRegime.RANGING

        trend_strength = abs(sma_short - sma_long) / avg_range

        if trend_strength > threshold:
            return (
                MarketRegime.TRENDING_UP
                if sma_short > sma_long
                else MarketRegime.TRENDING_DOWN
            )
        return MarketRegime.RANGING

    def adapt_parameters(
        self, regime: MarketRegime,
        symbol_strategy: Optional[SymbolStrategyConfig] = None,
    ) -> dict:
        """
        Retorna parâmetros ajustados pelo regime + perfil do símbolo.
        Usa os multiplicadores ATR do símbolo se disponíveis.
        """
        # Base: usa multiplicadores do perfil ou do config global
        sl_mult = (
            symbol_strategy.atr_sl_multiplier
            if symbol_strategy else self._risk_cfg.atr_sl_multiplier
        )
        tp_mult = (
            symbol_strategy.atr_tp_multiplier
            if symbol_strategy else self._risk_cfg.atr_tp_multiplier
        )

        base = {
            "atr_sl_mult": sl_mult,
            "atr_tp_mult": tp_mult,
            "trailing_enabled": self._risk_cfg.trailing_stop.enabled,
            "trailing_activation": self._risk_cfg.trailing_stop.activation_pct,
        }

        if regime in (MarketRegime.TRENDING_UP, MarketRegime.TRENDING_DOWN):
            base["atr_tp_mult"] *= 1.2
            base["trailing_enabled"] = True
            base["trailing_activation"] *= 0.8
            logger.debug("Parâmetros adaptados para TENDÊNCIA (SL=%.1f× TP=%.1f×)",
                         base["atr_sl_mult"], base["atr_tp_mult"])
        else:
            base["atr_sl_mult"] *= 1.15  # SL mais largo em ranging (mais ruído)
            base["atr_tp_mult"] *= 0.75
            base["trailing_enabled"] = True
            base["trailing_activation"] *= 1.5  # ativação mais larga em RANGING
            logger.debug("Parâmetros adaptados para LATERALIZAÇÃO (SL=%.1f× TP=%.1f× trailing=wider)",
                         base["atr_sl_mult"], base["atr_tp_mult"])

        return base


# ═══════════════════════════ Orquestrador do Cérebro ═════════════════════════

class AIBrain:
    """Fachada que coordena LSTM, Sentimento e Motor Adaptativo."""

    def __init__(self, settings: Settings) -> None:
        self.lstm = LSTMPredictor(settings)
        self.forex_trial = None
        self.sentiment = SentimentAnalyzer(settings)
        self.adaptive = AdaptiveEngine(settings)
        self._settings = settings

    # ── Análise Técnica por perfil de símbolo ────────────────────────────────

    def _technical_signal(
        self, df: pd.DataFrame,
        symbol_strategy: Optional[SymbolStrategyConfig] = None,
    ) -> tuple[str, float]:
        """
        Estratégia técnica adaptada ao perfil do símbolo:

          Metals (XAUUSD):
            - EMA 8/21/55 (mais lentas — ouro segue tendências mais longas)
            - RSI oversold < 25, overbought > 75
            - BB bloqueio em 92%/8% (volatilidade maior)

          Forex (EURUSD, GBPUSD, etc.):
            - EMA 5/13/34 (padrão M5)
            - RSI oversold < 28, overbought > 72
            - BB bloqueio em 88%/12%

          Crypto (BTCUSD, ETHUSD):
            - EMA 10/25/60 (mais lentas — cripto é muito volátil em M5)
            - RSI oversold < 20, overbought > 80
            - BB bloqueio em 95%/5% (extremos mais amplos)

        Retorna (direção, força) onde força = 0.0 a 1.0.
        """

        if len(df) < 30:
            return "NEUTRAL", 0.0

        # ── Parâmetros do perfil do símbolo ──────────────────────────────────
        if symbol_strategy:
            sp = symbol_strategy
            ema_fast = sp.ema_spans[0] if len(sp.ema_spans) >= 1 else 5
            ema_mid  = sp.ema_spans[1] if len(sp.ema_spans) >= 2 else 13
            ema_slow = sp.ema_spans[2] if len(sp.ema_spans) >= 3 else 34
            bb_len        = sp.bb_period
            stoch_period  = sp.stoch_period
            mom_period    = sp.momentum_period
            net_threshold = sp.signal_net_threshold
            rsi_os_strong = sp.rsi_oversold
            rsi_os_mild   = sp.rsi_mild_oversold
            rsi_ob_strong = sp.rsi_overbought
            rsi_ob_mild   = sp.rsi_mild_overbought
            bb_block_buy_pct  = sp.bb_block_buy_pct
            bb_block_sell_pct = sp.bb_block_sell_pct
            category = sp.category
        else:
            # Padrão (Forex M5)
            ema_fast, ema_mid, ema_slow = 5, 13, 34
            bb_len, stoch_period, mom_period = 20, 8, 8
            net_threshold = 0.08
            rsi_os_strong, rsi_os_mild   = 28, 38
            rsi_ob_strong, rsi_ob_mild   = 72, 62
            bb_block_buy_pct, bb_block_sell_pct = 0.88, 0.12
            category = "forex"

        close = df["close"].values
        high  = df["high"].values
        low   = df["low"].values
        s     = pd.Series(close)

        # ── EMAs adaptadas ao perfil ──────────────────────────────────────────
        ema_f = s.ewm(span=ema_fast, adjust=False).mean().values
        ema_m = s.ewm(span=ema_mid,  adjust=False).mean().values
        ema_s = s.ewm(span=ema_slow, adjust=False).mean().values

        # Crossover rápido/médio (primário) – diferença em %
        cross_fast = (ema_f[-1] - ema_m[-1]) / ema_m[-1] * 100
        # Crossover médio/lento (filtro de tendência) – diferença em %
        cross_slow = (ema_m[-1] - ema_s[-1]) / ema_s[-1] * 100
        # Inclinação da EMA rápida
        ema_slope_delta = min(3, len(ema_f) - 1)
        ema3_slope = ema_f[-1] - ema_f[-1 - ema_slope_delta]

        # ── RSI ───────────────────────────────────────────────────────────────
        rsi = df["rsi"].iloc[-1] if "rsi" in df.columns else 50.0

        # ── MACD ─────────────────────────────────────────────────────────────
        macd      = df["macd"].iloc[-1]      if "macd" in df.columns else 0.0
        macd_prev = df["macd"].iloc[-3]      if "macd" in df.columns and len(df) > 3 else 0.0
        macd_hist = df["macd_hist"].iloc[-1] if "macd_hist" in df.columns else (macd - macd_prev)
        macd_hist_prev = df["macd_hist"].iloc[-2] if "macd_hist" in df.columns and len(df) > 2 else macd_hist

        # ── Bollinger Bands adaptadas ao perfil ───────────────────────────────
        sma_bb    = s.rolling(bb_len).mean().values[-1]
        std_bb    = s.rolling(bb_len).std().values[-1]
        upper_bb  = sma_bb + 2 * std_bb
        lower_bb  = sma_bb - 2 * std_bb
        bb_range  = upper_bb - lower_bb
        bb_pos    = (close[-1] - lower_bb) / bb_range if bb_range > 0 else 0.5

        # Bloqueio BTF: evita entrar em extremos da Bollinger
        bb_block_buy  = bb_pos > bb_block_buy_pct
        bb_block_sell = bb_pos < bb_block_sell_pct

        # ── Stochastic adaptado ao perfil ────────────────────────────────────
        stoch_k_val = 50.0
        try:
            hi_max = pd.Series(high).rolling(stoch_period).max()
            lo_min = pd.Series(low).rolling(stoch_period).min()
            denom  = hi_max - lo_min
            stoch_k_raw = ((s - lo_min) / denom.replace(0, np.nan)) * 100
            stoch_k     = stoch_k_raw.rolling(3).mean()
            stoch_k_val = float(stoch_k.iloc[-1]) if not pd.isna(stoch_k.iloc[-1]) else 50.0
        except Exception:
            stoch_k_val = 50.0

        # ── Momentum adaptado ao perfil ──────────────────────────────────────
        mom = (
            (close[-1] - close[-1 - mom_period]) / close[-1 - mom_period] * 100
            if len(close) > mom_period else 0.0
        )

        # ── Limiar de crossover: Metals e Crypto exigem impulso maior ────────
        # Forex: 0.005% | Metals: 0.008% | Crypto: 0.015%
        cross_impulse = {"metals": 0.008, "crypto": 0.015}.get(category, 0.005)
        cross_filter  = {"metals": 0.003, "crypto": 0.006}.get(category, 0.002)

        # ────────────────────────────────────────────────────────────────────
        # SISTEMA DE VOTOS
        # ────────────────────────────────────────────────────────────────────
        votes_buy  = 0.0
        votes_sell = 0.0

        # ── 1. EMA crossover rápido/médio (peso 0.30) ─────────────────────────
        if cross_fast > cross_impulse and ema3_slope > 0:
            votes_buy  += 0.30
        elif cross_fast > 0:
            votes_buy  += 0.15
        elif cross_fast < -cross_impulse and ema3_slope < 0:
            votes_sell += 0.30
        elif cross_fast < 0:
            votes_sell += 0.15

        # ── 2. EMA médio/lento — filtro de tendência (peso 0.15) ─────────────
        if cross_slow > cross_filter:
            votes_buy  += 0.15
        elif cross_slow < -cross_filter:
            votes_sell += 0.15

        # ── 3. RSI — zonas adaptadas por categoria (peso 0.20) ───────────────
        if rsi < rsi_os_strong:
            votes_buy  += 0.20
        elif rsi < rsi_os_mild:
            votes_buy  += 0.10
        elif rsi > rsi_ob_strong:
            votes_sell += 0.20
        elif rsi > rsi_ob_mild:
            votes_sell += 0.10

        # ── 4. MACD histograma — momentum (peso 0.20) ─────────────────────────
        if macd_hist > 0 and macd_hist > macd_hist_prev:
            votes_buy  += 0.20
        elif macd_hist > 0:
            votes_buy  += 0.08
        elif macd_hist < 0 and macd_hist < macd_hist_prev:
            votes_sell += 0.20
        elif macd_hist < 0:
            votes_sell += 0.08

        # ── 5. Stochastic (peso 0.10) ─────────────────────────────────────────
        stoch_os = 25 if category == "forex" else 20
        stoch_ob = 75 if category == "forex" else 80
        if stoch_k_val < stoch_os:
            votes_buy  += 0.10
        elif stoch_k_val > stoch_ob:
            votes_sell += 0.10

        # ── 6. Momentum (peso 0.05) ───────────────────────────────────────────
        mom_threshold = {"metals": 0.05, "crypto": 0.10}.get(category, 0.03)
        if mom > mom_threshold:
            votes_buy  += 0.05
        elif mom < -mom_threshold:
            votes_sell += 0.05

        # ── 7. Bollinger: voto fraco para posições favoráveis (peso 0.10) ─────
        if bb_pos < 0.20:
            votes_buy  += 0.10
        elif bb_pos > 0.80:
            votes_sell += 0.10

        # ────────────────────────────────────────────────────────────────────
        # DECISÃO FINAL — threshold adaptado por categoria
        # ────────────────────────────────────────────────────────────────────
        net      = votes_buy - votes_sell
        strength = abs(net)

        if net > net_threshold:
            if bb_block_buy:
                logger.debug(
                    "[%s] BUY bloqueado — BB extremo (bb_pos=%.2f > %.2f)",
                    category, bb_pos, bb_block_buy_pct,
                )
                return "NEUTRAL", 0.0
            return "BUY", strength
        elif net < -net_threshold:
            if bb_block_sell:
                logger.debug(
                    "[%s] SELL bloqueado — BB extremo (bb_pos=%.2f < %.2f)",
                    category, bb_pos, bb_block_sell_pct,
                )
                return "NEUTRAL", 0.0
            return "SELL", strength

        return "NEUTRAL", strength

    def generate_signal(
        self,
        df: pd.DataFrame,
        X_latest: np.ndarray,
        headlines: Optional[list[str]] = None,
        symbol: Optional[str] = None,
    ) -> Signal:
        """
        Pipeline multi-estratégia: cada símbolo usa seus próprios parâmetros.
        LSTM → Técnica (perfil do símbolo) → Sentimento → Regime → Sinal final.
        """
        # Obter estratégia específica do símbolo
        symbol_strategy: Optional[SymbolStrategyConfig] = None
        if symbol:
            symbol_strategy = self._settings.get_symbol_strategy(symbol)
            if symbol_strategy:
                logger.debug(
                    "[%s] Usando estratégia: %s (LSTM: %s)",
                    symbol, symbol_strategy.category, symbol_strategy.lstm_model,
                )

        # 1. Previsão LSTM — usa modelo específico se disponível
        lstm_model_path = symbol_strategy.lstm_model if symbol_strategy else None
        gold = self._settings.automatic_gold
        neutral = (gold.xgbDemo and gold.enabled and gold.tradingMode == 'automatic_gold'
                   and symbol in (gold.symbol, self._settings.resolve_broker_symbol(gold.symbol)))
        trial_id = None
        if neutral:
            prob, lstm_confidence = .5, 0.0
        elif self.forex_trial is not None and symbol in self.forex_trial.symbols:
            from modules.forex_trial import HEADS
            prob, lstm_confidence = self.forex_trial.predict(symbol, X_latest)
            trial_id = HEADS[symbol][:12]
        else:
            prob, lstm_confidence = self.lstm.predict(X_latest, model_path=lstm_model_path)

        if not 0 <= prob <= 1:
            raise ValueError("Escore neural inválido")

        # 2. Análise técnica adaptada ao perfil
        tech_direction, tech_strength = self._technical_signal(df, symbol_strategy)

        # 3. Regime de mercado (usa EMAs e threshold do perfil)
        regime = self.adaptive.detect_regime(df, symbol_strategy)

        # 4. Sentimento
        sentiment_score = self.sentiment.analyze(headlines or [])

        # 5. Thresholds: usa os do símbolo se disponíveis, senão global
        if symbol_strategy:
            min_conf      = symbol_strategy.min_confidence
            ranging_conf  = symbol_strategy.ranging_confidence
        else:
            th           = self._settings.ai.signal_thresholds
            min_conf     = th.min_confidence
            ranging_conf = th.ranging_confidence

        th_global = self._settings.ai.signal_thresholds

        # LSTM direction
        adjusted_prob = max(0.0, min(1.0, prob + sentiment_score * 0.1))
        buy_threshold  = 0.5 + th_global.prob_offset
        sell_threshold = 0.5 - th_global.prob_offset

        if adjusted_prob > buy_threshold:
            lstm_dir = "BUY"
        elif adjusted_prob < sell_threshold:
            lstm_dir = "SELL"
        else:
            lstm_dir = "NEUTRAL"

        # ── Lógica de combinação ──────────────────────────────────────────────
        # A) LSTM + Técnica concordam → sinal forte
        # B) LSTM confiante sozinho (técnica neutra ou a favor)
        # C) Técnica forte, LSTM indeciso → usa técnica com desconto
        # D) Conflito ou ambos neutros → NEUTRAL

        if lstm_dir == tech_direction and lstm_dir != "NEUTRAL":
            direction = lstm_dir
            confidence = min(1.0, lstm_confidence + tech_strength * 0.5)
        elif lstm_dir != "NEUTRAL" and lstm_confidence >= min_conf:
            if tech_direction == "NEUTRAL":
                direction = lstm_dir
                confidence = lstm_confidence
            elif tech_direction != lstm_dir:
                direction = "NEUTRAL"
                confidence = 0.0
            else:
                direction = lstm_dir
                confidence = lstm_confidence
        elif tech_direction != "NEUTRAL" and tech_strength >= 0.15:
            # Fix: se LSTM aponta direção OPOSTA, exigir técnica muito forte
            lstm_opposes = (
                (adjusted_prob < sell_threshold and tech_direction == "BUY")
                or (adjusted_prob > buy_threshold and tech_direction == "SELL")
            )
            if lstm_opposes and tech_strength < 0.50:
                direction = "NEUTRAL"
                confidence = 0.0
                logger.info("Voto oposto após sentimento (escore=%.2f) bloqueia %s técnico (força=%.2f < 0.50)",
                            adjusted_prob, tech_direction, tech_strength)
            else:
                direction = tech_direction
                confidence = tech_strength * 0.8
        elif tech_direction != "NEUTRAL" and tech_strength >= 0.08:
            if regime in (MarketRegime.TRENDING_UP, MarketRegime.TRENDING_DOWN):
                direction = tech_direction
                confidence = tech_strength * 0.65
            else:
                direction = "NEUTRAL"
                confidence = 0.0
        else:
            direction = "NEUTRAL"
            confidence = 0.0

        # Filtro RANGING: exige confiança maior em lateralização
        if regime == MarketRegime.RANGING and confidence < ranging_conf:
            if tech_strength >= 0.25 and direction != "NEUTRAL":
                confidence = max(confidence, ranging_conf)
            else:
                direction = "NEUTRAL"

        # Filtro final de confiança mínima
        if direction != "NEUTRAL" and confidence < min_conf:
            direction = "NEUTRAL"

        network_vote = "BUY" if prob > buy_threshold else "SELL" if prob < sell_threshold else "NEUTRAL"
        combined_strength = abs(adjusted_prob - 0.5) * 2 * 0.4 + tech_strength * 0.6

        signal = Signal(
            direction=direction,
            strength=combined_strength,
            regime=regime,
            sentiment_score=sentiment_score,
            confidence=confidence,
            metadata=dict(self.adaptive.adapt_parameters(regime, symbol_strategy),
                          network_vote=network_vote, network_score=float(prob),
                          technical_vote=tech_direction, technical_strength=float(tech_strength)),
        )

        logger.info(
            "[%s|%s] Sinal: %s | Rede: %s (escore %.4f) | Técnica: %s (%.2f) | Regime: %s | Força combinada: %.2f%s",
            symbol or "?",
            symbol_strategy.category if symbol_strategy else "default",
            signal.direction, "desativada (XGBoost)" if neutral else network_vote, prob,
            tech_direction, tech_strength,
            signal.regime.name, signal.confidence, f" | Candidato Forex {trial_id}" if trial_id else "",
        )
        if trial_id:
            signal.metadata['forex_candidate'] = trial_id
        return signal
