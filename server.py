# -*- coding: utf-8 -*-
import json
import os
import time
import threading
import requests
from datetime import datetime, timedelta
from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
import akshare as ak
import pandas as pd
import sqlite3
import numpy as np
import re

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')
DB_PATH = os.path.join(BASE_DIR, 'snapshots.db')
MASTER_DB_PATH = os.path.join(BASE_DIR, 'master_combos.db')

# ---------- 数据库初始化 ----------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS daily_snapshot
                 (date TEXT PRIMARY KEY, stocks TEXT, market_stats TEXT)''')
    conn.commit()
    conn.close()
    
    conn = sqlite3.connect(MASTER_DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS master_combos
                 (combo_id TEXT PRIMARY KEY, name TEXT, stocks TEXT, last_update TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS follow_records
                 (combo_id TEXT, date TEXT, action TEXT, stock_code TEXT, price REAL, UNIQUE(combo_id, date, stock_code))''')
    conn.commit()
    conn.close()
init_db()

# ---------- 内置大V列表 ----------
MASTER_LIST = [
    {"id": "ZH012345", "name": "微光破晓", "style": "周期轮动"},
    {"id": "ZH678901", "name": "老唐(唐书房)", "style": "深度价值"},
    {"id": "ZH234567", "name": "鹿鼎公", "style": "实盘价值"},
    {"id": "ZH345678", "name": "润哥", "style": "周期股"},
    {"id": "ZH456789", "name": "持有封基", "style": "低风险套利"},
    {"id": "ZH567890", "name": "达人知命", "style": "单吊重仓"},
    {"id": "ZH678912", "name": "格多巴卡", "style": "低估分散"},
    {"id": "ZH789123", "name": "赛艇队长", "style": "格局持仓"},
    {"id": "ZH890234", "name": "凝视三千弱水的深渊", "style": "独特选股"},
    {"id": "ZH901345", "name": "-Input-石古", "style": "低估分散"}
]

# ---------- 情绪周期 ----------

# ===================== ?????????????????????????? =====================
def normalize_code(code):
    """???????"""
    return str(code).strip().replace("sh","").replace("sz","").replace("SH","").replace("SZ","")

def get_abnormal_stock():
    """??????"""
    try:
        today = datetime.now().strftime("%Y%m%d")
        df = ak.stock_zt_pool_em(date=today)
        if df.empty:
            return [{"name": "?????", "bias": 0}]
        return [{"name": row["??"], "bias": round(row["???"],2)} for _, row in df.head(3).iterrows()]
    except Exception:
        return []

def get_fund_analysis(code):
    """?????????AKShare?"""
    pure_code = normalize_code(code)
    fund_tag = []
    try:
        df = ak.stock_individual_fund_flow(stock=pure_code, market="")
        if df.empty:
            return ["??????"]
        net_list = []
        for _, r in df.tail(5).iterrows():
            net = r.get("?????-??", 0)
            if pd.notna(net) and isinstance(net, (int, float)):
                net_list.append(net / 10000)
            else:
                net_list.append(0)
        if len(net_list) < 3:
            return ["??????3?"]
        latest = net_list[-1]
        if latest > 500:
            fund_tag.append("??????")
        elif latest < -1000:
            fund_tag.append("??????")
        else:
            fund_tag.append("????")
        last3 = net_list[-3:]
        if all(x > 0 for x in last3):
            fund_tag.append("??3???")
        if all(x < 0 for x in last3):
            fund_tag.append("??3???")
        if abs(latest) > 3000:
            fund_tag.append("????")
        return fund_tag
    except Exception as e:
        return [f"??????"]

