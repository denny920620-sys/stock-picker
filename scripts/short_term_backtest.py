#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
四川路桥 - 短线量化回测策略
测试短期交易策略的表现（3-10天持仓）
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from backend.core.backtest import BacktestEngine, BacktestReport
from backend.core.strategies.base import BaseStrategy, SignalType
from backend.core.indicators import (
    MACDIndicator, KDJIndicator, RSIIndicator,
    VolumeIndicator, MovingAverageIndicator
)
from backend.core.data.data_fetcher import get_kline_data, login, logout


class ShortTermStrategy(BaseStrategy):
    """
    短线交易策略
    - 持仓时间：3-10天
    - 目标：快速获利，及时止损
    """

    def __init__(self, strategy_type='kdj_macd'):
        """
        初始化短线策略

        Args:
            strategy_type: 策略类型
                - 'kdj_macd': KDJ+MACD短线金叉
                - 'breakout': 突破策略
                - 'mean_reversion': 均值回归策略
        """
        self.strategy_type = strategy_type

        default_params = {
            'stop_loss': 0.03,  # 止损3%
            'take_profit': 0.06,  # 止盈6%
            'max_hold_days': 10,  # 最长持仓10天
        }

        super().__init__(f'短线策略_{strategy_type}', default_params)

        # 记录持仓信息
        self.position_info = {}

    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """生成交易信号"""
        df = data.copy()

        # 计算必要的指标
        df = self._calculate_indicators(df)

        # 根据策略类型生成信号
        if self.strategy_type == 'kdj_macd':
            df = self._kdj_macd_strategy(df)
        elif self.strategy_type == 'breakout':
            df = self._breakout_strategy(df)
        elif self.strategy_type == 'mean_reversion':
            df = self._mean_reversion_strategy(df)

        return df

    def _calculate_indicators(self, df):
        """计算技术指标"""
        # MACD
        macd = MACDIndicator()
        df = macd.calculate(df)

        # KDJ
        kdj = KDJIndicator()
        df = kdj.calculate(df)

        # RSI
        rsi = RSIIndicator(period=14)
        df = rsi.calculate(df)

        # 均线
        ma = MovingAverageIndicator(periods=[5, 10, 20])
        df = ma.calculate(df)

        # 成交量
        vol = VolumeIndicator()
        df = vol.calculate(df)

        return df

    def _kdj_macd_strategy(self, df):
        """KDJ+MACD短线策略（简化版，增加交易机会）"""
        df['买入信号'] = False
        df['卖出信号'] = False
        df['信号类型'] = SignalType.NO_SIGNAL.value

        # 简化买入条件：
        # 1. KDJ金叉 或者 K>D且在低位
        # 2. MACD多头（DIF>DEA）
        # 3. 价格在5日线上方

        kdj_bullish = (df['K'] > df['D']) & (df['K'] < 60)
        kdj_cross = df['KDJ金叉']
        macd_bullish = df['DIF'] > df['DEA']
        above_ma5 = df['收盘价'] > df['SMA5']

        buy_condition = (kdj_bullish | kdj_cross) & macd_bullish & above_ma5

        df.loc[buy_condition, '买入信号'] = True
        df.loc[buy_condition, '信号类型'] = SignalType.BUY.value

        # 简化卖出条件：
        # 1. KDJ死叉
        # 2. K>75超买
        # 3. 跌破MA5

        kdj_death = df['KDJ死叉']
        kdj_overbought = df['K'] > 75
        below_ma5 = df['收盘价'] < df['SMA5']

        sell_condition = kdj_death | kdj_overbought | below_ma5

        df.loc[sell_condition, '卖出信号'] = True
        df.loc[sell_condition, '信号类型'] = SignalType.SELL.value

        return df

    def _breakout_strategy(self, df):
        """突破策略（简化版）"""
        # 计算近期高低点
        df['3日最高'] = df['最高价'].rolling(window=3).max()
        df['3日最低'] = df['最低价'].rolling(window=3).min()

        df['买入信号'] = False
        df['卖出信号'] = False
        df['信号类型'] = SignalType.NO_SIGNAL.value

        # 向上突破3日高点，稍微降低成交量要求
        breakout = (df['收盘价'] > df['3日最高'].shift(1)) & (df['成交量倍数'] >= 1.2)

        df.loc[breakout, '买入信号'] = True
        df.loc[breakout, '信号类型'] = SignalType.BUY.value

        # 跌破3日低点或5日线
        breakdown = df['收盘价'] < df['3日最低'].shift(1)
        below_ma5 = df['收盘价'] < df['SMA5']

        sell_condition = breakdown | below_ma5

        df.loc[sell_condition, '卖出信号'] = True
        df.loc[sell_condition, '信号类型'] = SignalType.SELL.value

        return df

    def _mean_reversion_strategy(self, df):
        """均值回归策略（简化版，更活跃）"""
        # 计算更敏感的布林带（用10日均线±1.5倍标准差）
        df['MA10'] = df['收盘价'].rolling(window=10).mean()
        df['STD10'] = df['收盘价'].rolling(window=10).std()
        df['下轨'] = df['MA10'] - 1.5 * df['STD10']

        df['买入信号'] = False
        df['卖出信号'] = False
        df['信号类型'] = SignalType.NO_SIGNAL.value

        # RSI超卖，或者价格跌破下轨
        rsi_oversold = df['RSI'] < 35
        price_hit_lower = df['收盘价'] < df['下轨']

        buy_condition = rsi_oversold | price_hit_lower

        df.loc[buy_condition, '买入信号'] = True
        df.loc[buy_condition, '信号类型'] = SignalType.BUY.value

        # RSI超买，或者回到10日线
        rsi_overbought = df['RSI'] > 65
        back_to_ma = df['收盘价'] >= df['MA10']

        sell_condition = rsi_overbought | back_to_ma

        df.loc[sell_condition, '卖出信号'] = True
        df.loc[sell_condition, '信号类型'] = SignalType.SELL.value

        return df


