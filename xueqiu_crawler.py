# -*- coding: utf-8 -*-
"""
雪球 (Xueqiu) 组合数据抓取
需要 cookies.json 中的 xueqiu.cookie 配置才可获取真实数据
"""
import json, os, time, re
import requests as req

COOKIE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cookies.json")

def _get_xueqiu_cookie():
    """从 cookies.json 读取雪球 cookie"""
    if not os.path.exists(COOKIE_FILE):
        return None
    try:
        with open(COOKIE_FILE, "r", encoding="utf-8-sig") as f:
            cfg = json.load(f)
        return cfg.get("xueqiu", {}).get("cookie", "")
    except:
        return None

def has_cookie():
    """检查是否有配置雪球 cookie"""
    c = _get_xueqiu_cookie()
    return bool(c and len(c) > 20)

def fetch_combo_holdings(combo_id):
    """
    获取雪球组合的实时持仓
    接口: https://xueqiu.com/cubes/stock/list.json
    """
    cookie = _get_xueqiu_cookie()
    if not cookie:
        return None
    
    url = f"https://xueqiu.com/cubes/stock/list.json?cube_symbol={combo_id}&page=1&size=100"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Cookie": cookie,
        "Referer": f"https://xueqiu.com/P/{combo_id}",
        "Origin": "https://xueqiu.com",
    }
    
    try:
        # 先访问首页获取 token（部分接口需要）
        sess = req.Session()
        sess.headers.update(headers)
        sess.get(f"https://xueqiu.com/P/{combo_id}", timeout=2)
        time.sleep(0.2)
        
        # 获取持仓
        r = sess.get(url, timeout=3)
        if r.status_code != 200:
            print(f"雪球接口返回 {r.status_code}")
            return None
        
        data = r.json()
        stocks = data.get("stocks", data.get("data", []))
        if not stocks:
            return None
        
        result = []
        for s in stocks:
            result.append({
                "stock_code": str(s.get("stockSymbol", s.get("code", "")))[:6],
                "stock_name": s.get("stockName", s.get("name", "")),
                "weight": float(s.get("weight", s.get("proportion", 0))) / 100,
                "price": float(s.get("current", s.get("price", 0))),
                "pct": float(s.get("percent", s.get("pct", 0))),
            })
        return result
    except Exception as e:
        print(f"获取雪球组合 {combo_id} 失败: {e}")
        return None

def fetch_combo_info(combo_id):
    """获取组合基本信息"""
    cookie = _get_xueqiu_cookie()
    if not cookie:
        return None
    
    url = f"https://xueqiu.com/cubes/info.json?cube_symbol={combo_id}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Cookie": cookie,
        "Referer": f"https://xueqiu.com/P/{combo_id}",
    }
    
    try:
        r = req.get(url, headers=headers, timeout=2)
        if r.status_code == 200:
            return r.json()
    except:
        pass
    return None

def fetch_combo_rebalancing(combo_id, count=10):
    """获取组合调仓记录"""
    cookie = _get_xueqiu_cookie()
    if not cookie:
        return None
    
    url = f"https://xueqiu.com/cubes/rebalancing/history.json?cube_symbol={combo_id}&count={count}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Cookie": cookie,
        "Referer": f"https://xueqiu.com/P/{combo_id}",
    }
    
    try:
        r = req.get(url, headers=headers, timeout=2)
        if r.status_code == 200:
            return r.json().get("rebalancings", [])
    except:
        pass
    return None