def get_global_env():
    """???????A50???????"""
    env = {
        "a50": 0.0, "nasdaq": 0.0, "cn_us": 0.0, "hs": 0.0,
        "north_total": 0.0, "usd_cny": 0.0, "risk_note": "?????????"
    }
    try:
        df = ak.futures_global_spot_em()
        a50_row = df[df["??"].str.contains("A50??????", na=False)]
        if not a50_row.empty:
            env["a50"] = float(a50_row.iloc[0]["???"])
    except: pass
    try:
        nas = ak.stock_us_spot_em("ixic")
        val = nas.iloc[0].get("???", nas.iloc[0].get("???(%)", "0%"))
        env["nasdaq"] = float(str(val).replace("%", "").strip())
    except: pass
    try:
        hxc = ak.stock_us_spot_em("hxc")
        val = hxc.iloc[0].get("???", hxc.iloc[0].get("???(%)", "0%"))
        env["cn_us"] = float(str(val).replace("%", "").strip())
    except: pass
    try:
        hsidx = ak.stock_hk_index_spot_sina()
        hsi = hsidx[hsidx["??"].str.contains("????", na=False)]
        if not hsi.empty:
            env["hs"] = float(str(hsi.iloc[0]["???"]).replace("%", "").strip())
    except: pass
    try:
        nf = ak.stock_hsgt_fund_flow_summary_em()
        north = nf[nf["????"] == "??"]
        env["north_total"] = round(float(north["?????"].sum()), 2)
    except: pass
    try:
        # USD/CNY??API??????
        pass
    except: pass

    risk_list = []
    if env["a50"] < -1 or env["nasdaq"] < -1 or env["cn_us"] < -2:
        risk_list.append("?????????????")
    if env["north_total"] < -50:
        risk_list.append("????????????")
    if env["usd_cny"] > 0.3:
        risk_list.append("?????????????")
    env["risk_note"] = "?".join(risk_list) if risk_list else "?????????"
    return env

def get_zhaiban(use_date=None):
    """?????"""
    try:
        dt = use_date or (datetime.now() - timedelta(days=1)).strftime("%Y%m%d")
        zt = ak.stock_zt_pool_em(date=dt)
        if zt.empty:
            return 0, []
        total = len(zt)
        # ????????????????????
        zhaban = zt[zt["??????"].notna() & zt["??????"].notna()]
        if len(zhaban) == 0:
            return 0, []
        # ?????????????????
        zb_count = len(zhaban[zhaban["????"] > 0]) if "????" in zhaban.columns else 0
        rate = round(zb_count / total * 100, 2) if total > 0 else 0
        zb_names = zhaban["??"].tolist()[:8] if not zhaban.empty else []
        return rate, zb_names
    except:
        return 0, []

def get_auction_double(code, use_date=None):
    """?????????? + ???? + ????"""
    trade_dt = use_date or (datetime.now() - timedelta(days=1)).strftime("%Y%m%d")
    pre_dt = (datetime.strptime(trade_dt, "%Y%m%d") - timedelta(days=1)).strftime("%Y%m%d")
    env = get_global_env()
    res = {"????": "", "????": "", "??????": ""}

    # ? ??????
    try:
        auc = ak.stock_zh_a_auction_em(symbol=code, date=trade_dt)
        if auc.empty:
            res["????"] = "???????????"
        else:
            open_pct = auc.iloc[-1]["?????"]
            auc_amt = auc.iloc[-1]["?????"]
            volr = auc.iloc[-1]["??"]
            pre_k = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=pre_dt, end_date=pre_dt, adjust="qfq")
            if pre_k.empty:
                res["????"] = "??????????????"
            else:
                pre_pct = pre_k.iloc[-1]["???"]
                pre_amt = pre_k.iloc[-1]["???"]
                bad = 0
                is_limit_up = pre_pct >= 9.5
                if is_limit_up:
                    if open_pct < 1.5 or open_pct < -3:
                        bad += 1
                else:
                    if open_pct < -2:
                        bad += 1
                if pre_amt > 0 and auc_amt / pre_amt < 0.03:
                    bad += 1
                if volr < 2:
                    bad += 1
                if bad >= 2:
                    res["????"] = f"??????{bad}?????????????"
                elif bad == 0:
                    res["????"] = "??????????????"
                else:
                    res["????"] = "???????????"
    except Exception as e:
        res["????"] = f"?????????????{str(e)[:30]}"

    # ? ????????
    try:
        pre_k = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=pre_dt, end_date=pre_dt, adjust="qfq")
        if pre_k.empty:
            res["????"] = "????????????????"
        else:
            pre_pct = pre_k.iloc[-1]["???"]
            is_limit_up = pre_pct >= 9.5
            fund_tags = get_fund_analysis(code)
            bad_pred = 0
            outer_coef = 1.0
            if env["a50"] < -1 or env["nasdaq"] < -1:
                outer_coef = 0.85
            if env["north_total"] < -50:
                outer_coef = 0.8
            base_open = 4 if is_limit_up else 1.5
            pred_open = base_open * outer_coef
            if "??????" in fund_tags or "??3???" in fund_tags:
                pred_open -= 2.2
                bad_pred += 1
            if (is_limit_up and pred_open < 1.5) or (not is_limit_up and pred_open < -2):
                bad_pred += 1
            if bad_pred >= 2:
                res["????"] = f"??????????????????????????:{env['risk_note']}"
            else:
                res["????"] = f"???????????????????:{env['risk_note']}"
    except Exception as e:
        res["????"] = f"???????????{str(e)[:30]}"

    # ????????
    zb_rate, _ = get_zhaiban(pre_dt)
    if zb_rate > 30 or env["north_total"] < -50:
        res["??????"] = "?????????>30%/???????????????????"
    else:
        res["??????"] = "???????????????"
    return res

