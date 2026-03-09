"""
Oracle Pro — Módulo de Coleta e Pré-processamento de Dados
Conexão com MetaTrader 5, extração de candles / ticks e pipeline de limpeza.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Optional

import MetaTrader5 as mt5
import numpy as np
import pandas as pd

from config.config import Settings

logger = logging.getLogger("oracle_pro.data_collector")


# ═══════════════════════════ Timeframe mapping ═══════════════════════════════

_TF_MAP = {
    "M1": mt5.TIMEFRAME_M1,
    "M5": mt5.TIMEFRAME_M5,
    "M15": mt5.TIMEFRAME_M15,
    "M30": mt5.TIMEFRAME_M30,
    "H1": mt5.TIMEFRAME_H1,
    "H4": mt5.TIMEFRAME_H4,
    "D1": mt5.TIMEFRAME_D1,
    "W1": mt5.TIMEFRAME_W1,
    "MN1": mt5.TIMEFRAME_MN1,
}


# ═══════════════════════════ Data Collector ═══════════════════════════════════

class DataCollector:
    """Responsável por toda comunicação de dados com o terminal MT5."""

    def __init__(self, settings: Settings) -> None:
        self._cfg = settings
        self._connected = False

    # ── Conexão ──────────────────────────────────────────────────────────────

    def connect(self) -> bool:
        """Inicializa o terminal MT5 e autentica na conta."""
        if not mt5.initialize(
            path=self._cfg.mt5.path,
            login=self._cfg.mt5.account,
            password=self._cfg.mt5.password,
            server=self._cfg.mt5.server,
            timeout=self._cfg.mt5.timeout_ms,
        ):
            logger.error("Falha ao inicializar MT5: %s", mt5.last_error())
            return False

        account_info = mt5.account_info()
        if account_info is None:
            logger.error("Falha ao obter info da conta: %s", mt5.last_error())
            return False

        logger.info(
            "Conectado — Conta: %s | Servidor: %s | Saldo: %.2f",
            account_info.login,
            account_info.server,
            account_info.balance,
        )
        self._connected = True
        return True

    def disconnect(self) -> None:
        mt5.shutdown()
        self._connected = False
        logger.info("Desconectado do MT5.")

    @property
    def is_connected(self) -> bool:
        return self._connected

    # ── Dados Históricos (OHLCV) ─────────────────────────────────────────────

    def fetch_ohlcv(
        self,
        symbol: Optional[str] = None,
        timeframe: Optional[str] = None,
        bars: int = 1000,
        date_from: Optional[datetime] = None,
    ) -> pd.DataFrame:
        """
        Retorna DataFrame com colunas:
        time, open, high, low, close, volume, tick_volume
        """
        symbol = symbol or self._cfg.trading.symbol
        tf_key = timeframe or self._cfg.trading.timeframe
        tf = _TF_MAP.get(tf_key)
        if tf is None:
            raise ValueError(f"Timeframe inválido: {tf_key}")

        if date_from is None:
            rates = mt5.copy_rates_from_pos(symbol, tf, 0, bars)
        else:
            rates = mt5.copy_rates_from(symbol, tf, date_from, bars)

        if rates is None or len(rates) == 0:
            logger.warning("Nenhum dado retornado para %s %s", symbol, tf_key)
            return pd.DataFrame()

        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        df.set_index("time", inplace=True)
        df.rename(columns={"real_volume": "volume"}, inplace=True, errors="ignore")

        logger.debug("Coletados %d candles de %s (%s)", len(df), symbol, tf_key)
        return df

    # ── Ticks em Tempo Real ──────────────────────────────────────────────────

    def fetch_ticks(
        self,
        symbol: Optional[str] = None,
        count: int = 500,
        date_from: Optional[datetime] = None,
    ) -> pd.DataFrame:
        """Retorna os últimos *count* ticks do símbolo."""
        symbol = symbol or self._cfg.trading.symbol
        date_from = date_from or (datetime.utcnow() - timedelta(minutes=5))

        ticks = mt5.copy_ticks_from(symbol, date_from, count, mt5.COPY_TICKS_ALL)
        if ticks is None or len(ticks) == 0:
            logger.warning("Nenhum tick retornado para %s", symbol)
            return pd.DataFrame()

        df = pd.DataFrame(ticks)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        df.set_index("time", inplace=True)
        return df

    # ── Informações do Símbolo ───────────────────────────────────────────────

    def symbol_info(self, symbol: Optional[str] = None) -> Optional[mt5.SymbolInfo]:
        symbol = symbol or self._cfg.trading.symbol
        info = mt5.symbol_info(symbol)
        if info is None:
            logger.warning("Símbolo %s não encontrado.", symbol)
        return info


# ═══════════════════════════ Pipeline de Pré-processamento ═══════════════════

class DataPipeline:
    """Limpeza, enriquecimento e normalização dos dados para a IA."""

    def __init__(self, settings: Settings) -> None:
        self._cfg = settings.ai.adaptive
        self._features = list(settings.ai.lstm.features)
        self._seq_length = settings.ai.lstm.sequence_length
        self._scaler_params: Optional[dict] = None  # min / max por feature

    # ── Limpeza ──────────────────────────────────────────────────────────────

    @staticmethod
    def clean(df: pd.DataFrame) -> pd.DataFrame:
        """Remove NaN, duplicatas e garante ordem cronológica."""
        df = df.copy()
        df.sort_index(inplace=True)
        df.drop_duplicates(inplace=True)
        df.ffill(inplace=True)
        df.dropna(inplace=True)
        return df

    # ── Indicadores Técnicos ─────────────────────────────────────────────────

    def add_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Adiciona ATR, RSI e MACD ao DataFrame."""
        df = df.copy()

        # ATR (Average True Range)
        high_low = df["high"] - df["low"]
        high_close = (df["high"] - df["close"].shift(1)).abs()
        low_close = (df["low"] - df["close"].shift(1)).abs()
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df["atr"] = true_range.rolling(window=self._cfg.atr_period).mean()

        # RSI (Relative Strength Index)
        delta = df["close"].diff()
        gain = delta.where(delta > 0, 0.0).rolling(window=self._cfg.rsi_period).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(window=self._cfg.rsi_period).mean()
        rs = gain / loss.replace(0, np.finfo(float).eps)
        df["rsi"] = 100 - (100 / (1 + rs))

        # MACD
        ema_fast = df["close"].ewm(span=self._cfg.macd_fast, adjust=False).mean()
        ema_slow = df["close"].ewm(span=self._cfg.macd_slow, adjust=False).mean()
        df["macd"] = ema_fast - ema_slow
        df["macd_signal"] = df["macd"].ewm(span=self._cfg.macd_signal, adjust=False).mean()
        df["macd_hist"] = df["macd"] - df["macd_signal"]

        # Bollinger Bands — período lido do settings (bb_period, padrao 20 para M5)
        bb_period = getattr(self._cfg, "bb_period", 20)
        df["bb_mid"]   = df["close"].rolling(window=bb_period).mean()
        df["bb_std"]   = df["close"].rolling(window=bb_period).std()
        df["bb_upper"] = df["bb_mid"] + (df["bb_std"] * 2.0)
        df["bb_lower"] = df["bb_mid"] - (df["bb_std"] * 2.0)

        df.dropna(inplace=True)
        return df

    # ── Normalização (Min-Max) ───────────────────────────────────────────────

    def normalize(self, df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
        """
        Batch Normalization (Min-Max Scaling) nas features numéricas.
        Se fit=True, calcula e armazena parâmetros. Caso contrário, reutiliza.
        """
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        if fit:
            self._scaler_params = {
                col: {"min": df[col].min(), "max": df[col].max()}
                for col in numeric_cols
            }

        if self._scaler_params is None:
            raise RuntimeError("Scaler não foi ajustado. Chame normalize(fit=True) primeiro.")

        for col in numeric_cols:
            params = self._scaler_params.get(col)
            if params is None:
                continue
            range_val = params["max"] - params["min"]
            if range_val == 0:
                df[col] = 0.0
            else:
                df[col] = (df[col] - params["min"]) / range_val

        return df

    # ── Criação de Sequências para LSTM ──────────────────────────────────────

    @staticmethod
    def create_sequences(
        df: pd.DataFrame,
        features: list[str],
        target_col: str = "close",
        seq_length: int = 60,
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        Retorna (X, y) prontos para treinar a LSTM.
        X shape: (samples, seq_length, n_features)
        y shape: (samples,) — variação percentual do preço de fechamento (binária: 1=sobe, 0=desce).
        """
        data = df[features].values
        target = df[target_col].values

        X, y = [], []
        for i in range(seq_length, len(data)):
            X.append(data[i - seq_length: i])
            y.append(1 if target[i] > target[i - 1] else 0)

        return np.array(X, dtype=np.float32), np.array(y, dtype=np.float32)

    # ── Pipeline Completa ────────────────────────────────────────────────────

    def run(self, df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Executa todo o pipeline: limpeza → indicadores → normalização → sequências."""
        df = self.clean(df)
        df = self.add_indicators(df)
        df = self.normalize(df, fit=True)

        features = [f for f in self._features if f in df.columns]
        if not features:
            features = ["close"]
            logger.warning("Nenhuma feature configurada encontrada. Usando apenas 'close'.")

        X, y = self.create_sequences(df, features, seq_length=self._seq_length)
        logger.info("Pipeline finalizada — X: %s | y: %s | Features: %s", X.shape, y.shape, features)
        return X, y