def get_stock_data(stock_code, stock_name, days=120):
    """获取股票数据"""
    print(f"正在获取 {stock_name}({stock_code}) 数据...")

    try:
        login()
        df = get_kline_data(stock_code, days)
        logout()

        if df is None or len(df) < 30:
            print("  数据不足，使用模拟数据...")
            return generate_mock_data(stock_name, days)

        df = df.rename(columns={
            'date': 'date',
            'open': '开盘价',
            'high': '最高价',
            'low': '最低价',
            'close': '收盘价',
            'volume': '成交量',
            'amount': '成交额'
        })

        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date')

        print(f"  获取成功: {len(df)} 条数据")
        print(f"  日期范围: {df.index[0].date()} 至 {df.index[-1].date()}")

        return df

    except Exception as e:
        print(f"  实时获取失败: {e}")
        print("  使用模拟数据...")
        return generate_mock_data(stock_name, days)


def generate_mock_data(stock_name, n_days=120, base_price=8.0):
    """生成模拟数据"""
    np.random.seed(hash(stock_name) % 4294967296)
    end_date = datetime.now()
    dates = [end_date - timedelta(days=i) for i in range(n_days, 0, -1)]

    # 短线波动模拟
    volatility = np.random.normal(0, 0.025, n_days)
    price_changes = volatility
    prices = base_price * (1 + price_changes).cumprod()

    opens = prices * (1 + np.random.normal(0, 0.008, n_days))
    highs = np.maximum(opens, prices) * (1 + np.random.uniform(0, 0.015, n_days))
    lows = np.minimum(opens, prices) * (1 - np.random.uniform(0, 0.015, n_days))
    closes = prices
    volumes = np.random.randint(500000, 20000000, n_days)

    df = pd.DataFrame({
        '开盘价': opens,
        '最高价': highs,
        '最低价': lows,
        '收盘价': closes,
        '成交量': volumes
    }, index=dates)

    return df


def run_short_term_backtest(stock_code, stock_name, data, strategy, strategy_name):
    """运行短线回测"""
    print(f"\n{'=' * 60}")
    print(f"【短线回测】股票: {stock_name}({stock_code})")
    print(f"策略: {strategy_name}")
    print(f"{'=' * 60}")

    # 短线回测引擎：佣金和滑点设置稍高（短线交易频繁）
    engine = BacktestEngine(
        initial_cash=100000.0,
        commission_rate=0.0005,  # 佣金稍高
        slippage=0.0015,  # 滑点稍高
    )

    result = engine.run_single_stock(
        data=data,
        strategy=strategy,
        stock_code=stock_code,
        stock_name=stock_name
    )

    report = BacktestReport(result)
    text_report = report.generate_text_report()
    print(text_report)

    # 分析持仓时间（简化版）
    print(f"\n【策略说明】{strategy_name}")
    print(f"交易次数: {result.total_trades}")

    return result, report


