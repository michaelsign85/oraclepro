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

    def resolve_symbol(self, logical_symbol: str) -> str:
        """
        Traduz o nome lógico do símbolo para o nome real no broker.
        Usa settings.resolve_broker_symbol() — mapeamento definido em settings.json > mt5 > symbol_map.
        A lógica interna (sinais, logs, risk) sempre usa o nome lógico.
        Só as chamadas MT5 (fetch, ordens) usam o nome do broker.
        """
        return self._cfg.resolve_broker_symbol(logical_symbol)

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

        # ── Verificação de AutoTrading ────────────────────────────────
        terminal_info = mt5.terminal_info()
        if terminal_info is not None and not terminal_info.trade_allowed:
            logger.warning(
                "⚠️  AUTOTRADING DESATIVADO no MT5! O bot NÃO conseguirá abrir ordens. "
                "Ative o botão AutoTrading (Ctrl+E) no terminal MT5."
            )
        if not account_info.trade_allowed:
            logger.warning(
                "⚠️  TRADE NÃO PERMITIDO na conta %s! Verifique as permissões da conta.",
                account_info.login,
            )

        # ── Subscrever todos os símbolos no MarketWatch ─────────────
        all_symbols = list(self._cfg.get_active_symbols())
        if hasattr(self._cfg, 'automatic_gold') and self._cfg.automatic_gold.enabled:
            gold_sym = self._cfg.automatic_gold.symbol
            if gold_sym not in all_symbols:
                all_symbols.append(gold_sym)
        for sym in all_symbols:
            broker_sym = self.resolve_symbol(sym)
            if not mt5.symbol_select(broker_sym, True):
                logger.warning("Falha ao subscrever %s (%s) no MarketWatch", sym, broker_sym)
            else:
                logger.info("Símbolo subscrito no MarketWatch: %s", broker_sym)

        self._connected = True
        return True

    def reconnect_broker(self, account: int, password: str, server: str,
                         path: str = "", timeout_ms: int = 10000) -> bool:
        """
        Reconecta o MT5 com credenciais diferentes (troca de broker a quente).
        Não altera o Settings interno — apenas a conexão MT5.
        """
        logger.info("Reconectando ao broker: conta=%d server=%s", account, server)
        mt5.shutdown()
        self._connected = False

        init_kwargs = {
            "login": account,
            "password": password,
            "server": server,
            "timeout": timeout_ms,
        }
        if path:
            init_kwargs["path"] = path

        if not mt5.initialize(**init_kwargs):
            logger.error("Falha ao reconectar broker: %s", mt5.last_error())
            return False

        account_info = mt5.account_info()
        if account_info is None:
            logger.error("Falha ao obter info da conta após reconexão: %s", mt5.last_error())
            return False

        logger.info(
            "Reconectado — Conta: %s | Servidor: %s | Saldo: %.2f",
            account_info.login, account_info.server, account_info.balance,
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
        *,
        closed_only: bool = False,
    ) -> pd.DataFrame:
        """
        Retorna DataFrame com colunas: time, open, high, low, close, volume.
        Traduz automaticamente o nome lógico para o nome do broker antes da requisição.
        """
        logical = symbol or self._cfg.trading.symbol
        broker_symbol = self.resolve_symbol(logical)   # ex: XAUUSD → XAUUSD-STD

        tf_key = timeframe or self._cfg.trading.timeframe
        tf = _TF_MAP.get(tf_key)
        if tf is None:
            raise ValueError(f"Timeframe inválido: {tf_key}")

        # Garantir que o símbolo está subscrito para receber dados em tempo real
        mt5.symbol_select(broker_symbol, True)

        # Timeframe → máximo de idade aceitável (em minutos)
        _STALE_LIMITS = {
            "M1": 5, "M5": 15, "M15": 30, "M30": 60,
            "H1": 120, "H4": 480, "D1": 1560, "W1": 10800,
        }

        if closed_only and date_from is not None:
            raise ValueError("closed_only requer consulta por posição")
        start = 1 if closed_only else 0
        if date_from is None:
            rates = mt5.copy_rates_from_pos(broker_symbol, tf, start, bars)
        else:
            rates = mt5.copy_rates_from(broker_symbol, tf, date_from, bars)

        if rates is None or len(rates) == 0:
            logger.warning("Nenhum dado retornado para %s %s", logical, tf_key)
            return pd.DataFrame()

        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        df.set_index("time", inplace=True)
        df.rename(columns={"real_volume": "volume"}, inplace=True, errors="ignore")

        # ── Detecção de dados stale ──────────────────────────────────
        last_bar_time = df.index[-1]
        # MT5 retorna timestamps em server time: Tickmill=UTC+3, Deriv=UTC+0
        _SYNTH = ("Boom", "Crash", "Volatility")
        _offset_h = 0 if self._cfg.mt5.server.casefold() == "deriv-demo" or any(s in logical for s in _SYNTH) else 3
        now_server = datetime.utcnow() + timedelta(hours=_offset_h)
        age_minutes = (now_server - last_bar_time.to_pydatetime()).total_seconds() / 60
        stale_limit = _STALE_LIMITS.get(tf_key, 60)

        if age_minutes > stale_limit:
            logger.warning(
                "⚠️  DADOS STALE [%s %s] — Último candle: %s (%.0f min atrás, limite: %d min). "
                "Possível feed desconectado no MT5.",
                logical, tf_key, last_bar_time.strftime("%Y-%m-%d %H:%M"),
                age_minutes, stale_limit,
            )
            # Tentar forçar refresh: desativar e reativar o símbolo
            mt5.symbol_select(broker_symbol, False)
            mt5.symbol_select(broker_symbol, True)
            # Retry única
            rates2 = mt5.copy_rates_from_pos(broker_symbol, tf, start, bars)
            if rates2 is not None and len(rates2) > 0:
                df2 = pd.DataFrame(rates2)
                df2["time"] = pd.to_datetime(df2["time"], unit="s")
                df2.set_index("time", inplace=True)
                df2.rename(columns={"real_volume": "volume"}, inplace=True, errors="ignore")
                new_age = (now_server - df2.index[-1].to_pydatetime()).total_seconds() / 60
                if new_age < age_minutes:
                    logger.info("[%s] Dados atualizados após re-subscribe (era %.0fmin, agora %.0fmin)",
                                logical, age_minutes, new_age)
                    df = df2
                    age_minutes = new_age
                else:
                    logger.warning("[%s] Re-subscribe NÃO resolveu. Dados ainda com %.0fmin de atraso.",
                                   logical, new_age)
        else:
            logger.debug("[%s %s] Último candle: %s (%.1f min atrás ✓)",
                         logical, tf_key, last_bar_time.strftime("%H:%M"), age_minutes)

        if broker_symbol != logical:
            logger.debug("[%s] Dados buscados como '%s' (mapeamento broker)", logical, broker_symbol)
        logger.debug("Coletados %d candles de %s (%s)", len(df), logical, tf_key)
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
        logical = symbol or self._cfg.trading.symbol
        broker_symbol = self.resolve_symbol(logical)
        info = mt5.symbol_info(broker_symbol)
        if info is None:
            logger.warning("Símbolo %s não encontrado (broker: %s).", logical, broker_symbol)
        return info


