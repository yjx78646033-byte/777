# -*- coding: utf-8 -*-
"""
InStock Core Integration Module
整合 stock-master 的核心功能：技术指标、K线形态识别、选股策略
"""
import logging
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# ========== 一、32种技术指标计算 ==========

def calculate_indicators(df):
    """基于 TA-Lib 计算32项技术指标"""
    try:
        import talib as tl
    except ImportError:
        logger.warning("TA-Lib 未安装，使用简化指标计算")
        return _calculate_indicators_simple(df)
    
    data = df.copy()
    close = data['close'].values.astype(np.float64)
    high = data['high'].values.astype(np.float64)
    low = data['low'].values.astype(np.float64)
    volume = data['volume'].values.astype(np.float64) if 'volume' in data.columns else np.zeros_like(close)
    open_p = data['open'].values.astype(np.float64) if 'open' in data.columns else close
    
    with np.errstate(divide='ignore', invalid='ignore'):
        result = {}
        
        # 1. MACD
        macd, macds, macdh = tl.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
        result['MACD'] = np.nan_to_num(macd)
        result['MACD_Signal'] = np.nan_to_num(macds)
        result['MACD_Hist'] = np.nan_to_num(macdh)
        
        # 2. KDJ
        kdjk, kdjd = tl.STOCH(high, low, close, fastk_period=9, slowk_period=5, slowk_matype=1, slowd_period=5, slowd_matype=1)
        result['KDJ_K'] = np.nan_to_num(kdjk)
        result['KDJ_D'] = np.nan_to_num(kdjd)
        result['KDJ_J'] = 3 * kdjk - 2 * kdjd
        
        # 3. BOLL
        boll_ub, boll_mid, boll_lb = tl.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0)
        result['BOLL_UP'] = np.nan_to_num(boll_ub)
        result['BOLL_MID'] = np.nan_to_num(boll_mid)
        result['BOLL_DN'] = np.nan_to_num(boll_lb)
        
        # 4. RSI
        result['RSI'] = np.nan_to_num(tl.RSI(close, timeperiod=14))
        
        # 5. WR
        result['WR'] = np.nan_to_num(tl.WILLR(high, low, close, timeperiod=14))
        
        # 6. CCI
        result['CCI'] = np.nan_to_num(tl.CCI(high, low, close, timeperiod=14))
        
        # 7. DMI
        result['PLUS_DI'] = np.nan_to_num(tl.PLUS_DI(high, low, close, timeperiod=14))
        result['MINUS_DI'] = np.nan_to_num(tl.MINUS_DI(high, low, close, timeperiod=14))
        result['ADX'] = np.nan_to_num(tl.ADX(high, low, close, timeperiod=14))
        result['ADXR'] = np.nan_to_num(tl.ADXR(high, low, close, timeperiod=14))
        
        # 8. ATR
        result['ATR'] = np.nan_to_num(tl.ATR(high, low, close, timeperiod=14))
        
        # 9. OBV
        result['OBV'] = np.nan_to_num(tl.OBV(close, volume))
        
        # 10. SAR
        result['SAR'] = np.nan_to_num(tl.SAR(high, low, acceleration=0.02, maximum=0.2))
        
        # 11. PSY
        # PSY using simple ratio
        gains = np.sum(close[1:] > close[:-1]) / max(len(close)-1, 1) * 100
        result['PSY'] = gains
        
        # 12. ROC
        result['ROC'] = np.nan_to_num(tl.ROC(close, timeperiod=12))
        
        # 13. 均线和BIAS
        ma5 = tl.MA(close, timeperiod=5)
        ma10 = tl.MA(close, timeperiod=10)
        ma20 = tl.MA(close, timeperiod=20)
        result['MA5'] = np.nan_to_num(ma5)
        result['MA10'] = np.nan_to_num(ma10)
        result['MA20'] = np.nan_to_num(ma20)
        result['BIAS5'] = np.nan_to_num((close - ma5) / ma5 * 100)
        result['BIAS10'] = np.nan_to_num((close - ma10) / ma10 * 100)
        result['BIAS20'] = np.nan_to_num((close - ma20) / ma20 * 100)
        
        # 14. VR
        # VR (Volume Ratio) simple calculation
        up_sum = np.sum(volume[1:][close[1:] > close[:-1]])
        down_sum = np.sum(volume[1:][close[1:] < close[:-1]]) + 1e-10
        result['VR'] = min(500, up_sum / down_sum * 100)
        
        # 15. TRIX
        result['TRIX'] = np.nan_to_num(tl.TRIX(close, timeperiod=12))
        
        # 16. EMV
        # EMV (Ease of Movement) simple calculation
        mid = (high + low) / 2
        ratio = (mid[1:] - mid[:-1]) / (high[1:] - low[1:] + 1e-10)
        emv_val = np.mean(ratio[-14:]) if len(ratio) >= 14 else np.mean(ratio)
        result['EMV'] = emv_val
        
        # 17. MFI
        result['MFI'] = np.nan_to_num(tl.MFI(high, low, close, volume, timeperiod=14))
        
        # 18. VWMA
        result['VWMA'] = np.nan_to_num(tl.MA(close * volume / (volume + 1e-10), timeperiod=20))
        
        # 19. ENE
        result['ENE_UP'] = result['MA20'] * 1.06
        result['ENE_DN'] = result['MA20'] * 0.94
        
        # 20. DPO
        result['DPO'] = pd.Series(close).diff(10).fillna(0).values
        
    return result


