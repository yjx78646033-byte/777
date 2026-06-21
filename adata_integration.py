# -*- coding: utf-8 -*-
"""
adata 数据源集成模块 v2 — 修正版 API 路径
"""
import logging
logger = logging.getLogger(__name__)

try:
    import adata
    ADATA_AVAILABLE = True
except ImportError:
    ADATA_AVAILABLE = False

import pandas as pd


def _to_dict(df):
    """safe to_dict with NaN handling"""
    if df is None or (hasattr(df, "empty") and df.empty) or not hasattr(df, "to_dict"):
        return None
    try:
        return df.to_dict("records")
    except:
        return None


# ========== 一、热门股票排行 ==========
def get_hot_stocks(source="east"):
    if not ADATA_AVAILABLE:
        return None
    try:
        df = adata.sentiment.hot.pop_rank_100_east() if source == "east" else adata.sentiment.hot.pop_rank_100_ths()
        if hasattr(df, "empty") and df.empty:
            return None
        return _to_dict(df)
    except Exception as e:
        logger.warning(f"获取热门股票失败: {e}")
        return None


# ========== 二、北向资金（修正 API 路径）==========
def get_north_flow():
    """北向资金历史数据：用 adata.sentiment.north.north_flow()"""
    if not ADATA_AVAILABLE:
        return None
    try:
        # 正确路径：adata.sentiment.north 是 NorthFlow 实例
        df = adata.sentiment.north.north_flow()
        if hasattr(df, "empty") and df.empty:
            return None
        
        # 标准化列名：trade_date -> date, net_hgt -> north_net_flow
        records = _to_dict(df)
        if records:
            for r in records:
                if "trade_date" in r and "date" not in r:
                    r["date"] = r.pop("trade_date")
                if "net_hgt" in r and "north_net_flow" not in r:
                    r["north_net_flow"] = r.pop("net_hgt")
                if "net_sgt" in r:
                    r.setdefault("north_net_flow", 0)
                    r["north_net_flow"] += r.get("net_sgt", 0)
            return records
        return None
    except Exception as e:
        logger.warning(f"获取北向资金失败: {e}")
        return None


# ========== 三、概念板块行情（修正列名映射）==========
def get_concept_market():
    if not ADATA_AVAILABLE:
        return None
    try:
        df = adata.stock.market.get_market_concept_current_east()
        if hasattr(df, "empty") and df.empty:
            return None
        
        records = _to_dict(df)
        if records:
            # 映射 column -> concept_name, change -> change_pct
            for r in records:
                if "concept_name" not in r:
                    # 从 index_code 猜测名称（去掉 BK 前缀的数字代码）
                    r.setdefault("concept_name", r.get("index_code", ""))
                if "change_pct" not in r and "change" in r:
                    r["change_pct"] = r.pop("change")
            return records
        return None
    except Exception as e:
        logger.warning(f"获取概念板块行情失败: {e}")
        # 备选：从 THS 获取
        try:
            df2 = adata.stock.market.get_market_concept_current_ths()
            if hasattr(df2, "empty") and not df2.empty:
                return _to_dict(df2)
        except:
            pass
        return None


# ========== 四、个股资金流向 ==========
def get_stock_capital_flow(stock_code, days=10):
    if not ADATA_AVAILABLE:
        return None
    try:
        df = adata.stock.market.get_capital_flow(stock_code=stock_code)
        if hasattr(df, "empty") and df.empty:
            return None
        if hasattr(df, "tail"):
            df = df.tail(days)
        return _to_dict(df)
    except Exception as e:
        logger.warning(f"获取{stock_code}资金流向失败: {e}")
        return None


# ========== 五、全市场实时行情 ==========
def get_market_current():
    if not ADATA_AVAILABLE:
        return None
    try:
        df = adata.stock.market.list_market_current()
        if hasattr(df, "empty") and df.empty:
            return None
        return _to_dict(df)
    except Exception as e:
        logger.warning(f"获取全市场行情失败: {e}")
        return None


# ========== 六、交易日历 ==========
def get_trade_calendar(year=None):
    if not ADATA_AVAILABLE:
        return None
    try:
        df = adata.stock.info.trade_calendar(year=year) if year else adata.stock.info.trade_calendar()
        return _to_dict(df)
    except Exception as e:
        logger.warning(f"获取交易日历失败: {e}")
        return None

# ========== 七、同花顺特色数据 ==========

def get_ths_hot_stocks():
    """同花顺人气榜前100"""
    if not ADATA_AVAILABLE:
        return None
    try:
        df = adata.sentiment.hot.pop_rank_100_ths()
        if hasattr(df, "empty") and df.empty:
            return None
        return _to_dict(df)
    except Exception as e:
        logger.warning(f"获取同花顺人气榜失败: {e}")
        return None

def get_ths_concept_market():
    """同花顺概念板块行情"""
    if not ADATA_AVAILABLE:
        return None
    try:
        df = adata.stock.market.get_market_concept_current_ths()
        if hasattr(df, "empty") and df.empty:
            return None
        return _to_dict(df)
    except Exception as e:
        logger.warning(f"获取同花顺概念板块失败: {e}")
        return None
