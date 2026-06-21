# -*- coding: utf-8 -*-
"""
Cookie 配置管理
支持从 cookies.json 读取用户配置的 cookie，也支持 adata 自动生成
"""
import json
import os

COOKIE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cookies.json")
_cookies = {}

def load_cookies():
    """加载 cookies.json 配置文件"""
    global _cookies
    if os.path.exists(COOKIE_FILE):
        try:
            with open(COOKIE_FILE, "r", encoding="utf-8-sig") as f:
                _cookies = json.load(f)
            return True
        except Exception:
            return False
    return False

def get_cookie(source="xueqiu"):
    """获取指定数据源的 cookie"""
    if not _cookies:
        load_cookies()
    return _cookies.get(source, {}).get("cookie", "")

def has_cookie(source="xueqiu"):
    """检查指定数据源是否配置了 cookie"""
    if not _cookies:
        load_cookies()
    cookie = _cookies.get(source, {}).get("cookie", "")
    return bool(cookie and len(cookie) > 10)

# 自动加载
load_cookies()  # 已自动加载