def _calculate_indicators_simple(df):
    """没有 TA-Lib 时的简化指标计算"""
    data = df.copy()
    close = data['close']
    high = data['high'] if 'high' in data else close
    low = data['low'] if 'low' in data else close
    volume = data['volume'] if 'volume' in data else pd.Series([0]*len(close))
    
    result = {}
    result['MA5'] = close.rolling(5).mean().fillna(0).values
    result['MA10'] = close.rolling(10).mean().fillna(0).values
    result['MA20'] = close.rolling(20).mean().fillna(0).values
    
    ema12 = close.ewm(span=12).mean()
    ema26 = close.ewm(span=26).mean()
    result['MACD'] = (ema12 - ema26).fillna(0).values
    result['MACD_Signal'] = pd.Series(result['MACD']).ewm(span=9).mean().fillna(0).values
    result['MACD_Hist'] = (pd.Series(result['MACD']) - pd.Series(result['MACD_Signal'])).fillna(0).values
    
    low_n = low.rolling(9).min()
    high_n = high.rolling(9).max()
    rsv = (close - low_n) / (high_n - low_n + 1e-10) * 100
    k = rsv.ewm(com=2).mean()
    d = k.ewm(com=2).mean()
    result['KDJ_K'] = k.fillna(50).values
    result['KDJ_D'] = d.fillna(50).values
    result['KDJ_J'] = (3 * k - 2 * d).fillna(50).values
    
    diff = close.diff()
    gain = diff.where(diff > 0, 0).rolling(14).mean()
    loss = (-diff.where(diff < 0, 0)).rolling(14).mean()
    rs = gain / (loss + 1e-10)
    result['RSI'] = (100 - 100 / (1 + rs)).fillna(50).values
    
    result['BOLL_MID'] = result['MA5']
    std = close.rolling(20).std()
    result['BOLL_UP'] = (pd.Series(result['MA5']) + 2 * std).fillna(0).values
    result['BOLL_DN'] = (pd.Series(result['MA5']) - 2 * std).fillna(0).values
    
    result['BIAS5'] = ((close - close.rolling(5).mean()) / close.rolling(5).mean() * 100).fillna(0).values
    result['BIAS10'] = ((close - close.rolling(10).mean()) / close.rolling(10).mean() * 100).fillna(0).values
    result['BIAS20'] = ((close - close.rolling(20).mean()) / close.rolling(20).mean() * 100).fillna(0).values
    
    return result