# ═══════════════════════════ Pipeline de Pré-processamento ═══════════════════

class DataPipeline:
    """Limpeza, enriquecimento e normalização dos dados para a IA."""

    # Defaults de segurança caso settings tenha valores zerados
    _DEFAULTS = {
        "atr_period": 14,
        "rsi_period": 7,
        "macd_fast": 8,
        "macd_slow": 21,
        "macd_signal": 5,
        "regime_lookback": 50,
    }

    def __init__(self, settings: Settings) -> None:
        self._cfg = settings.ai.adaptive
        self._features = list(settings.ai.lstm.features)
        self._seq_length = settings.ai.lstm.sequence_length
        self._scaler_params: Optional[dict] = None  # min / max por feature

    def _safe(self, attr: str) -> int:
        """Retorna o valor do config ou o default se for 0/None."""
        val = getattr(self._cfg, attr, 0)
        return val if val and val >= 1 else self._DEFAULTS.get(attr, 14)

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
        """Adiciona indicadores técnicos completos ao DataFrame para o CNN-LSTM."""
        df = df.copy()

        # ATR (Average True Range)
        high_low = df["high"] - df["low"]
        high_close = (df["high"] - df["close"].shift(1)).abs()
        low_close = (df["low"] - df["close"].shift(1)).abs()
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df["atr"] = true_range.rolling(window=self._safe("atr_period")).mean()

        # RSI (Relative Strength Index)
        delta = df["close"].diff()
        gain = delta.where(delta > 0, 0.0).rolling(window=self._safe("rsi_period")).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(window=self._safe("rsi_period")).mean()
        rs = gain / loss.replace(0, np.finfo(float).eps)
        df["rsi"] = 100 - (100 / (1 + rs))

        # MACD + Histograma
        ema_fast = df["close"].ewm(span=self._safe("macd_fast"), adjust=False).mean()
        ema_slow = df["close"].ewm(span=self._safe("macd_slow"), adjust=False).mean()
        df["macd"] = ema_fast - ema_slow
        df["macd_signal"] = df["macd"].ewm(span=self._safe("macd_signal"), adjust=False).mean()
        df["macd_hist"] = df["macd"] - df["macd_signal"]

        # Bollinger Bands — período alinhado ao scalping (20 velas)
        bb_period = getattr(self._cfg, "bb_period", 20)
        df["bb_mid"]   = df["close"].rolling(window=bb_period).mean()
        df["bb_std"]   = df["close"].rolling(window=bb_period).std()
        df["bb_upper"] = df["bb_mid"] + (df["bb_std"] * 2.0)
        df["bb_lower"] = df["bb_mid"] - (df["bb_std"] * 2.0)

        # BB Position [0.0–1.0]: posição relativa do preço dentro das Bandas
        # 0.0 = na banda inferior, 1.0 = na banda superior, 0.5 = no meio
        bb_range = df["bb_upper"] - df["bb_lower"]
        df["bb_position"] = np.where(
            bb_range > 0,
            (df["close"] - df["bb_lower"]) / bb_range,
            0.5,
        )
        df["bb_position"] = df["bb_position"].clip(0.0, 1.0)

        # Stochastic %K (14 períodos, suavizado 3)
        stoch_period = 14
        hi_max = df["high"].rolling(stoch_period).max()
        lo_min = df["low"].rolling(stoch_period).min()
        stoch_denom = (hi_max - lo_min).replace(0, np.nan)
        df["stoch_k"] = ((df["close"] - lo_min) / stoch_denom * 100).rolling(3).mean()
        df["stoch_k"] = df["stoch_k"].fillna(50.0)

        # Momentum: variação percentual em 10 períodos
        mom_period = 10
        df["momentum"] = df["close"].pct_change(periods=mom_period) * 100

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
    def latest_closed_sequence(frame, features, length):
        """Inference uses the last closed row. Training pairs it with a future label."""
        if length <= 0 or len(frame) < length or not features:
            raise ValueError("Janela insuficiente para inferência")
        window = frame.loc[:, features].tail(length).to_numpy(dtype=np.float32)
        if not np.isfinite(window).all():
            raise ValueError("Valores inválidos na sequência de inferência")
        return window[None, :, :]

    @staticmethod
    def create_sequences(
        df: pd.DataFrame,
        features: list[str],
        target_col: str = "close",
        seq_length: int = 60,
        transaction_cost_pct: float = 0.0,
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        Retorna (X, y) prontos para treinar a LSTM.
        X shape: (samples, seq_length, n_features)
        y shape: (samples,) — 1=movimento suficiente para cobrir custos e dar lucro, 0=não.

        transaction_cost_pct: custo percentual round-turn (spread + slippage + comissão).
        Ex: 0.0003 = 0.03% do preço. Se definido, o target exige que o movimento supere esse custo.
        Isso força o modelo a aprender a filtrar trades onde o lucro não cobre os custos reais.
        """
        data = df[features].values
        target = df[target_col].values

        X, y = [], []
        for i in range(seq_length, len(data)):
            X.append(data[i - seq_length: i])
            price_now  = target[i - 1]
            price_next = target[i]
            move = (price_next - price_now) / price_now if price_now > 0 else 0.0
            # Label 1 se o movimento positivo superar o custo de transacao,
            # Label 0 se negativo ou nao cobre os custos
            if transaction_cost_pct > 0:
                y.append(1 if move > transaction_cost_pct else 0)
            else:
                y.append(1 if price_next > price_now else 0)

        return np.array(X, dtype=np.float32), np.array(y, dtype=np.float32)

    # ── Pipeline Completa ────────────────────────────────────────────────────

    def run(
        self,
        df: pd.DataFrame,
        transaction_cost_pct: float = 0.0,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Executa todo o pipeline: limpeza → indicadores → normalização → sequências."""
        df = self.clean(df)
        df = self.add_indicators(df)
        df = self.normalize(df, fit=True)

        features = [f for f in self._features if f in df.columns]
        if not features:
            features = ["close"]
            logger.warning("Nenhuma feature configurada encontrada. Usando apenas 'close'.")

        X, y = self.create_sequences(
            df, features,
            seq_length=self._seq_length,
            transaction_cost_pct=transaction_cost_pct,
        )
        logger.info(
            "Pipeline finalizada — X: %s | y: %s | Features: %s | Custo tx: %.4f%%",
            X.shape, y.shape, features, transaction_cost_pct * 100,
        )
        return X, y

    # ── Simulação de Condições Reais (para demo-real mode) ────────────────────

    @staticmethod
    def apply_real_conditions(
        price: float,
        direction: str,
        symbol_info,
        slippage_points: int,
        spread_multiplier: float,
    ) -> tuple[float, float]:
        """
        Simula execução real em conta demo.
        Retorna (preço_ajustado, custo_adicional_estimado).

        - Spread real = spread_demo × spread_multiplier (demo tem spread menor)
        - Slippage = slippage_points pontos extras de penalidade
        Isso simula o deslizamento que ocorre na conta real.
        """
        if symbol_info is None:
            return price, 0.0

        point = symbol_info.point
        base_spread = symbol_info.spread * point

        # Spread sintético: amplia o spread da demo para nível real
        synthetic_spread = base_spread * (spread_multiplier - 1.0)
        slippage = slippage_points * point

        if direction.upper() == "BUY":
            # Na compra, preço real é mais alto (pior)
            adjusted_price = price + synthetic_spread + slippage
            extra_cost = synthetic_spread + slippage
        else:
            # Na venda, preço real é mais baixo (pior)
            adjusted_price = price - synthetic_spread - slippage
            extra_cost = synthetic_spread + slippage

        logger.debug(
            "[SIM REAL] %s %s: preço %.5f → %.5f (spread_sintético=%.5f slip=%.5f)",
            direction, symbol_info.name if hasattr(symbol_info, 'name') else '?',
            price, adjusted_price, synthetic_spread, slippage,
        )
        return round(adjusted_price, symbol_info.digits), extra_cost