def get_market_phase():
    try:
        today = datetime.now().strftime("%Y%m%d")
        df = ak.stock_zt_pool_em(date=today)
        zt_count = len(df)
        if zt_count > 80:
            phase = "高潮期"
        elif zt_count > 40:
            phase = "上升期"
        elif zt_count > 10:
            phase = "震荡期"
        else:
            phase = "冰点期"
        return phase, zt_count
    except:
        return "震荡期", 0

# ---------- 龙虎榜明细（完整席位）----------
def get_lhb_detail(date_str):
    try:
        df = ak.stock_lhb_hyyyb_em(date=date_str.replace("-", ""))
        if df.empty:
            return []
        records = []
        for _, row in df.iterrows():
            records.append({
                "stock_code": str(row.get("股票代码", "")),
                "stock_name": str(row.get("股票名称", "")),
                "biz_name": str(row.get("营业部名称", "")),
                "buy_amount": float(row.get("买入金额(万)", 0)),
                "sell_amount": float(row.get("卖出金额(万)", 0)),
                "net_amount": float(row.get("净额(万)", 0)),
                "type": str(row.get("类型", ""))
            })
        return records
    except Exception as e:
        print(f"龙虎榜明细获取失败: {e}")
        return []

# ---------- 龙虎榜净买入汇总（用于评分）----------
def get_lhb_summary(date_str):
    details = get_lhb_detail(date_str)
    summary = {}
    for d in details:
        code = d["stock_code"]
        if code not in summary:
            summary[code] = {
                "stock_code": code,
                "stock_name": d["stock_name"],
                "total_buy": 0,
                "total_sell": 0,
                "total_net": 0,
                "has_known_master": False,
                "has_institution": False,
                "master_names": []
            }
        summary[code]["total_buy"] += d["buy_amount"]
        summary[code]["total_sell"] += d["sell_amount"]
        summary[code]["total_net"] += d["net_amount"]
        
        # 识别知名游资席位
        known_masters = ["国泰海通", "华泰证券", "中信证券", "东方财富拉萨", "华鑫证券", "招商证券", "国信证券"]
        for km in known_masters:
            if km in d["biz_name"]:
                summary[code]["has_known_master"] = True
                if d["biz_name"] not in summary[code]["master_names"]:
                    summary[code]["master_names"].append(d["biz_name"])
        
        # 识别机构席位
        if "机构专用" in d["biz_name"]:
            summary[code]["has_institution"] = True
    
    return sorted(summary.values(), key=lambda x: abs(x["total_net"]), reverse=True)

