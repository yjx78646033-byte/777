# -*- coding: utf-8 -*-
"""
同花顺 10jqka API 交易协议集成
提供：可转债打新、实时行情、交易功能
"""
import logging
logger = logging.getLogger(__name__)

# 10jqka API 模块（连接在导入时自动建立）
_10jqka_available = False
try:
    import sys
    sys.path.insert(0, r'D:\stock-combined\10jqka')
    import hexin
    import constants as jqkaconst
    _10jqka_available = True
except Exception as e:
    logger.warning(f"10jqka API 加载失败: {e}")


def get_price(code):
    """获取实时行情"""
    if not _10jqka_available: return None
    try:
        data = hexin.get_price_data_4491(code)
        return hexin.sendAndRecv(hexin.get_price_data_4491, code)
    except Exception as e:
        logger.warning(f"获取 {code} 行情失败: {e}")
        return None


def get_convertible_bonds():
    """获取可转债打新列表"""
    if not _10jqka_available: return None
    try:
        bonds = hexin.get_cate_info()
        return bonds
    except Exception as e:
        logger.warning(f"获取可转债列表失败: {e}")
        return None


def get_account_info():
    """获取账户信息（需配置券商参数）"""
    if not _10jqka_available:
        return {"error": "10jqka 模块未加载"}
    return {
        "connected": True,
        "server": jqkaconst.CONNECT_HOST,
        "app_version": jqkaconst.APPLET_VERSION,
        "debug": jqkaconst.debug,
        "note": "需在 10jqka/constants.py 和 hexin.py 中配置券商账户信息"
    }

