# InStock 融合版 - 全市场量化交易系统

融合 **InStock (stock-master)** 的综合量化体系与 **92科比全能力选股系统 (stock_new)** 的实时战场评分功能。

## 功能特性

### 从 stock-master 继承
- **32项技术指标**: MACD, KDJ, BOLL, RSI, WR, CCI, DMI, ATR, OBV, SAR, PSY, ROC, BIAS, VR, TRIX, EMV, MFI 等（基于TA-Lib）
- **20+ K线形态识别**: 锤子线、十字星、晨星、黄昏星、吞噬形态、三白兵、三只乌鸦等（基于TA-Lib）
- **11种选股策略**: 放量上涨、均线多头、回踩年线、突破平台、海龟交易法、停机坪、低ATR成长、高窄旗形等
- **融合评分系统**: 技术指标 + K线形态 + 策略匹配 + 短炒战法的综合评分

### 从 stock_new 继承
- **全市场实时行情**: 基于AKShare的A股实时数据
- **92科比战法评分**: 龙头首阴反包、N字涨停战法、龙回头、首板接力、均线趋势、竞价弱转强
- **情绪周期**: 高潮期/上升期/震荡期/冰点期自动判定
- **龙虎榜**: 明细查询、净买入排行、机构/游资席位识别
- **舆情热度**: 东方财富股吧讨论热度
- **高手追踪**: 雪球组合持仓模拟
- **回测引擎**: 个股历史回测
- **每日快照**: SQLite自动存储

## 项目结构

```
stock-combined/
├── server.py              # 主服务器（Flask）
├── instock_core.py        # 核心模块（指标/形态/策略）
├── static/
│   └── index.html         # 前端界面
├── snapshots.db           # 每日快照数据库
├── master_combos.db       # 高手组合数据库
├── requirements.txt       # 依赖
├── 启动.bat               # 启动脚本
└── README.md
```

## 启动方式

### Windows
双击 `启动.bat`，或运行:
```
python server.py
```

### 手动安装依赖
```
pip install -r requirements.txt
python server.py
```

## 访问地址
打开浏览器访问: http://localhost:5000

## API 接口

| 接口 | 说明 |
|------|------|
| GET /api/stocks | 全市场股票评分数据 |
| GET /api/stocks/top?n=30&min=7 | 评分前N只 |
| GET /api/analysis?code=600519 | 个股深度分析（指标+形态+策略） |
| GET /api/backtest?code=600519&days=30 | 个股回测 |
| GET /api/lhb?date=2024-01-01 | 龙虎榜 |
| GET /api/master/list | 高手组合列表 |
| GET /api/sentiment?code=600519 | 舆情热度 |
| GET /api/market/phase | 市场情绪周期 |

## 技术栈
- Flask (Web框架)
- AKShare (数据源)
- TA-Lib (技术指标)
- Pandas / NumPy (数据分析)
- SQLite (数据存储)