def main():
    print("=" * 70)
    print("        四川路桥 - 短线策略量化回测")
    print("=" * 70)
    print()

    stock = {
        'code': 'sh.600039',
        'name': '四川路桥',
        'base_price': 7.96
    }

    # 短线策略配置
    strategies = [
        {
            'name': '短线KDJ+MACD策略',
            'obj': ShortTermStrategy('kdj_macd'),
            'desc': 'KDJ低位金叉+MACD确认'
        },
        {
            'name': '短线突破策略',
            'obj': ShortTermStrategy('breakout'),
            'desc': '突破5日高点跟进'
        },
        {
            'name': '短线均值回归策略',
            'obj': ShortTermStrategy('mean_reversion'),
            'desc': '超卖博反弹'
        }
    ]

    # 获取最近120天数据（约半年）
    data = get_stock_data(stock['code'], stock['name'], days=120)

    trade_report_base = r"D:\股票数据\交易报告"
    date_str = datetime.now().strftime("%Y-%m-%d")
    report_dir = Path(trade_report_base) / f"交易报告（{date_str}）" / "短线"
    report_dir.mkdir(parents=True, exist_ok=True)

    stock_key = f"{stock['name']}_{stock['code'].replace('.', '_')}"
    all_results = {}

    # 对每个策略回测
    for strat_config in strategies:
        strat_name = strat_config['name']
        strat_obj = strat_config['obj']

        result, report = run_short_term_backtest(
            stock['code'], stock['name'], data, strat_obj, strat_name
        )

        # 保存报告
        strat_key = strat_name.replace(' ', '_')
        try:
            report.save_full_report(str(report_dir), f"{stock_key}_{strat_key}")
        except Exception as e:
            print(f"保存报告失败: {e}")

        all_results[strat_name] = result

    # 生成短线策略对比汇总
    print(f"\n{'=' * 70}")
    print("        【短线策略对比汇总】")
    print(f"{'=' * 70}")
    print()

    print(f"【{stock['name']}({stock['code']}) - 近120天短线回测】")
    print(f"{'策略':<20} {'总收益':<12} {'最大回撤':<12} {'交易次数':<10} {'胜率':<10}")
    print(f"{'-' * 70}")

    best_strategy = None
    best_return = -float('inf')

    for strat_config in strategies:
        sn = strat_config['name']
        if sn in all_results:
            r = all_results[sn]
            ret_str = f"{r.total_return:+.2%}"
            dd_str = f"{r.max_drawdown:.2%}"
            trades_str = f"{r.total_trades}"
            win_rate_str = f"{r.win_rate:.2%}" if r.total_trades > 0 else "-"

            print(f"{sn:<20} {ret_str:<12} {dd_str:<12} {trades_str:<10} {win_rate_str:<10}")

            if r.total_return > best_return:
                best_return = r.total_return
                best_strategy = sn

    print(f"\n{'=' * 70}")
    print(f"最佳短线策略: {best_strategy} (收益率: {best_return:+.2%})")
    print(f"{'=' * 70}")

    # 保存汇总报告
    summary_path = report_dir / f"{stock_key}_短线回测汇总.txt"

    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write(f"{stock['name']}({stock['code']}) - 短线策略回测汇总\n")
        f.write("=" * 60 + "\n")
        f.write(f"统计日期: {date_str}\n")
        f.write(f"回测期间: {data.index[0].date()} 至 {data.index[-1].date()}\n")
        f.write("初始资金: 100,000.00 元\n")
        f.write(f"回测周期: {len(data)}个交易日（约半年）\n")
        f.write("\n--- 短线策略对比 ---\n\n")

        for strat_config in strategies:
            sn = strat_config['name']
            if sn in all_results:
                r = all_results[sn]
                f.write(f"策略名称: {sn}\n")
                f.write(f"策略说明: {strat_config['desc']}\n")
                f.write(f"总收益率: {r.total_return:+.2%}\n")
                f.write(f"最大回撤: {r.max_drawdown:.2%}\n")
                f.write(f"夏普比率: {r.sharpe_ratio:.2f}\n")
                f.write(f"交易次数: {r.total_trades}\n")
                if r.total_trades > 0:
                    f.write(f"胜率: {r.win_rate:.2%}\n")
                f.write(f"最终权益: {r.final_equity:,.2f} 元\n")

                if sn == best_strategy:
                    f.write("评价: ⭐⭐⭐ 短线表现最佳\n")
                elif r.total_return > 0:
                    f.write("评价: ⭐⭐ 正收益\n")
                else:
                    f.write("评价: ⭐ 亏损\n")
                f.write("\n")

        f.write("--- 短线策略说明 ---\n")
        f.write("1. KDJ+MACD策略: 捕捉低位金叉反弹机会\n")
        f.write("2. 突破策略: 追涨突破，适合趋势市\n")
        f.write("3. 均值回归策略: 超卖博反弹，适合震荡市\n")
        f.write("\n")
        f.write("=" * 60 + "\n")

    print(f"\n汇总报告已保存至: {summary_path}")
    print(f"{'=' * 70}")


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