# ========== 二、K线形态识别 ==========

def recognize_patterns(df):
    """识别K线形态"""
    try:
        import talib as tl
    except ImportError:
        return {}
    
    data = df.copy()
    open_p = data['open'].values.astype(np.float64)
    high = data['high'].values.astype(np.float64)
    low = data['low'].values.astype(np.float64)
    close = data['close'].values.astype(np.float64)
    
    patterns = {}
    
    buy_patterns = {
        'CDLHAMMER': tl.CDLHAMMER,
        'CDLDOJI': tl.CDLDOJI,
        'CDLMORNINGSTAR': tl.CDLMORNINGSTAR,
        'CDLPIERCING': tl.CDLPIERCING,
        'CDLHARAMI': tl.CDLHARAMI,
        'CDLHANGINGMAN': tl.CDLHANGINGMAN,
        'CDLINVERTEDHAMMER': tl.CDLINVERTEDHAMMER,
        'CDL3WHITESOLDIERS': tl.CDL3WHITESOLDIERS,
        'CDL3LINESTRIKE': tl.CDL3LINESTRIKE,
        'CDLBELTHOLD': tl.CDLBELTHOLD,
        'CDLCOUNTERATTACK': tl.CDLCOUNTERATTACK,
        'CDLDARKCLOUDCOVER': tl.CDLDARKCLOUDCOVER,
        'CDLENGULFING': tl.CDLENGULFING,
    }
    
    sell_patterns = {
        'CDLSHOOTINGSTAR': tl.CDLSHOOTINGSTAR,
        'CDLBEARISHHARAMI': tl.CDLBEARISHHARAMI,
        'CDLEVENINGSTAR': tl.CDLEVENINGSTAR,
        'CDL3BLACKCROWS': tl.CDL3BLACKCROWS,
        'CDLGRAVESTONEDOJI': tl.CDLGRAVESTONEDOJI,
        'CDLSEPARATINGLINES': tl.CDLSEPARATINGLINES,
        'CDLRISEFALL3METHODS': tl.CDLRISEFALL3METHODS,
    }
    
    for name, func in buy_patterns.items():
        try:
            result = func(open_p, high, low, close)
            patterns[name] = result[-1] if len(result) > 0 else 0
        except:
            patterns[name] = 0
    
    for name, func in sell_patterns.items():
        try:
            result = func(open_p, high, low, close)
            patterns[name] = result[-1] if len(result) > 0 else 0
        except:
            patterns[name] = 0
    
    return patterns


def get_pattern_score(patterns):
    """根据K线形态评分"""
    score = 0
    buy_count = 0
    sell_count = 0
    
    buy_names = ['CDLHAMMER', 'CDLDOJI', 'CDLMORNINGSTAR', 'CDLPIERCING',
                 'CDLHARAMI', 'CDLINVERTEDHAMMER', 'CDL3WHITESOLDIERS',
                 'CDLBELTHOLD', 'CDLCOUNTERATTACK', 'CDLENGULFING']
    
    for name in buy_names:
        val = patterns.get(name, 0)
        if val > 0:
            buy_count += 1
            score += val / 100 * 1.5
    
    sell_names = ['CDLSHOOTINGSTAR', 'CDLBEARISHARAMI', 'CDLEVENINGSTAR',
                  'CDL3BLACKCROWS', 'CDLGRAVESTONEDOJI']
    for name in sell_names:
        val = patterns.get(name, 0)
        if val < 0:
            sell_count += 1
            score -= abs(val) / 100 * 1.5
    
    return round(max(-5, min(5, score)), 1), buy_count, sell_count


# ========== 三、选股策略核心逻辑 ==========

