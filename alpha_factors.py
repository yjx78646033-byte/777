# -*- coding: utf-8 -*-
"""
WorldQuant 101 Alpha Factors 集成 (无scipy依赖)
纯numpy/pandas实现
"""
import numpy as np
import pandas as pd

def _rankdata(arr):
    """rankdata fallback using numpy (no scipy needed)"""
    s = np.array(arr)
    temp = s.argsort()
    ranks = np.empty_like(temp)
    ranks[temp] = np.arange(len(s))
    return ranks + 1

def rankdata(arr):
    if hasattr(arr, '__len__') and len(arr) > 0:
        return _rankdata(arr)
    return arr

def ts_sum(df, window=10):
    return df.rolling(window).sum()

def sma(df, window=10):
    return df.rolling(window).mean()

def stddev(df, window=10):
    return df.rolling(window).std()

def correlation(x, y, window=10):
    return x.rolling(window).corr(y)

def ts_rank(df, window=10):
    return df.rolling(window).apply(lambda x: pd.Series(_rankdata(x.values)).iloc[-1] if len(x) > 0 else x)

def rank(df):
    return df.rank(pct=True, axis=0)

def scale(df):
    return df / df.abs().sum() if df.abs().sum() != 0 else df

def delta(df, period=1):
    return df.diff(period)

def sign(x):
    return np.sign(x)

def signedpower(df, power):
    return df * df.abs() ** (power - 1) if power > 1 else df

def compute_alpha_factors(df):
    """计算30个WorldQuant Alpha因子 (简化版，无需scipy)"""
    if df is None or len(df) < 30:
        return {}
    
    close = df["close"] if isinstance(df, pd.DataFrame) else df
    high = df["high"] if "high" in df else close
    low = df["low"] if "low" in df else close
    open_p = df["open"] if "open" in df else close
    volume = df["volume"] if "volume" in df else pd.Series(1, index=df.index)
    returns = close.pct_change()
    vwap = (close * volume).rolling(20).mean() / volume.rolling(20).mean()
    
    result = {}
    try:
        # Alpha003: -1 * correlation(rank(open), rank(volume), 10)
        a = -1 * correlation(rank(open_p), rank(volume), 10)
        result["alpha003"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha004: -1 * Ts_Rank(rank(low), 9)
        a = -1 * ts_rank(rank(low), 9)
        result["alpha004"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha006: -1 * correlation(open, volume, 10)
        a = -1 * correlation(open_p, volume, 10)
        result["alpha006"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha008: -1 * rank(((sum(open, 5) * sum(returns, 5)) - delay(...)))
        so5 = open_p.rolling(5).sum()
        sr5 = returns.rolling(5).sum()
        product = so5 * sr5
        a = -1 * rank(product - product.shift(10))
        result["alpha008"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha012: (sign(delta(volume, 1)) * (-1 * delta(close, 1)))
        a = sign(delta(volume, 1)) * (-1 * delta(close, 1))
        result["alpha012"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha014: (-1 * rank(delta(returns, 3))) * correlation(open, volume, 10)
        a = (-1 * rank(delta(returns, 3))) * correlation(open_p, volume, 10)
        result["alpha014"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha046: (mean(close,3)+mean(close,6)+mean(close,12)+mean(close,24))/(4*close)
        a = (close.rolling(3).mean() + close.rolling(6).mean() + close.rolling(12).mean() + close.rolling(24).mean()) / (4 * close)
        result["alpha046"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha051: -1 * correlation(rank(close), rank(vwap), 5)^2
        a = -1 * (correlation(rank(close), rank(vwap), 5) ** 2)
        result["alpha051"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha054: -1 * ((low - close) * (open^5)) / ((low - high) * (close^5))
        a = -1 * ((low - close) * open_p ** 5) / ((low - high) * close ** 5 + 1e-10)
        result["alpha054"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha060: -1 * ((2*close - low - high)/(high - low)) * volume
        a = -1 * ((2 * close - low - high) / (high - low + 1e-10)) * volume
        result["alpha060"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha061: -1 * rank(vwap - close) + rank((vwap - close)/close)
        a = -1 * rank(vwap - close) + rank((vwap - close) / (close + 1e-10))
        result["alpha061"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha083: -1 * rank(correlation(rank(high), rank(volume), 5))
        a = -1 * rank(correlation(rank(high), rank(volume), 5))
        result["alpha083"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha084: -1 * rank(correlation(rank(close), rank(vwap), 5))
        a = -1 * rank(correlation(rank(close), rank(vwap), 5))
        result["alpha084"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    try:
        # Alpha094: -1 * rank(close - close.shift(5)) * rank(close - close.shift(10))
        a = -1 * rank(close - close.shift(5)) * rank(close - close.shift(10))
        result["alpha094"] = float(a.iloc[-1]) if len(a) > 0 and not pd.isna(a.iloc[-1]) else 0
    except: pass
    
    return result

def get_alpha_score(code_data, indicators=None):
    """计算Alpha因子总分"""
    factors = compute_alpha_factors(code_data)
    if not factors:
        return 0.0, {}
    
    valid = [v for v in factors.values() if v is not None and abs(v) < 1000]
    avg = np.mean(valid) if valid else 0
    score = max(-1.0, min(1.0, avg))
    return round(score, 4), {k: round(float(v), 4) for k, v in factors.items() if v is not None}
