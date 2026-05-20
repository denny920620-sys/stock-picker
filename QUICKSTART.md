
# 快速开始指南

## 项目已搭建完成！

您的股票选股系统已经在 `D:\股票选股系统` 中搭建完成。

## 项目结构

```
D:\股票选股系统/
├── backend/                  # Python后端
│   ├── core/                # 核心模块
│   │   ├── data/           # 数据层（baostock API）
│   │   ├── indicators/     # 指标层（MACD、成交量、均线等）
│   │   ├── patterns/       # 形态识别层（孕线等）
│   │   ├── strategies/     # 策略层（孕线擒牛、底量超顶量）
│   │   └── backtest/       # 回测层（待开发）
│   ├── storage/             # 数据存储（SQLite）
│   ├── monitor/             # 实时监控模块
│   └── skills/              # Claude技能
├── config/                  # 配置文件
├── scripts/                 # 可执行脚本
├── data/                    # 数据目录
├── docs/                    # 文档
├── requirements.txt         # Python依赖
└── README.md               # 项目说明
```

## 安装依赖

首先需要安装Python依赖包：

```bash
cd D:\股票选股系统
pip install -r requirements.txt
```

## 使用方法

### 1. 分析单只股票

```bash
python scripts/analyze_single.py --code 002278
```

### 2. 扫描全市场选股

```bash
python scripts/scan_stocks.py
```

## 内置功能

### 已实现的战法

1. **孕线擒牛战法**
   - 看涨/看跌孕线形态识别
   - MACD金叉配合
   - 成交量放大确认
   - 换手率过滤

2. **底量超顶量战法**
   - 量价关系分析
   - 底部放量确认
   - 价量配合评分

### 技术指标

- MACD（快线、慢线、DIF、DEA、金叉死叉）
- 成交量均线（5日、10日、20日）
- 移动平均线（SMA、EMA）
- 换手率分析

### Claude技能集成

项目包含以下Claude技能（位于 `backend/skills/`）：
- 综合股票分析
- china-stock-analyst
- stock-analysis
- baostock

## 下一步开发计划

根据需求，后续可继续开发：

- [ ] 数据层整合优化
- [ ] 回测模块
- [ ] Web界面（Streamlit）
- [ ] 实时监控+通知
- [ ] 自定义战法编辑器
- [ ] 更多技术指标

## 注意事项

⚠️ **免责声明**: 本系统仅供学习和研究使用，不构成任何投资建议。股市有风险，投资需谨慎。

## 技术支持

如有问题，请查看 `README.md` 或代码注释。