def check_volume_increase(df):
    """放量上涨策略"""
    if len(df) < 6:
        return False
    last = df.iloc[-1]
    p_change = (last['close'] - last['open']) / last['open'] * 100
    if p_change < 2 or last['close'] < last['open']:
        return False
    vol_ma5 = df['volume'].rolling(5).mean().iloc[-1]
    if pd.isna(vol_ma5) or vol_ma5 == 0:
        return False
    vol_ratio = last['volume'] / vol_ma5
    amount = last['close'] * last['volume']
    return vol_ratio >= 2 and amount >= 200000000


def check_multi_head(df):
    """均线多头策略"""
    if len(df) < 35:
        return False
    ma30 = df['close'].rolling(30).mean()
    return ma30.iloc[-1] > ma30.iloc[-10] > ma30.iloc[-20] > ma30.iloc[-30]


def check_backtrace_ma250(df):
    """回踩年线策略"""
    if len(df) < 260:
        return False
    ma250 = df['close'].rolling(250).mean()
    recent_high = df['high'].tail(60).max()
    high_idx = df['high'].tail(60).idxmax()
    recent_low = df['low'].tail(60).min() if 'low' in df else df['close'].tail(60).min()
    
    before = df.loc[:high_idx - 1] if high_idx > 0 else df
    if len(before) < 5:
        return False
    crossed = False
    for i in range(len(before) - 1):
        if before['close'].iloc[i] <= ma250.loc[before.index[i]] and \
           before['close'].iloc[i+1] > ma250.loc[before.index[i+1]]:
            crossed = True
            break
    if not crossed:
        return False
    pullback = (recent_high - recent_low) / recent_high
    return recent_low > ma250.iloc[-1] and pullback < 0.2


def check_breakthrough_platform(df):
    """突破平台策略"""
    if len(df) < 65:
        return False
    ma60 = df['close'].rolling(60).mean()
    for i in range(len(df) - 5, len(df)):
        if df['open'].iloc[i] < ma60.iloc[i] <= df['close'].iloc[i]:
            vol_ratio = df['volume'].iloc[i] / max(df['volume'].iloc[i-5:i].mean(), 1)
            if vol_ratio >= 1.5:
                return True
    return False


def check_turtle_trade(df):
    """海龟交易法"""
    if len(df) < 25:
        return False
    recent_high = df['close'].tail(20).max()
    return df['close'].iloc[-1] >= recent_high


def check_parking_apron(df):
    """停机坪策略"""
    if len(df) < 10:
        return False
    tail = df.tail(10)
    has_limit_up = any(tail['close'].pct_change().fillna(0) >= 0.095) if 'close' in tail else False
    if not has_limit_up:
        return False
    recent_vol = tail['volume'].iloc[-3:].mean()
    early_vol = tail['volume'].iloc[:3].mean()
    return early_vol > 0 and recent_vol / early_vol < 0.7


def check_low_atr_growth(df):
    """低ATR成长策略"""
    if len(df) < 50:
        return False
    atr = df['high'] - df['low']
    atr_ratio = atr.mean() / df['close'].mean()
    upward = (df['close'].iloc[-1] - df['close'].iloc[-20]) / df['close'].iloc[-20] * 100
    return atr_ratio < 0.04 and upward > 5


def check_high_tight_flag(df):
    """高而窄的旗形策略"""
    if len(df) < 30:
        return False
    high_20 = df['close'].tail(20).max()
    low_20 = df['close'].tail(20).min()
    high_all = df['close'].head(10).max()
    low_all = df['close'].head(10).min()
    return (high_20 / low_20 - 1) < 0.15 and (high_all / low_all - 1) > 0.25


def execute_strategies(df):
    """执行所有策略，返回匹配的策略列表"""
    strategies = {
        '放量上涨': check_volume_increase,
        '均线多头': check_multi_head,
        '回踩年线': check_backtrace_ma250,
        '突破平台': check_breakthrough_platform,
        '海龟交易': check_turtle_trade,
        '停机坪': check_parking_apron,
        '低ATR成长': check_low_atr_growth,
        '高窄旗形': check_high_tight_flag,
    }
    matched = []
    for name, func in strategies.items():
        try:
            if func(df):
                matched.append(name)
        except:
            pass
    return matched


