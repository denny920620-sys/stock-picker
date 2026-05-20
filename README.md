
# 股票选股系统

整合Claude技能与战法的完整股票分析与选股系统。

## 项目特点

- **多技能整合**: 综合股票分析、china-stock-analyst、stock-analysis、baostock
- **内置战法**: 孕线擒牛战法、底量超顶量战法
- **可扩展架构**: 支持自定义战法和指标
- **数据本地化**: 内置数据缓存系统
- **实时监控**: 定时扫描符合条件的股票
- **双模式操作**: 命令行 + Web界面

## 项目结构

```
股票选股系统/
├── backend/                  # Python后端
│   ├── core/                # 核心模块
│   │   ├── data/           # 数据层
│   │   ├── indicators/     # 指标层
│   │   ├── patterns/       # 形态识别层
│   │   ├── strategies/     # 策略层
│   │   └── backtest/       # 回测层
│   ├── storage/             # 数据存储
│   ├── monitor/             # 实时监控
│   ├── api/                 # API接口
│   ├── cli/                 # 命令行工具
│   └── skills/              # Claude技能
├── frontend/                # Web前端
├── config/                  # 配置文件
├── data/                    # 数据目录
├── docs/                    # 文档
└── scripts/                 # 脚本工具
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 命令行使用

```bash
# 分析单只股票
python scripts/analyze_stock.py --code 002278

# 选股扫描
python scripts/screener.py --strategy 孕线擒牛

# 启动实时监控
python scripts/monitor.py
```

### Web界面

```bash
# 启动Streamlit界面
streamlit run frontend/app.py

# 或启动FastAPI后端
uvicorn backend.api.main:app --reload
```

## 内置战法

### 1. 孕线擒牛战法

基于K线形态的反转策略，结合MACD、成交量、换手率等条件。

**核心条件**:
- 看涨孕线形态
- MACD金叉或DIF上穿DEA
- 成交量放大至5日均量2倍以上
- 换手率在1%-10%之间

### 2. 底量超顶量战法

基于量价关系的底部反转策略。

**核心条件**:
- 底部区间平均成交量 > 顶部区间平均成交量 × 1.2
- 当前价格位置 < 顶部最高价 × 0.85
- 价量配合良好

## 配置说明

配置文件位于 `config/` 目录：

- `screener_config.py`: 选股器配置
- `strategy_config.json`: 策略参数配置

## 开发计划

- [x] 阶段1: 项目基础框架搭建
- [ ] 阶段2: 数据层整合
- [ ] 阶段3: 策略层整合
- [ ] 阶段4: 技术指标扩展
- [ ] 阶段5: 自定义战法编辑器
- [ ] 阶段6: 实时监控模块
- [ ] 阶段7: Web界面开发
- [ ] 阶段8: Claude技能集成

## 免责声明

本系统仅供学习和研究使用，不构成任何投资建议。股市有风险，投资需谨慎。

## 许可证

MIT License
