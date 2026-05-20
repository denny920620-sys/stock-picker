
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
持仓监控与提醒脚本
可监控多只股票，到达目标价位或出现卖出信号时提醒
"""
import sys
from pathlib import Path
import io
import json
import time
from datetime import datetime

# 设置输出编码为utf-8
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.core.data import login, logout, get_kline_data
from backend.core.indicators import calculate_macd


class PortfolioMonitor:
    """持仓监控器"""

    def __init__(self, config_file='portfolio_config.json'):
        self.config_file = Path(config_file)
        self.portfolio = self.load_config()

    def load_config(self):
        """加载持仓配置"""
        if self.config_file.exists():
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            'stocks': [],
            'last_check': None
        }

    def save_config(self):
        """保存持仓配置"""
        self.portfolio['last_check'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.portfolio, f, ensure_ascii=False, indent=2)

    def add_stock(self, code, name, cost_price,
                  target_price_1=None, target_price_2=None,
                  stop_loss=None, notes=''):
        """添加持仓股票"""
        stock = {
            'code': code,
            'name': name,
            'cost_price': cost_price,
            'target_price_1': target_price_1 or round(cost_price * 1.10, 2),
            'target_price_2': target_price_2 or round(cost_price * 1.20, 2),
            'stop_loss': stop_loss or round(cost_price * 0.90, 2),
            'notes': notes,
            'alerts': {
                'cost_price_reached': False,
                'target_1_reached': False,
                'target_2_reached': False,
                'stop_loss_triggered': False,
                'macd_death_cross': False
            }
        }
        self.portfolio['stocks'].append(stock)
        self.save_config()
        print(f"✅ 已添加 {name}({code}) 到监控列表")
        return stock

    def check_single_stock(self, stock):
        """检查单只股票"""
        alerts = []

        try:
            # 获取数据
            kline = get_kline_data(stock['code'], days=30)
            if kline is None or len(kline) < 10:
                return alerts

            latest = kline.iloc[-1]
            current_price = latest['close']
            pct_chg = latest['pctChg']

            # 列名兼容
            col_mapping = {
                'date': '日期',
                'open': '开盘价',
                'high': '最高价',
                'low': '最低价',
                'close': '收盘价',
                'volume': '成交量',
                'turn': '换手率'
            }
            df_analysis = kline.rename(columns=col_mapping).copy()

            # 计算MACD
            df_analysis = calculate_macd(df_analysis)
            latest_data = df_analysis.iloc[-1]
            prev_data = df_analysis.iloc[-2] if len(df_analysis) > 1 else latest_data

            # 检查价格提醒
            stock_alerts = stock['alerts']

            # 成本价提醒
            if not stock_alerts['cost_price_reached'] and current_price >= stock['cost_price']:
                alerts.append({
                    'type': '成本价到达',
                    'stock': stock,
                    'current_price': current_price,
                    'message': f"🎯 {stock['name']}({stock['code']}) 已到达成本价 {stock['cost_price']:.2f}元！当前价格 {current_price:.2f}元"
                })
                stock_alerts['cost_price_reached'] = True

            # 第一目标价提醒
            if not stock_alerts['target_1_reached'] and current_price >= stock['target_price_1']:
                alerts.append({
                    'type': '第一目标到达',
                    'stock': stock,
                    'current_price': current_price,
                    'message': f"🚀 {stock['name']}({stock['code']}) 已到达第一目标价 {stock['target_price_1']:.2f}元！当前价格 {current_price:.2f}元 (+{(current_price/stock['cost_price']-1)*100:.1f}%)"
                })
                stock_alerts['target_1_reached'] = True

            # 第二目标价提醒
            if not stock_alerts['target_2_reached'] and current_price >= stock['target_price_2']:
                alerts.append({
                    'type': '第二目标到达',
                    'stock': stock,
                    'current_price': current_price,
                    'message': f"💎 {stock['name']}({stock['code']}) 已到达第二目标价 {stock['target_price_2']:.2f}元！当前价格 {current_price:.2f}元 (+{(current_price/stock['cost_price']-1)*100:.1f}%)"
                })
                stock_alerts['target_2_reached'] = True

            # 止损提醒
            if not stock_alerts['stop_loss_triggered'] and current_price <= stock['stop_loss']:
                alerts.append({
                    'type': '止损触发',
                    'stock': stock,
                    'current_price': current_price,
                    'message': f"⚠️ {stock['name']}({stock['code']}) 已跌破止损位 {stock['stop_loss']:.2f}元！当前价格 {current_price:.2f}元 ({(current_price/stock['cost_price']-1)*100:.1f}%)"
                })
                stock_alerts['stop_loss_triggered'] = True

            # MACD死叉提醒
            dif_now = latest_data['DIF']
            dea_now = latest_data['DEA']
            dif_prev = prev_data['DIF']
            dea_prev = prev_data['DEA']

            if not stock_alerts['macd_death_cross'] and (dif_prev > dea_prev and dif_now <= dea_now):
                alerts.append({
                    'type': 'MACD死叉',
                    'stock': stock,
                    'current_price': current_price,
                    'message': f"🔴 {stock['name']}({stock['code']}) MACD出现死叉信号！注意风险，当前价格 {current_price:.2f}元"
                })
                stock_alerts['macd_death_cross'] = True

            # 重置提醒（如果价格回落）
            if stock_alerts['cost_price_reached'] and current_price < stock['cost_price'] * 0.98:
                stock_alerts['cost_price_reached'] = False
            if stock_alerts['target_1_reached'] and current_price < stock['target_price_1'] * 0.95:
                stock_alerts['target_1_reached'] = False
            if stock_alerts['target_2_reached'] and current_price < stock['target_price_2'] * 0.95:
                stock_alerts['target_2_reached'] = False
            if stock_alerts['stop_loss_triggered'] and current_price > stock['stop_loss'] * 1.03:
                stock_alerts['stop_loss_triggered'] = False

            # 保存状态
            self.save_config()

        except Exception as e:
            print(f"检查 {stock['code']} 时出错: {e}")

        return alerts

    def check_all(self, verbose=True):
        """检查所有持仓"""
        all_alerts = []

        try:
            login()

            if verbose:
                print("\n" + "="*70)
                print(f"📊 持仓检查 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print("="*70)

            for stock in self.portfolio['stocks']:
                if verbose:
                    print(f"\n检查 {stock['name']}({stock['code']})...")

                # 获取最新价格
                try:
                    kline = get_kline_data(stock['code'], days=5)
                    if kline is not None and len(kline) > 0:
                        latest = kline.iloc[-1]
                        current_price = latest['close']
                        pct_chg = latest['pctChg']
                        profit_pct = (current_price - stock['cost_price']) / stock['cost_price'] * 100

                        if verbose:
                            status = "🟢" if profit_pct >= 0 else "🔴"
                            print(f"  {status} 当前价格: {current_price:.2f}元 ({pct_chg:+.2f}%)")
                            print(f"     成本: {stock['cost_price']:.2f}元 | 盈亏: {profit_pct:+.2f}%")
                            print(f"     目标1: {stock['target_price_1']:.2f} | 目标2: {stock['target_price_2']:.2f} | 止损: {stock['stop_loss']:.2f}")
                except:
                    pass

                # 检查提醒
                alerts = self.check_single_stock(stock)
                all_alerts.extend(alerts)

                if alerts and verbose:
                    for alert in alerts:
                        print(f"\n  🔔 {alert['message']}")

            if verbose:
                print("\n" + "="*70)
                if all_alerts:
                    print(f"⚠️ 共发现 {len(all_alerts)} 个提醒！")
                else:
                    print("✅ 无新提醒")
                print("="*70)

        except Exception as e:
            print(f"检查失败: {e}")
        finally:
            try:
                logout()
            except:
                pass

        return all_alerts

    def print_portfolio(self):
        """打印持仓列表"""
        print("\n" + "="*70)
        print("📋 监控持仓列表")
        print("="*70)

        if not self.portfolio['stocks']:
            print("  暂无持仓")
            return

        for stock in self.portfolio['stocks']:
            print(f"\n  {stock['name']}({stock['code']})")
            print(f"    成本价: {stock['cost_price']:.2f}元")
            print(f"    目标1: {stock['target_price_1']:.2f}元 (+10%)")
            print(f"    目标2: {stock['target_price_2']:.2f}元 (+20%)")
            print(f"    止损位: {stock['stop_loss']:.2f}元 (-10%)")
            if stock['notes']:
                print(f"    备注: {stock['notes']}")

        print("\n" + "="*70)

    def reset_alerts(self, stock_code=None):
        """重置提醒状态"""
        if stock_code:
            for stock in self.portfolio['stocks']:
                if stock['code'] == stock_code:
                    for key in stock['alerts']:
                        stock['alerts'][key] = False
                    print(f"✅ 已重置 {stock['name']} 的提醒状态")
        else:
            for stock in self.portfolio['stocks']:
                for key in stock['alerts']:
                    stock['alerts'][key] = False
            print("✅ 已重置所有提醒状态")

        self.save_config()


def main():
    """主函数"""
    monitor = PortfolioMonitor()

    import argparse
    parser = argparse.ArgumentParser(description='持仓监控器')
    parser.add_argument('--add', action='store_true', help='添加持仓')
    parser.add_argument('--list', action='store_true', help='列出持仓')
    parser.add_argument('--check', action='store_true', help='检查持仓')
    parser.add_argument('--reset', action='store_true', help='重置提醒')
    parser.add_argument('--watch', action='store_true', help='持续监控模式')
    parser.add_argument('--interval', type=int, default=300, help='检查间隔(秒)，默认300秒')

    args = parser.parse_args()

    if args.add:
        # 交互式添加持仓
        print("添加持仓股票")
        code = input("股票代码(如002406): ").strip()
        name = input("股票名称(如远东传动): ").strip()
        cost_price = float(input("成本价: "))
        target_1 = input("第一目标价(回车默认+10%): ").strip()
        target_2 = input("第二目标价(回车默认+20%): ").strip()
        stop_loss = input("止损位(回车默认-10%): ").strip()
        notes = input("备注(可选): ").strip()

        monitor.add_stock(
            code=code,
            name=name,
            cost_price=cost_price,
            target_price_1=float(target_1) if target_1 else None,
            target_price_2=float(target_2) if target_2 else None,
            stop_loss=float(stop_loss) if stop_loss else None,
            notes=notes
        )

    elif args.list:
        monitor.print_portfolio()

    elif args.check:
        monitor.check_all()

    elif args.reset:
        monitor.reset_alerts()

    elif args.watch:
        print(f"🔔 进入持续监控模式，每 {args.interval} 秒检查一次...")
        print("按 Ctrl+C 停止\n")

        try:
            while True:
                monitor.check_all()
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\n\n停止监控")

    else:
        # 默认显示帮助
        parser.print_help()
        print("\n使用示例:")
        print("  python portfolio_monitor.py --add          # 添加持仓")
        print("  python portfolio_monitor.py --list         # 列出持仓")
        print("  python portfolio_monitor.py --check        # 检查一次")
        print("  python portfolio_monitor.py --watch        # 持续监控")
        print("  python portfolio_monitor.py --reset        # 重置提醒")


if __name__ == "__main__":
    main()