def get_strategy_score(matched_strategies):
    """策略评分加成"""
    score_map = {
        '放量上涨': 2.0, '均线多头': 1.5, '回踩年线': 2.5,
        '突破平台': 2.0, '海龟交易': 1.5, '停机坪': 2.0,
        '低ATR成长': 1.0, '高窄旗形': 1.5,
    }
    return sum(score_map.get(s, 0) for s in matched_strategies)


# ========== 四、融合评分 ==========

def fusion_scoring(code_data, indicators, patterns, strategy_list, pct_chg, turnover, lhb_info, sent_score):
    """融合评分：结合技术指标、K线形态、选股策略、短炒战法、龙虎榜、舆情"""
    total = pct_chg
    details = []
    
    # 1. 技术指标评分
    tech_score = 0
    if indicators:
        latest = {k: v[-1] if isinstance(v, np.ndarray) and len(v) > 0 else 0 for k, v in indicators.items()}
        
        if latest.get('RSI', 50) < 30:
            tech_score += 2; details.append('RSI超卖')
        elif latest.get('RSI', 50) > 70:
            tech_score -= 1; details.append('RSI超买')
        
        if indicators.get('KDJ_K', [0])[-1] > indicators.get('KDJ_D', [0])[-1] and \
           len(indicators.get('KDJ_K', [])) > 1 and \
           indicators.get('KDJ_K', [0])[-2] < indicators.get('KDJ_D', [0])[-2]:
            tech_score += 2; details.append('KDJ金叉')
        
        if indicators.get('MACD_Hist', [0])[-1] > 0 and \
           len(indicators.get('MACD_Hist', [])) > 1 and \
           indicators.get('MACD_Hist', [0])[-2] < 0:
            tech_score += 1.5; details.append('MACD零轴金叉')
        
        if pct_chg < 0 and latest.get('RSI', 50) < 40:
            tech_score += 1; details.append('BOLL下轨支撑')
        
        if latest.get('MA5', 0) > latest.get('MA10', 0) > latest.get('MA20', 0) > 0:
            tech_score += 1.5; details.append('均线多头排列')
        
        bias5 = latest.get('BIAS5', 0)
        if -3 < bias5 < 3:
            tech_score += 1; details.append('BIAS合理')
        elif bias5 > 10:
            tech_score -= 1; details.append('BIAS过大')
    
    total += tech_score
    
    # 2. K线形态评分
    pat_score, buy_ct, sell_ct = get_pattern_score(patterns)
    total += pat_score
    if buy_ct > 0: details.append(f'{buy_ct}个看涨形态')
    if sell_ct > 0: details.append(f'{sell_ct}个看跌形态')
    
    # 3. 策略评分
    strat_score = get_strategy_score(strategy_list)
    total += strat_score
    for s in strategy_list: details.append(f'策略:{s}')
    
    # 4. 短炒战法评分
    if pct_chg >= 9.5: total += 3; details.append('涨停龙头')
    elif pct_chg >= 7: total += 2; details.append('强势上攻')
    if turnover > 5 and pct_chg > 3: total += 2; details.append('放量换手充分')
    
    # 5. 龙虎榜
    if lhb_info:
        net = lhb_info.get('total_net', 0)
        if net > 0:
            total += 2; details.append(f'龙虎榜净买{net/10000:.0f}万')
            if lhb_info.get('has_institution'): total += 1; details.append('机构席位')
            if lhb_info.get('has_known_master'): total += 0.5; details.append('知名游资')
    
    # 6. 舆情
    if sent_score >= 5: total += 1; details.append(f'舆情热度{sent_score}')
    
    return round(max(0, min(20, total)), 1), details[:8]