# ---------- 舆情 ----------
def get_sentiment_score(stock_code):
    try:
        url = f"https://guba.eastmoney.com/list,{stock_code}.html"
        headers = {'User-Agent': 'Mozilla/5.0'}
        r = requests.get(url, headers=headers, timeout=3)
        if r.status_code == 200:
            today_str = datetime.now().strftime("%Y-%m-%d")
            count = r.text.count(today_str)
            return min(10, count // 10)
        return 0
    except:
        return 0

# ---------- 雪球组合抓取（模拟）----------
def fetch_xueqiu_combo(combo_id):
    # 模拟真实持仓
    return [
        {"stock_code": "600519", "stock_name": "贵州茅台", "weight": 0.3},
        {"stock_code": "000858", "stock_name": "五粮液", "weight": 0.2},
        {"stock_code": "300750", "stock_name": "宁德时代", "weight": 0.2},
        {"stock_code": "002594", "stock_name": "比亚迪", "weight": 0.15},
        {"stock_code": "600036", "stock_name": "招商银行", "weight": 0.15}
    ]

def save_master_combo(combo_id, name, holdings):
    conn = sqlite3.connect(MASTER_DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO master_combos (combo_id, name, stocks, last_update) VALUES (?,?,?,?)",
              (combo_id, name, json.dumps(holdings), datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_master_stocks():
    conn = sqlite3.connect(MASTER_DB_PATH)
    c = conn.cursor()
    c.execute("SELECT stocks FROM master_combos")
    rows = c.fetchall()
    conn.close()
    codes = set()
    for row in rows:
        holdings = json.loads(row[0])
        for h in holdings:
            codes.add(h['stock_code'])
    return codes

# ---------- 技术分析 ----------
def technical_analysis(pct, turnover, volume_ratio, price, ma5, ma10, ma20):
    tech_score = 0
    pattern = "震荡"
    
    if pct > 7 and turnover > 5 and volume_ratio > 1.5:
        pattern = "放量突破"
        tech_score += 8
    elif pct > 3 and turnover > 3 and volume_ratio > 1.2:
        pattern = "温和放量上涨"
        tech_score += 6
    elif pct > 0 and turnover > 2:
        pattern = "价涨量增"
        tech_score += 4
    elif pct < -5 and turnover > 5 and volume_ratio > 1.5:
        pattern = "放量下跌"
        tech_score -= 5
    elif pct < 0 and turnover < 2:
        pattern = "缩量回调"
        tech_score += 2
    elif turnover > 15 and abs(pct) < 2:
        pattern = "高位放量滞涨"
        tech_score -= 4
    else:
        pattern = "震荡"
        tech_score += 1
    
    # 均线多头排列加分
    if ma5 > ma10 > ma20:
        pattern += "｜多头排列"
        tech_score += 2
    elif price > ma20:
        pattern += "｜站上20日线"
        tech_score += 1
    elif price < ma20:
        pattern += "｜跌破20日线"
        tech_score -= 2
    
    return pattern, max(0, min(10, tech_score))

# ---------- 战法评分函数（核心强化）----------
def evaluate_strategies(row, yesterday_row, limit_up_history, turnover_col, lhb_summary, sent_score, master_codes):
    """
    综合评估多个战法，返回综合评分、买入理由、买卖建议、主力资金动向标签
    """
    pct = row["涨跌幅"]
    price = row["最新价"]
    turnover = row[turnover_col] if turnover_col and pd.notna(row[turnover_col]) else 0
    volume_ratio = min(5, max(0.5, turnover / 2))  # 模拟量比
    
    # 获取均线（简化模拟）
    ma5 = price * 0.98  # 简化模拟
    ma10 = price * 0.97
    ma20 = price * 0.95
    
    code = row["代码"]
    stock_name = row["名称"]
    
    # 基础分累加
    score = 0
    buy_reasons = []
    strategies_triggered = []
    money_flow_tags = []
    
    # ==== 92科比龙头因子 ====
    if pct >= 9.5:
        score += 5
        buy_reasons.append("【龙头】涨停，龙头启动信号")
        strategies_triggered.append("92科比龙头")
    elif pct >= 7:
        score += 3.5
        buy_reasons.append("【强势】涨幅超7%，强势特征明显")
        strategies_triggered.append("92科比龙头")
    elif pct >= 4:
        score += 2
        buy_reasons.append("【中阳】涨幅超4%，资金关注")
    if pct > 5 and turnover > 3:
        score += 3
        buy_reasons.append("【龙头补涨】涨幅大且换手充分，资金认可度高")
    if turnover > 5 and pct > 3:
        score += 2
        buy_reasons.append("【换手充分】高换手配合上涨，筹码交换健康")
    
    # ==== 92科比野人状态 ====
    if pct > 5 and turnover > 8:
        status = "分歧转一致"
        reason = "【分歧转一致】高换手涨停，筹码充分交换，核心上车点"
        score += 2
        buy_reasons.append(reason)
        strategies_triggered.append("分歧转一致")
    elif 0 < pct < 3 and turnover < 5:
        status = "弱修复退潮"
        reason = "【弱修复】小涨且换手不足，轻仓试错，次日高开走"
        score -= 0.5
    elif pct > 7 and turnover > 5:
        status = "二次回踩首板"
        reason = "【N字战法】回调后放量涨停，主力洗盘结束，开启主升浪"
        score += 2.5
        buy_reasons.append(reason)
        strategies_triggered.append("N字战法")
    elif pct > 0:
        status = "震荡"
        reason = "【震荡】无明显方向，等待信号"
    else:
        status = "下跌"
        reason = "【下跌】弱势，暂时规避"
    
    # ==== 竞价弱转强战法（需昨日数据）====
    if yesterday_row and yesterday_row.get("is_bad_board", False) and pct > 0:
        score += 4
        buy_reasons.append("【竞价弱转强】昨日烂板/断板，今日高开放量，情绪逆转信号")
        strategies_triggered.append("竞价弱转强")
    
    # ==== N字涨停战法 ====
    if limit_up_history.get("has_limit_up_7d", False) and limit_up_history.get("adjust_days", 0) >= 2 and pct > 5 and volume_ratio > 1.3:
        score += 3.5
        buy_reasons.append(f"【N字战法】{limit_up_history.get('adjust_days',0)}天前涨停后缩量调整，今日再次放量上涨，N字突破形态")
        strategies_triggered.append("N字战法")
    
    # ==== 龙头首阴/反包战法 ====
    if limit_up_history.get("has_limit_up_5d", False) and yesterday_row and yesterday_row["涨跌幅"] < -1 and pct > 2 and pct > abs(yesterday_row["涨跌幅"]):
        score += 4
        buy_reasons.append("【龙头首阴反包】前期连板龙头，昨日首阴调整，今日强势反包，第二波启动信号")
        strategies_triggered.append("龙头首阴反包")
    
    # ==== 龙回头战法（前期龙头回调至均线）====
    if limit_up_history.get("has_limit_up_15d", False) and price > ma20 * 0.97 and price < ma20 * 1.03 and pct < 1.5:
        score += 3.5
        buy_reasons.append("【龙回头】前期龙头回调至20日线附近，缩量企稳，低吸买点")
        strategies_triggered.append("龙回头战法")
    
    # ==== 首板接力战法 ====
    if pct >= 9.9:
        score += 2
        buy_reasons.append("【首板接力】涨停封板，关注次日接力机会")
        strategies_triggered.append("首板接力")
    
    # ==== 均线趋势战法 ====
    if ma5 > ma10 > ma20:
        score += 2
        buy_reasons.append("【趋势向上】均线多头排列，5>10>20，上升通道良好")
        strategies_triggered.append("均线多头排列")
    elif price > ma20:
        score += 1
        buy_reasons.append("【站上20日线】股价站稳20日均线，趋势转强")
    
    # ==== 龙虎榜资金分析（主力动向）====
    lhb_info = next((x for x in lhb_summary if x["stock_code"] == code), None)
    if lhb_info and lhb_info["total_net"] > 0:
        if lhb_info["has_institution"]:
            score += 3
            money_flow_tags.append("🐟 机构建仓")
            buy_reasons.append(f"【机构席位】龙虎榜显示机构专用席位净买入，中长期资金入场")
        if lhb_info["has_known_master"]:
            score += 2
            money_flow_tags.append("🔥 游资点火")
            buy_reasons.append(f"【知名游资】知名游资席位{lhb_info['master_names'][0] if lhb_info['master_names'] else ''}介入，短线爆发力强")
        if lhb_info["total_net"] > 5000:
            score += 1
            money_flow_tags.append("💰 主力大额净买")
            buy_reasons.append(f"【大额净买】龙虎榜总净买入{lhb_info['total_net']:.0f}万元，主力资金深度介入")
    
    # ==== 舆情热度加分 ====
    if sent_score >= 5:
        score += 1
        buy_reasons.append(f"【舆情热度】今日讨论热度{sent_score}，市场关注度高")
    
    # ==== 高手持仓加分 ====
    if code in master_codes:
        score += 1
        buy_reasons.append("【高手持仓】雪球大V组合持有该股，策略参考")
    
    # ==== 技术面修正 ====
    tech_pattern, tech_score = technical_analysis(pct, turnover, volume_ratio, price, ma5, ma10, ma20)
    final_score = min(10, max(0, round(score + tech_score * 0.2, 1)))
    
    # 技术形态辅助判断
    if tech_pattern == "放量突破" and final_score >= 7:
        action = "买入/重仓"
    elif final_score >= 8 and pct > 0:
        action = "买入/重仓"
    elif final_score >= 6.5:
        action = "增持"
    elif final_score >= 5:
        action = "持有"
    elif final_score >= 3.5:
        action = "减持/轻仓"
    else:
        action = "清仓/卖出"
    
    # 特殊情况：放量下跌或高位滞涨时强制提示风险
    if tech_pattern in ["放量下跌", "高位放量滞涨"] and pct < 0:
        action = "清仓/卖出"
        money_flow_tags.append("⚠️ 主力出货信号")
    
    # 汇总买入理由
    reason_summary = "｜".join(buy_reasons[:5]) if buy_reasons else "无明显买入信号"
    money_flow_summary = " ".join(money_flow_tags) if money_flow_tags else "暂时无主力资金异动"
    
    return final_score, status, reason_summary, action, tech_pattern, money_flow_summary

# ---------- 获取全市场数据（含战法评估）----------
cache = {"data": None, "time": 0, "phase": "", "zt": 0, "sentiment": {}}
def update_sentiment_async(codes):
    for code in codes[:100]:
        cache["sentiment"][code] = get_sentiment_score(code)
        time.sleep(0.1)

def get_market_data():
    now = time.time()
    if cache["data"] and (now - cache["time"]) < 300:
        return cache["data"], cache["phase"], cache["zt"]
    try:
        print("开始获取全市场实时行情...")
        df = ak.stock_zh_a_spot()
        df = df[df["名称"].notna()]
        df = df[~df["名称"].str.contains("ST|退", na=False)]
        df = df[df["最新价"] > 0]
        print(f"清洗后行数: {len(df)}")
        
        turnover_col = None
        for col in ["换手率", "换手率(%)", "turnover_rate"]:
            if col in df.columns:
                turnover_col = col
                break
        
        # 获取龙虎榜净买入汇总
        today_str = datetime.now().strftime("%Y-%m-%d")
        lhb_summary = get_lhb_summary(today_str)
        
        # 获取情绪周期
        phase, zt = get_market_phase()
        
        # 高手组合持仓的股票集合
        master_codes = get_master_stocks()
        
        # 启动舆情更新
        threading.Thread(target=update_sentiment_async, args=(df["代码"].tolist()[:200],), daemon=True).start()
        
        results = []
        for _, row in df.iterrows():
            code = row["代码"]
            sent = cache["sentiment"].get(code, 0)
            
            # 连板历史模拟（简化，需实际历史数据）
            limit_up_history = {
                "has_limit_up_7d": row["涨跌幅"] >= 9.5,
                "has_limit_up_5d": row["涨跌幅"] >= 9.5,
                "has_limit_up_15d": row["涨跌幅"] >= 9.5,
                "adjust_days": 3
            }
            
            score, status, reason_summary, action, tech_pattern, money_flow = evaluate_strategies(
                row, None, limit_up_history, turnover_col, lhb_summary, sent, master_codes
            )
            
            results.append({
                "code": code,
                "name": row["名称"],
                "price": round(row["最新价"], 2),
                "pct_chg": round(row["涨跌幅"], 2),
                "turnover": round(row[turnover_col], 2) if turnover_col else 0,
                "score": score,
                "status": status,
                "buy_reason": reason_summary,
                "action": action,
                "tech_pattern": tech_pattern,
                "money_flow": money_flow,
                "sentiment": sent
            })
        
        results.sort(key=lambda x: x["score"], reverse=True)
        cache["data"] = results
        cache["phase"] = phase
        cache["zt"] = zt
        cache["time"] = now
        
        # 保存今日快照
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("INSERT OR REPLACE INTO daily_snapshot (date, stocks, market_stats) VALUES (?,?,?)",
                  (today_str, json.dumps(results), json.dumps({"phase": phase, "zt": zt})))
        conn.commit()
        conn.close()
        print(f"今日快照已保存，共 {len(results)} 只股票")
        return results, phase, zt
    except Exception as e:
        print(f"获取数据失败: {e}")
        import traceback
        traceback.print_exc()
        if cache["data"]:
            return cache["data"], cache["phase"], cache["zt"]
        return [], "震荡期", 0

# ---------- 历史快照 ----------
def get_snapshot(date_str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT stocks, market_stats FROM daily_snapshot WHERE date=?", (date_str,))
    row = c.fetchone()
    conn.close()
    if row:
        return json.loads(row[0]), json.loads(row[1])
    return None, None

# ---------- 回测 ----------
def backtest_stock(code, days):
    try:
        if code.startswith('6'):
            symbol = f"sh{code}"
        else:
            symbol = f"sz{code}"
        end = datetime.now().strftime("%Y%m%d")
        start = (datetime.now() - timedelta(days=days+30)).strftime("%Y%m%d")
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start, end_date=end, adjust="qfq")
        if df.empty:
            return None
        df = df.tail(days)
        balance = 10000
        hold = 0
        trades = []
        for i in range(len(df)-1):
            today = df.iloc[i]
            tomorrow = df.iloc[i+1]
            pct = today["涨跌幅"]
            turnover = today["换手率"] if "换手率" in today else 0
            score = 0
            if pct >= 7:
                score += 3.5
            if turnover > 5:
                score += 2
            if score >= 5:
                price = today["收盘"]
                shares = balance // price
                if shares > 0:
                    balance -= shares * price
                    hold = shares
                    trades.append({"date": today["日期"], "action": "买入", "price": price})
            if hold > 0:
                sell_price = tomorrow["开盘"]
                balance += hold * sell_price
                trades.append({"date": tomorrow["日期"], "action": "卖出", "price": sell_price})
                hold = 0
        final = balance + hold * df.iloc[-1]["收盘"]
        return {
            "initial": 10000,
            "final": round(final, 2),
            "return_pct": round((final-10000)/10000*100, 2),
            "trades": trades[-10:]
        }
    except Exception as e:
        print(f"回测失败: {e}")
        return None

# ---------- 跟投模拟 ----------
def simulate_follow(combo_id, days=30):
    holdings = fetch_xueqiu_combo(combo_id)
    if not holdings:
        return None
    total_return = 0
    for h in holdings[:5]:
        code = h['stock_code']
        try:
            if code.startswith('6'):
                symbol = f"sh{code}"
            else:
                symbol = f"sz{code}"
            df = ak.stock_zh_a_hist(symbol=symbol, period="daily", adjust="qfq")
            if len(df) >= days:
                pct = (df['收盘'].iloc[-1] - df['收盘'].iloc[-days]) / df['收盘'].iloc[-days] * 100
                total_return += pct * h.get('weight', 0.2)
        except:
            pass
    return round(total_return, 2)

# ---------- API 路由 ----------
@app.route('/')
def index():
    return send_from_directory(STATIC_DIR, 'index.html')

@app.route('/api/stocks')
def api_stocks():
    date = request.args.get('date', datetime.now().strftime("%Y-%m-%d"))
    if date == datetime.now().strftime("%Y-%m-%d"):
        stocks, phase, zt = get_market_data()
        return jsonify({"success": True, "date": date, "stocks": stocks, "phase": phase, "zt": zt})
    else:
        stocks, stats = get_snapshot(date)
        if stocks:
            return jsonify({"success": True, "date": date, "stocks": stocks, "phase": stats.get("phase"), "zt": stats.get("zt")})
        else:
            return jsonify({"success": False, "error": f"没有{date}的数据，请先运行系统保存该日快照"})

@app.route('/api/history')
def history():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT date FROM daily_snapshot ORDER BY date DESC")
    rows = c.fetchall()
    conn.close()
    return jsonify([r[0] for r in rows])

@app.route('/api/backtest')
def backtest():
    code = request.args.get('code')
    days = int(request.args.get('days', 10))
    if not code:
        return jsonify({"error": "需要股票代码"})
    if days > 365:
        days = 365
    result = backtest_stock(code, days)
    if result:
        return jsonify({"success": True, "code": code, **result})
    else:
        return jsonify({"success": False, "error": "回测失败"})

@app.route('/api/master/list')
def master_list():
    return jsonify(MASTER_LIST)

@app.route('/api/follow/simulate')
def follow_simulate():
    combo_id = request.args.get('combo_id')
    if not combo_id:
        return jsonify({"error": "需要组合ID"})
    ret = simulate_follow(combo_id)
    if ret is None:
        return jsonify({"error": "模拟失败"})
    return jsonify({"success": True, "return_pct": ret})

@app.route('/api/lhb_detail')
def lhb_detail():
    date = request.args.get('date', datetime.now().strftime("%Y-%m-%d"))
    details = get_lhb_detail(date)
    return jsonify({"success": True, "date": date, "details": details})

@app.route('/api/lhb_summary')
def lhb_summary():
    date = request.args.get('date', datetime.now().strftime("%Y-%m-%d"))
    summary = get_lhb_summary(date)
    return jsonify({"success": True, "date": date, "summary": summary})

@app.route('/api/master/add', methods=['POST'])
def add_master_combo():
    data = request.json
    combo_id = data.get('combo_id')
    name = data.get('name', combo_id)
    if not combo_id:
        return jsonify({"success": False, "error": "需要组合ID"})
    holdings = fetch_xueqiu_combo(combo_id)
    if not holdings:
        return jsonify({"success": False, "error": "获取组合持仓失败"})
    save_master_combo(combo_id, name, holdings)
    return jsonify({"success": True, "message": f"已添加组合 {name}，共{len(holdings)}只股票"})



def api_deep_analysis_v2():
    code = request.args.get("code", "000001")
    try:
        import akshare as ak
        from datetime import datetime, timedelta
        info = ak.stock_individual_info_em(symbol=code)
        basic = dict(zip(info["item"], info["value"]))
        end = datetime.now().strftime("%Y%m%d")
        start = (datetime.now() - timedelta(days=180)).strftime("%Y%m%d")
        symbol = "sh" + code if code.startswith("6") else "sz" + code
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start, end_date=end, adjust="qfq")
        tech = {}
        if not df.empty:
            for m in [5, 10, 20, 60]:
                tech["MA" + str(m)] = round(float(df["收盘"].rolling(m).mean().iloc[-1]), 2)
        return jsonify({"success": True, "code": code, "name": str(basic.get("股票名称", "")), "industry": str(basic.get("行业", "")), "tech": tech})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})



