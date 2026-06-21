import pandas as pd
import numpy as np

def profit_stop_rule(price, cost_price):
    if cost_price is None or pd.isna(cost_price) or cost_price <= 0:
        return False, "无成本数据"
    profit_pct = (price - cost_price) / cost_price * 100
    if profit_pct >= 25:
        return True, "达到25%止盈"
    if profit_pct <= -8:
        return True, "达到8%止损"
    return False, ""

def judge_market_retreat(zt_count, market_df):
    try:
        if zt_count < 40:
            if "pct_chg" in market_df.columns:
                high_drop = len(market_df[market_df["pct_chg"] < -3])
            else:
                high_drop = 0
            if high_drop > 8:
                return 3, "分歧转一致 → 低吸核心龙头"
            else:
                return 2, "弱修复退潮 → 布局抱团总龙头"
        return 0, "非退潮期"
    except:
        return 0, "情绪判断异常"

def get_position_ratio(score, market_phase):
    if market_phase == "高潮期":
        return 1.0 if score >= 20 else 0.6 if score >= 14 else 0.2
    elif market_phase == "上升期":
        return 0.8 if score >= 16 else 0.5 if score >= 12 else 0.2
    elif market_phase == "震荡期":
        return 0.4 if score >= 12 else 0.2
    else:
        return 0.2 if score >= 10 else 0.1

def n_pattern_full(close_series, price, ma5, ma10, ma20):
    try:
        score = 0
        reason = []
        if len(close_series) < 60:
            return 0, ["K线数据不足"]
        low, high = close_series.tail(60).min(), close_series.tail(60).max()
        box_range = (high - low) / low < 0.22
        if box_range and not pd.isna(ma10) and abs(price - ma10)/ma10 < 0.03:
            score += 4
            reason.append(f"箱体回踩，偏离{round(abs(price-ma10)/ma10*100,1)}%")
        recent_high = close_series.tail(20).max()
        if price > recent_high * 0.8:
            chg = close_series.tail(3).pct_change()
            small_yin = ((chg > -0.03) & (chg < 0)).sum() >= 2
            if small_yin and not pd.isna(ma5) and abs(price - ma5)/ma5 < 0.03:
                score += 3.5
                reason.append("高位止跌，5日线低吸")
        return score, reason
    except:
        return 0, ["N字计算异常"]

def auction_weak_strong_full(yest_turn, yest_pct, today_pct, today_turn):
    try:
        if pd.isna(yest_turn) or pd.isna(yest_pct):
            return 0, []
        if yest_pct > 9 and yest_turn > 55:
            if today_pct > 2 and today_turn > yest_turn * 1.2:
                return 5, ["烂板换庄，竞价弱转强"]
        return 0, []
    except:
        return 0, []

def theme_judge(zt_count, max_zt_height):
    score = 0
    reason = []
    if zt_count >= 8:
        score += 2
        reason.append("新题材爆发")
    if max_zt_height >= 7:
        score += 1.5
        reason.append("龙头7板+高切低")
    return score, reason

def gap_chip_analysis(close_series, price):
    try:
        score = 0
        reason = []
        if len(close_series) < 2:
            return 0, ["数据不足"]
        if close_series.iloc[-1] > close_series.iloc[-2] * 1.03 and price > close_series.iloc[-2]:
            score += 2
            reason.append("跳空缺口未回补")
        cost_line = close_series.rolling(20).mean().iloc[-1]
        if not pd.isna(cost_line) and abs(price - cost_line)/cost_line < 0.03:
            score += 1.2
            reason.append("贴近主力成本区")
        return score, reason
    except:
        return 0, []

def sell_signal_judge(price, high_20, pct, turnover):
    try:
        if pd.isna(high_20):
            return False, ""
        if price > high_20 * 0.95 and pct < -6 and turnover > 15:
            return True, "高位爆量阴线，游资出货"
        if price > high_20 and abs(pct) < 3 and turnover > 12:
            return True, "机构滞涨，分批止盈"
        return False, ""
    except:
        return False, ""

def trend_strategy(ma5, ma10, ma20):
    if pd.isna(ma5) or pd.isna(ma10) or pd.isna(ma20):
        return 0
    return 2 if (ma5 > ma10 > ma20) else 0

def volume_strategy(vol_latest, vol_ma5, turnover_latest):
    if pd.isna(vol_latest) or pd.isna(vol_ma5) or pd.isna(turnover_latest):
        return 0
    return 2 if (vol_latest > vol_ma5 and turnover_latest > 3) else 0

def breakthrough_strategy(price, high_20):
    if pd.isna(price) or pd.isna(high_20):
        return 0
    return 2 if (price > high_20) else 0

def wave_strategy(pct):
    if pd.isna(pct):
        return 0
    return 1 if (abs(pct) < 5) else 0

def fund_flow_strategy(main_inflow):
    if pd.isna(main_inflow):
        return 0
    return 2 if (main_inflow > 0) else 0

def multi_factor_strategy(price, pre_price, vol, pct):
    if any(pd.isna(x) for x in [price, pre_price, vol, pct]):
        return 0
    return 3 if (price > pre_price and vol > 0 and pct > 0) else 0
