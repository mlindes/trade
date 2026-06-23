"""Technical analysis tools - pure numpy/pandas implementation (no pandas-ta)."""

import yfinance as yf
import pandas as pd
import numpy as np


def _sma(series: pd.Series, length: int) -> pd.Series:
    """Simple Moving Average."""
    return series.rolling(window=length).mean()


def _ema(series: pd.Series, length: int) -> pd.Series:
    """Exponential Moving Average."""
    return series.ewm(span=length, adjust=False).mean()


def _rsi(series: pd.Series, length: int = 14) -> pd.Series:
    """Relative Strength Index."""
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(alpha=1/length, min_periods=length).mean()
    avg_loss = loss.ewm(alpha=1/length, min_periods=length).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def _macd(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    """MACD (Moving Average Convergence Divergence)."""
    ema_fast = _ema(series, fast)
    ema_slow = _ema(series, slow)
    macd_line = ema_fast - ema_slow
    signal_line = _ema(macd_line, signal)
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def _bbands(series: pd.Series, length: int = 20, std: float = 2.0):
    """Bollinger Bands."""
    middle = _sma(series, length)
    std_dev = series.rolling(window=length).std()
    upper = middle + (std_dev * std)
    lower = middle - (std_dev * std)
    return upper, middle, lower


def _atr(high: pd.Series, low: pd.Series, close: pd.Series, length: int = 14) -> pd.Series:
    """Average True Range."""
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.rolling(window=length).mean()


def get_technical_indicators(ticker: str, period: str = "6mo") -> dict:
    """Compute key technical indicators for a ticker.
    
    Returns RSI, MACD, Bollinger Bands, moving averages, ATR, and signals.
    """
    stock = yf.Ticker(ticker)
    df = stock.history(period=period, interval="1d")
    
    if df.empty or len(df) < 30:
        return {"ticker": ticker, "error": "Insufficient data"}
    
    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    volume = df["Volume"]
    
    # Compute indicators
    rsi = _rsi(close, 14)
    macd_line, macd_signal_line, macd_hist = _macd(close)
    bb_upper, bb_middle, bb_lower = _bbands(close)
    sma_20 = _sma(close, 20)
    sma_50 = _sma(close, 50)
    sma_200 = _sma(close, 200)
    ema_12 = _ema(close, 12)
    ema_26 = _ema(close, 26)
    atr = _atr(high, low, close, 14)
    vol_sma_20 = _sma(volume, 20)
    
    # Get latest and previous values
    latest_idx = -1
    prev_idx = -2
    
    price = close.iloc[latest_idx]
    latest_rsi = rsi.iloc[latest_idx]
    latest_macd = macd_line.iloc[latest_idx]
    latest_macd_signal = macd_signal_line.iloc[latest_idx]
    latest_macd_hist = macd_hist.iloc[latest_idx]
    latest_bb_upper = bb_upper.iloc[latest_idx]
    latest_bb_middle = bb_middle.iloc[latest_idx]
    latest_bb_lower = bb_lower.iloc[latest_idx]
    latest_sma_20 = sma_20.iloc[latest_idx]
    latest_sma_50 = sma_50.iloc[latest_idx]
    latest_sma_200 = sma_200.iloc[latest_idx]
    latest_vol = volume.iloc[latest_idx]
    latest_vol_sma = vol_sma_20.iloc[latest_idx]
    
    prev_macd = macd_line.iloc[prev_idx]
    prev_macd_signal = macd_signal_line.iloc[prev_idx]
    prev_sma_50 = sma_50.iloc[prev_idx]
    prev_sma_200 = sma_200.iloc[prev_idx]
    
    # Detect signals
    signals = []
    
    if pd.notna(latest_rsi):
        if latest_rsi < 30:
            signals.append("RSI oversold (<30)")
        elif latest_rsi > 70:
            signals.append("RSI overbought (>70)")
    
    # Golden/Death cross
    if pd.notna(latest_sma_50) and pd.notna(latest_sma_200) and pd.notna(prev_sma_50) and pd.notna(prev_sma_200):
        if prev_sma_50 < prev_sma_200 and latest_sma_50 > latest_sma_200:
            signals.append("Golden cross (50 SMA crossed above 200 SMA)")
        elif prev_sma_50 > prev_sma_200 and latest_sma_50 < latest_sma_200:
            signals.append("Death cross (50 SMA crossed below 200 SMA)")
    
    # Bollinger Bands
    if pd.notna(latest_bb_lower) and price <= latest_bb_lower:
        signals.append("Price at/below lower Bollinger Band")
    elif pd.notna(latest_bb_upper) and price >= latest_bb_upper:
        signals.append("Price at/above upper Bollinger Band")
    
    # MACD crossover
    if all(pd.notna(v) for v in [latest_macd, latest_macd_signal, prev_macd, prev_macd_signal]):
        if prev_macd < prev_macd_signal and latest_macd > latest_macd_signal:
            signals.append("MACD bullish crossover")
        elif prev_macd > prev_macd_signal and latest_macd < latest_macd_signal:
            signals.append("MACD bearish crossover")
    
    # Volume spike
    if pd.notna(latest_vol_sma) and latest_vol_sma > 0 and latest_vol > latest_vol_sma * 2:
        signals.append(f"Volume spike ({latest_vol/latest_vol_sma:.1f}x average)")
    
    # Price vs 200 SMA
    if pd.notna(latest_sma_200):
        if price > latest_sma_200:
            signals.append("Price above 200-day SMA (bullish trend)")
        else:
            signals.append("Price below 200-day SMA (bearish trend)")
    
    def safe_round(val, decimals=2):
        return round(float(val), decimals) if val is not None and pd.notna(val) else None
    
    return {
        "ticker": ticker.upper(),
        "price": safe_round(price),
        "rsi_14": safe_round(latest_rsi),
        "macd": safe_round(latest_macd, 4),
        "macd_signal": safe_round(latest_macd_signal, 4),
        "macd_histogram": safe_round(latest_macd_hist, 4),
        "bb_upper": safe_round(latest_bb_upper),
        "bb_middle": safe_round(latest_bb_middle),
        "bb_lower": safe_round(latest_bb_lower),
        "sma_20": safe_round(latest_sma_20),
        "sma_50": safe_round(latest_sma_50),
        "sma_200": safe_round(latest_sma_200),
        "ema_12": safe_round(ema_12.iloc[latest_idx]),
        "ema_26": safe_round(ema_26.iloc[latest_idx]),
        "atr_14": safe_round(atr.iloc[latest_idx]),
        "volume": int(latest_vol) if pd.notna(latest_vol) else None,
        "volume_sma_20": int(latest_vol_sma) if pd.notna(latest_vol_sma) else None,
        "signals": signals,
    }


def scan_technicals(
    tickers: list[str],
    conditions: dict | None = None,
) -> list[dict]:
    """Scan a list of tickers for technical conditions.
    
    Args:
        tickers: List of stock symbols to scan
        conditions: Dict of conditions to filter by. Supported keys:
            - rsi_below: float (e.g., 30)
            - rsi_above: float (e.g., 70)
            - above_sma_200: bool
            - below_sma_200: bool
            - macd_bullish_cross: bool
            - volume_spike_threshold: float (multiplier, e.g., 2.0)
            - price_above: float
            - price_below: float
    
    Returns list of tickers matching ALL conditions with their indicators.
    """
    if conditions is None:
        conditions = {}
    
    results = []
    
    for ticker in tickers:
        try:
            indicators = get_technical_indicators(ticker, period="6mo")
            if "error" in indicators:
                continue
            
            # Apply filters
            match = True
            
            if "rsi_below" in conditions:
                if not indicators.get("rsi_14") or indicators["rsi_14"] >= conditions["rsi_below"]:
                    match = False
            
            if "rsi_above" in conditions:
                if not indicators.get("rsi_14") or indicators["rsi_14"] <= conditions["rsi_above"]:
                    match = False
            
            if conditions.get("above_sma_200"):
                if not indicators.get("sma_200") or not indicators.get("price"):
                    match = False
                elif indicators["price"] <= indicators["sma_200"]:
                    match = False
            
            if conditions.get("below_sma_200"):
                if not indicators.get("sma_200") or not indicators.get("price"):
                    match = False
                elif indicators["price"] >= indicators["sma_200"]:
                    match = False
            
            if conditions.get("macd_bullish_cross"):
                if "MACD bullish crossover" not in indicators.get("signals", []):
                    match = False
            
            if "volume_spike_threshold" in conditions:
                threshold = conditions["volume_spike_threshold"]
                vol = indicators.get("volume")
                vol_avg = indicators.get("volume_sma_20")
                if not vol or not vol_avg or vol < vol_avg * threshold:
                    match = False
            
            if "price_above" in conditions:
                if not indicators.get("price") or indicators["price"] <= conditions["price_above"]:
                    match = False
            
            if "price_below" in conditions:
                if not indicators.get("price") or indicators["price"] >= conditions["price_below"]:
                    match = False
            
            if match:
                results.append(indicators)
        
        except Exception:
            continue
    
    return results