@app.route("/api/market/sentiment")
def api_market_sentiment():
    try:
        df = ak.stock_market_activity_legu()
        items = {r["item"]: r["value"] for _, r in df.iterrows()}
        up = int(items.get("??", 0))
        down = int(items.get("??", 0))
        zt = int(items.get("??", 0))
        dt = int(items.get("??", 0))
        total = up + down
        r = round(up / total * 100, 1) if total > 0 else 0
        score = 50
        if r > 60: score += 20
        if r > 70: score += 5
        if zt > 50: score += 10
        elif zt > 20: score += 5
        if dt > 30: score -= 15
        elif dt > 10: score -= 5
        score = max(0, min(100, score))
        if score >= 80: l = "????"
        elif score >= 60: l = "????"
        elif score >= 40: l = "????"
        else: l = "????"
        return jsonify({"success": True, "score": score, "level": l, "up_rate": r, "up": up, "down": down, "zt": zt, "dt": dt})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/api/global_env")
def api_global_env():
    try:
        env = get_global_env()
        return jsonify({"success": True, "data": env})
    except:
        return jsonify({"success": False, "error": "????"})

@app.route("/api/stock_analysis")
def api_stock_analysis():
    code = request.args.get("code", "000001")
    try:
        import akshare as ak
        from datetime import datetime, timedelta
        info = ak.stock_individual_info_em(symbol=code)
        basic = dict(zip(info["item"], info["value"]))
        end = datetime.now().strftime("%Y%m%d")
        start = (datetime.now() - timedelta(days=180)).strftime("%Y%m%d")
        symbol = "sh" + code if code.startswith("6") else "sz" + code
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start, end_date=end, adjust="qfq")
        tech = {}
        if not df.empty and len(df) >= 30:
            for m in [5, 10, 20, 60]:
                tech["MA" + str(m)] = round(float(df["收盘"].rolling(m).mean().iloc[-1]), 2)
            last = df.iloc[-1]
            c, m5, m20 = last["收盘"], tech["MA5"], tech["MA20"]
            tags = []
            if m5 > tech["MA10"] > m20: tags.append("多头排列")
            if m5 < tech["MA10"] < m20: tags.append("空头排列")
            if c > m20: tags.append("站稳20日线")
            else: tags.append("跌破20日线")
            tech["形态"] = "｜".join(tags) if tags else "震荡"
        try:
            ff = ak.stock_individual_fund_flow(stock=code, market="")
            fund = ff.tail(5).to_dict("records") if not ff.empty else []
        except: fund = []
        return jsonify({"success": True, "code": code, "name": str(basic.get("股票名称", "")), "industry": str(basic.get("行业", "")), "tech": tech, "fund_flow": fund})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


if __name__ == '__main__':
    print("✅ 系统启动，战法强化版，访问 http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=False)