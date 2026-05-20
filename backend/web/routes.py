"""
HTTP 路由定义模块 - 完整版
"""
from flask import render_template, jsonify, request
from backend.web.app import app
from pathlib import Path
import sys
import pandas as pd
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# 尝试导入核心模块
try:
    from backend.core.data.data_fetcher import get_kline_data, login, logout
    from backend.core.data.data_fetcher import get_stock_pool
    from backend.core.indicators.macd import calculate_macd
    from backend.core.indicators.kdj import calculate_kdj
    from backend.core.indicators.rsi import calculate_rsi
    from backend.core.indicators.ma import calculate_ma
    from backend.core.indicators.boll import calculate_boll
    from backend.core.indicators.cci import calculate_cci
    from backend.core.indicators.wr import calculate_wr
    from backend.core.indicators.obv import calculate_obv
    from backend.core.indicators.dmi import calculate_dmi
    from backend.core.strategies import detect_all_strategies
    from backend.web.cache import get_cache
    CORE_MODULES_OK = True
except Exception as e:
    print(f"Warning: Some core modules not available: {e}")
    CORE_MODULES_OK = False

# 尝试导入交易模块
try:
    from backend.trading.storage import TradingStorage
    from backend.trading.models import Position, Order, Trade
    TRADING_MODULES_OK = True
except Exception as e:
    print(f"Warning: Trading modules not available: {e}")
    TRADING_MODULES_OK = False

# 尝试导入回测模块
try:
    from backend.core.backtest.engine import BacktestEngine
    from backend.core.strategies.enhanced_strategy import EnhancedMACDKDJStrategy
    BACKTEST_MODULES_OK = True
except Exception as e:
    print(f"Warning: Backtest modules not available: {e}")
    BACKTEST_MODULES_OK = False


@app.route('/')
def index():
    """首页"""
    return render_template('index.html', active_page='index')


@app.route('/analysis')
def analysis():
    """股票分析页"""
    return render_template('analysis.html', active_page='analysis')


@app.route('/screener')
def screener():
    """选股策略页"""
    return render_template('screener.html', active_page='screener')


@app.route('/portfolio')
def portfolio():
    """股票监控页"""
    return render_template('portfolio.html', active_page='portfolio')


@app.route('/backtest')
def backtest():
    """回测分析页"""
    return render_template('backtest.html', active_page='backtest')


@app.route('/api/analysis/data/<stock_code>', methods=['GET'])
def get_stock_data(stock_code):
    """
    获取股票分析数据 API - 包含所有指标
    """
    if not CORE_MODULES_OK:
        return jsonify({
            'success': False,
            'message': '核心模块未加载',
            'code': stock_code,
            'data': []
        })

    try:
        days = request.args.get('days', 120, type=int)

        login()
        df = get_kline_data(stock_code, days=days)
        logout()

        if df is None or len(df) == 0:
            return jsonify({
                'success': False,
                'message': '未找到股票数据',
                'code': stock_code,
                'data': []
            })

        # 准备数据用于计算指标
        df_indicator = df.rename(columns={
            'open': '开盘价',
            'high': '最高价',
            'low': '最低价',
            'close': '收盘价',
            'volume': '成交量'
        })

        # 计算所有指标
        results = []
        for idx, row in df_indicator.iterrows():
            row_data = {
                'date': str(row.get('date', '')),
                'open': float(row.get('开盘价', 0)),
                'high': float(row.get('最高价', 0)),
                'low': float(row.get('最低价', 0)),
                'close': float(row.get('收盘价', 0)),
                'volume': float(row.get('成交量', 0))
            }
            results.append(row_data)

        # 计算MA
        try:
            close_prices = [r['close'] for r in results]
            ma5 = calculate_sma(close_prices, 5)
            ma10 = calculate_sma(close_prices, 10)
            ma20 = calculate_sma(close_prices, 20)
            for i in range(len(results)):
                results[i]['ma5'] = ma5[i] if ma5[i] is not None else None
                results[i]['ma10'] = ma10[i] if ma10[i] is not None else None
                results[i]['ma20'] = ma20[i] if ma20[i] is not None else None
        except:
            pass

        # 计算MACD
        try:
            close_prices = [r['close'] for r in results]
            dif, dea, macd_bar = calculate_macd_simple(close_prices)
            for i in range(len(results)):
                results[i]['dif'] = dif[i] if dif[i] is not None else None
                results[i]['dea'] = dea[i] if dea[i] is not None else None
                results[i]['macd_bar'] = macd_bar[i] if macd_bar[i] is not None else None
        except:
            pass

        # 计算KDJ
        try:
            high_prices = [r['high'] for r in results]
            low_prices = [r['low'] for r in results]
            close_prices = [r['close'] for r in results]
            k, d, j = calculate_kdj_simple(high_prices, low_prices, close_prices)
            for i in range(len(results)):
                results[i]['k'] = k[i] if k[i] is not None else None
                results[i]['d'] = d[i] if d[i] is not None else None
                results[i]['j'] = j[i] if j[i] is not None else None
        except:
            pass

        # 计算RSI
        try:
            close_prices = [r['close'] for r in results]
            rsi6 = calculate_rsi_simple(close_prices, 6)
            rsi12 = calculate_rsi_simple(close_prices, 12)
            rsi24 = calculate_rsi_simple(close_prices, 24)
            for i in range(len(results)):
                results[i]['rsi6'] = rsi6[i] if rsi6[i] is not None else None
                results[i]['rsi12'] = rsi12[i] if rsi12[i] is not None else None
                results[i]['rsi24'] = rsi24[i] if rsi24[i] is not None else None
        except:
            pass

        # 计算BOLL
        try:
            close_prices = [r['close'] for r in results]
            boll_upper, boll_mid, boll_lower = calculate_boll_simple(close_prices)
            for i in range(len(results)):
                results[i]['boll_upper'] = boll_upper[i] if boll_upper[i] is not None else None
                results[i]['boll_mid'] = boll_mid[i] if boll_mid[i] is not None else None
                results[i]['boll_lower'] = boll_lower[i] if boll_lower[i] is not None else None
        except:
            pass

        # 计算CCI
        try:
            high_prices = [r['high'] for r in results]
            low_prices = [r['low'] for r in results]
            close_prices = [r['close'] for r in results]
            cci = calculate_cci_simple(high_prices, low_prices, close_prices)
            for i in range(len(results)):
                results[i]['cci'] = cci[i] if cci[i] is not None else None
        except:
            pass

        # 计算WR
        try:
            high_prices = [r['high'] for r in results]
            low_prices = [r['low'] for r in results]
            close_prices = [r['close'] for r in results]
            wr = calculate_wr_simple(high_prices, low_prices, close_prices)
            for i in range(len(results)):
                results[i]['wr'] = wr[i] if wr[i] is not None else None
        except:
            pass

        # 计算OBV
        try:
            close_prices = [r['close'] for r in results]
            volume_prices = [r['volume'] for r in results]
            obv = calculate_obv_simple(close_prices, volume_prices)
            for i in range(len(results)):
                results[i]['obv'] = obv[i] if obv[i] is not None else None
        except:
            pass

        # 计算DMI
        try:
            high_prices = [r['high'] for r in results]
            low_prices = [r['low'] for r in results]
            close_prices = [r['close'] for r in results]
            pdi, mdi, adx = calculate_dmi_simple(high_prices, low_prices, close_prices)
            for i in range(len(results)):
                results[i]['pdi'] = pdi[i] if pdi[i] is not None else None
                results[i]['mdi'] = mdi[i] if mdi[i] is not None else None
                results[i]['adx'] = adx[i] if adx[i] is not None else None
        except:
            pass

        return jsonify({
            'success': True,
            'code': stock_code,
            'data': results
        })

    except Exception as e:
        print(f"Error: {e}")
        try:
            logout()
        except:
            pass
        return jsonify({
            'success': False,
            'message': f'获取数据失败: {str(e)}',
            'code': stock_code,
            'data': []
        })


def calculate_sma(data, period):
    """简单移动平均"""
    result = [None] * len(data)
    for i in range(period - 1, len(data)):
        result[i] = sum(data[i-period+1:i+1]) / period
    return result


def calculate_macd_simple(close_prices, fast=12, slow=26, signal=9):
    """简化MACD计算"""
    n = len(close_prices)
    dif = [None] * n
    dea = [None] * n
    macd_bar = [None] * n

    # 计算EMA
    ema_fast = calculate_ema(close_prices, fast)
    ema_slow = calculate_ema(close_prices, slow)

    # 计算DIF
    for i in range(n):
        if ema_fast[i] is not None and ema_slow[i] is not None:
            dif[i] = ema_fast[i] - ema_slow[i]

    # 计算DEA
    dea = calculate_ema([d if d is not None else 0 for d in dif], signal)

    # 计算MACD柱
    for i in range(n):
        if dif[i] is not None and dea[i] is not None:
            macd_bar[i] = (dif[i] - dea[i]) * 2

    return dif, dea, macd_bar


def calculate_ema(data, period):
    """指数移动平均"""
    result = [None] * len(data)
    if len(data) < period:
        return result

    # 初始SMA
    result[period-1] = sum(data[:period]) / period

    # EMA计算
    multiplier = 2 / (period + 1)
    for i in range(period, len(data)):
        result[i] = (data[i] - result[i-1]) * multiplier + result[i-1]

    return result


def calculate_kdj_simple(high_prices, low_prices, close_prices, n=9, m1=3, m2=3):
    """简化KDJ计算"""
    n = len(close_prices)
    k = [None] * n
    d = [None] * n
    j = [None] * n

    rsv = [None] * n
    for i in range(8, n):
        high_list = high_prices[i-8:i+1]
        low_list = low_prices[i-8:i+1]
        highest_high = max(high_list)
        lowest_low = min(low_list)

        if highest_high == lowest_low:
            rsv[i] = 50
        else:
            rsv[i] = (close_prices[i] - lowest_low) / (highest_high - lowest_low) * 100

    # 计算K
    for i in range(8, n):
        if i == 8:
            k[i] = 50
        elif rsv[i] is not None and k[i-1] is not None:
            k[i] = (2/3) * k[i-1] + (1/3) * rsv[i]

    # 计算D
    for i in range(8, n):
        if i == 8:
            d[i] = 50
        elif k[i] is not None and d[i-1] is not None:
            d[i] = (2/3) * d[i-1] + (1/3) * k[i]

    # 计算J
    for i in range(8, n):
        if k[i] is not None and d[i] is not None:
            j[i] = 3 * k[i] - 2 * d[i]

    return k, d, j


def calculate_rsi_simple(close_prices, period=6):
    """简化RSI计算"""
    n = len(close_prices)
    rsi = [None] * n

    if n < period + 1:
        return rsi

    gains = []
    losses = []

    for i in range(1, n):
        change = close_prices[i] - close_prices[i-1]
        gains.append(max(change, 0))
        losses.append(max(-change, 0))

    for i in range(period, n):
        avg_gain = sum(gains[i-period:i]) / period
        avg_loss = sum(losses[i-period:i]) / period

        if avg_loss == 0:
            rsi[i] = 100 if avg_gain > 0 else 50
        else:
            rs = avg_gain / avg_loss
            rsi[i] = 100 - (100 / (1 + rs))

    return rsi


def calculate_boll_simple(close_prices, period=20, std_dev=2):
    """简化BOLL计算"""
    n = len(close_prices)
    upper = [None] * n
    middle = [None] * n
    lower = [None] * n

    for i in range(period - 1, n):
        middle[i] = sum(close_prices[i-period+1:i+1]) / period
        variance = sum((x - middle[i]) ** 2 for x in close_prices[i-period+1:i+1]) / period
        std = variance ** 0.5
        upper[i] = middle[i] + std_dev * std
        lower[i] = middle[i] - std_dev * std

    return upper, middle, lower


def calculate_cci_simple(high_prices, low_prices, close_prices, period=20):
    """简化CCI计算"""
    n = len(close_prices)
    cci = [None] * n

    for i in range(period - 1, n):
        tp_list = []
        for j in range(i-period+1, i+1):
            tp = (high_prices[j] + low_prices[j] + close_prices[j]) / 3
            tp_list.append(tp)

        sma_tp = sum(tp_list) / period
        mean_dev = sum(abs(tp - sma_tp) for tp in tp_list) / period

        current_tp = (high_prices[i] + low_prices[i] + close_prices[i]) / 3

        if mean_dev == 0:
            cci[i] = 0
        else:
            cci[i] = (current_tp - sma_tp) / (0.015 * mean_dev)

    return cci


def calculate_wr_simple(high_prices, low_prices, close_prices, period=14):
    """简化WR计算"""
    n = len(close_prices)
    wr = [None] * n

    for i in range(period - 1, n):
        high_list = high_prices[i-period+1:i+1]
        low_list = low_prices[i-period+1:i+1]
        highest_high = max(high_list)
        lowest_low = min(low_list)

        if highest_high == lowest_low:
            wr[i] = -50
        else:
            wr[i] = (highest_high - close_prices[i]) / (highest_high - lowest_low) * (-100)

    return wr


def calculate_obv_simple(close_prices, volumes):
    """简化OBV计算"""
    n = len(close_prices)
    obv = [None] * n

    if n < 1:
        return obv

    obv[0] = volumes[0]

    for i in range(1, n):
        if close_prices[i] > close_prices[i-1]:
            obv[i] = obv[i-1] + volumes[i]
        elif close_prices[i] < close_prices[i-1]:
            obv[i] = obv[i-1] - volumes[i]
        else:
            obv[i] = obv[i-1]

    return obv


def calculate_dmi_simple(high_prices, low_prices, close_prices, period=14):
    """简化DMI计算"""
    n = len(close_prices)
    pdi = [None] * n
    mdi = [None] * n
    adx = [None] * n

    tr_list = []
    plus_dm_list = []
    minus_dm_list = []

    for i in range(1, n):
        tr = max(high_prices[i] - low_prices[i],
                 abs(high_prices[i] - close_prices[i-1]),
                 abs(low_prices[i] - close_prices[i-1]))
        tr_list.append(tr)

        up_move = high_prices[i] - high_prices[i-1]
        down_move = low_prices[i-1] - low_prices[i]

        plus_dm = up_move if up_move > down_move and up_move > 0 else 0
        minus_dm = down_move if down_move > up_move and down_move > 0 else 0

        plus_dm_list.append(plus_dm)
        minus_dm_list.append(minus_dm)

    for i in range(period, n):
        idx = i - 1

        sum_tr = sum(tr_list[idx-period+1:idx+1])
        sum_plus_dm = sum(plus_dm_list[idx-period+1:idx+1])
        sum_minus_dm = sum(minus_dm_list[idx-period+1:idx+1])

        if sum_tr == 0:
            pdi[i] = 25
            mdi[i] = 25
        else:
            pdi[i] = 100 * sum_plus_dm / sum_tr
            mdi[i] = 100 * sum_minus_dm / sum_tr

    # 计算ADX
    dx_list = []
    for i in range(period, n):
        if pdi[i] is not None and mdi[i] is not None:
            if (pdi[i] + mdi[i]) == 0:
                dx = 0
            else:
                dx = 100 * abs(pdi[i] - mdi[i]) / (pdi[i] + mdi[i])
            dx_list.append(dx)

    for i in range(period + 6, n):
        if len(dx_list) > 6:
            dx_idx = i - period - 1
            if dx_idx >= 0 and dx_idx + 6 < len(dx_list):
                adx[i] = sum(dx_list[dx_idx:dx_idx+6]) / 6

    return pdi, mdi, adx


@app.route('/api/screener/scan', methods=['POST'])
def run_scan():
    """
    执行选股扫描 - 优化版
    """
    if not CORE_MODULES_OK:
        return jsonify({
            'success': False,
            'message': '核心模块未加载',
            'results': [],
            'count': 0
        })

    try:
        from datetime import datetime

        cache = get_cache()
        cached_results = cache.get('screener_results')
        if cached_results:
            return jsonify({
                'success': True,
                'from_cache': True,
                'results': cached_results,
                'count': len(cached_results)
            })

        start_time = datetime.now()
        print("开始选股扫描...")

        login()
        stock_pool = get_stock_pool()
        print(f"股票池数量: {len(stock_pool)}")

        results = []
        kline_cache = {}

        count = 0
        for _, row in stock_pool.iterrows():
            count += 1
            code = row['code']
            name = row['code_name']

            if count % 50 == 0:
                print(f"已获取K线数据 {count}/{len(stock_pool)} 只股票...")

            try:
                kline = get_kline_data(code, days=60)
                if kline is not None and len(kline) >= 20:
                    kline_cache[code] = (kline, name)
            except Exception as e:
                print(f"获取 {code} K线数据失败: {e}")
                continue

        print(f"成功获取 {len(kline_cache)} 只股票的K线数据，开始策略扫描...")

        for code, (kline, name) in kline_cache.items():
            try:
                signals = detect_all_strategies(kline)
                for signal in signals:
                    result = {
                        'stock_code': code,
                        'stock_name': name,
                        'strategy': signal.get('strategy'),
                        'signal_date': signal.get('date'),
                        'signal_data': signal
                    }
                    results.append(result)
            except Exception as e:
                print(f"扫描 {code} 策略失败: {e}")
                continue

        logout()

        cache.set('screener_results', results, ttl=300)

        elapsed_time = (datetime.now() - start_time).total_seconds()
        print(f"扫描完成！耗时 {elapsed_time:.2f}秒，共发现 {len(results)} 个信号")

        return jsonify({
            'success': True,
            'from_cache': False,
            'results': results,
            'count': len(results),
            'elapsed_seconds': elapsed_time
        })

    except Exception as e:
        print(f"扫描异常: {e}")
        try:
            logout()
        except:
            pass
        return jsonify({
            'success': False,
            'message': f'扫描失败: {str(e)}',
            'results': [],
            'count': 0
        })


@app.route('/api/screener/results', methods=['GET'])
def get_scan_results():
    """获取选股扫描结果"""
    try:
        cache = get_cache()
        results = cache.get('screener_results') or []

        return jsonify({
            'success': True,
            'results': results,
            'count': len(results)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取结果失败: {str(e)}',
            'results': [],
            'count': 0
        })


@app.route('/api/screener/strategies', methods=['GET'])
def get_strategies():
    """获取可用策略列表 - 带说明"""
    strategies = [
        {
            'id': 'pregnancy',
            'name': '孕线擒牛战法',
            'description': 'K线形态：前一根K线完全包含后一根K线，是反转信号。出现此形态后，股价往往有较大变化。'
        },
        {
            'id': 'bottom_volume',
            'name': '底量超顶量战法',
            'description': '成交量：底部成交量超过前期顶部成交量，是资金介入信号。说明有主力资金在低位吸纳筹码。'
        },
        {
            'id': 'macd_kdj',
            'name': 'MACD+KDJ共振',
            'description': '技术指标：MACD和KDJ同时出现买入信号，胜率更高。双指标共振，提高交易准确性。'
        }
    ]

    return jsonify({
        'success': True,
        'strategies': strategies
    })


@app.route('/api/portfolio/summary', methods=['GET'])
def get_portfolio_summary():
    """获取股票监控摘要"""
    if not TRADING_MODULES_OK:
        return jsonify({
            'success': False,
            'message': '交易模块未加载',
            'summary': {}
        })

    try:
        storage = TradingStorage()
        positions = storage.get_all_positions()
        trades = storage.get_all_trades()

        total_market_value = sum(p.current_price * p.quantity for p in positions)
        total_pnl = sum(p.pnl for p in positions)
        total_cost = sum(p.cost_price * p.quantity for p in positions)
        pnl_ratio = (total_pnl / total_cost * 100) if total_cost > 0 else 0

        win_trades = [t for t in trades if t.pnl > 0]
        loss_trades = [t for t in trades if t.pnl <= 0]
        total_trade_pnl = sum(t.pnl for t in trades)

        return jsonify({
            'success': True,
            'summary': {
                'total_market_value': total_market_value,
                'total_pnl': total_pnl,
                'pnl_ratio': pnl_ratio,
                'position_count': len(positions),
                'total_trades': len(trades),
                'win_count': len(win_trades),
                'loss_count': len(loss_trades),
                'total_trade_pnl': total_trade_pnl
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取摘要失败: {str(e)}',
            'summary': {}
        })


@app.route('/api/portfolio/positions', methods=['GET'])
def get_positions():
    """获取监控股票列表"""
    if not TRADING_MODULES_OK:
        return jsonify({
            'success': False,
            'message': '交易模块未加载',
            'positions': []
        })

    try:
        storage = TradingStorage()
        positions = storage.get_all_positions()

        position_list = []
        for pos in positions:
            position_list.append({
                'stock_code': pos.stock_code,
                'stock_name': pos.stock_name,
                'quantity': pos.quantity,
                'available_qty': pos.available_qty,
                'cost_price': pos.cost_price,
                'current_price': pos.current_price,
                'pnl': pos.pnl,
                'pnl_ratio': pos.pnl_ratio,
                'entry_date': pos.entry_time.strftime('%Y-%m-%d') if pos.entry_time else '',
                'strategy_name': pos.strategy_name
            })

        return jsonify({
            'success': True,
            'positions': position_list
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取持仓失败: {str(e)}',
            'positions': []
        })


@app.route('/api/portfolio/positions', methods=['POST'])
def add_position():
    """添加监控股票"""
    try:
        data = request.json or {}
        stock_code = data.get('stock_code', '')
        stock_name = data.get('stock_name', '')
        quantity = data.get('quantity', 100)
        cost_price = data.get('cost_price', 0.0)
        current_price = data.get('current_price', cost_price)
        strategy_name = data.get('strategy_name', '手动添加')

        if not stock_code:
            return jsonify({
                'success': False,
                'message': '请输入股票代码'
            })

        if TRADING_MODULES_OK:
            from backend.trading.models import Position
            from datetime import datetime

            storage = TradingStorage()
            position = Position(
                stock_code=stock_code,
                stock_name=stock_name or stock_code,
                quantity=quantity,
                available_qty=quantity,
                cost_price=cost_price,
                current_price=current_price,
                entry_time=datetime.now(),
                strategy_name=strategy_name
            )
            storage.save_position(position)

        return jsonify({
            'success': True,
            'message': '添加成功'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'添加失败: {str(e)}'
        })


@app.route('/api/portfolio/positions/<stock_code>', methods=['DELETE'])
def remove_position(stock_code):
    """删除监控股票"""
    try:
        if TRADING_MODULES_OK:
            storage = TradingStorage()
            storage.delete_position(stock_code)

        return jsonify({
            'success': True,
            'message': '删除成功'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'删除失败: {str(e)}'
        })


@app.route('/api/portfolio/trades', methods=['GET'])
def get_trades():
    """获取交易记录"""
    if not TRADING_MODULES_OK:
        return jsonify({
            'success': False,
            'message': '交易模块未加载',
            'trades': []
        })

    try:
        storage = TradingStorage()
        trades = storage.get_all_trades()

        trade_list = []
        for trade in trades:
            trade_list.append({
                'trade_id': trade.trade_id,
                'stock_code': trade.stock_code,
                'stock_name': trade.stock_name,
                'direction': trade.direction,
                'quantity': trade.quantity,
                'price': trade.price,
                'amount': trade.amount,
                'pnl': trade.pnl,
                'pnl_ratio': trade.pnl_ratio,
                'hold_days': trade.hold_days,
                'trade_time': trade.trade_time.strftime('%Y-%m-%d %H:%M:%S') if trade.trade_time else '',
                'strategy_name': trade.strategy_name
            })

        return jsonify({
            'success': True,
            'trades': trade_list
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取交易记录失败: {str(e)}',
            'trades': []
        })


@app.route('/api/backtest/run', methods=['POST'])
def run_backtest():
    """
    运行回测 - 使用真实回测引擎
    """
    if not CORE_MODULES_OK or not BACKTEST_MODULES_OK:
        return jsonify({
            'success': False,
            'message': '核心模块未加载，无法运行回测'
        })

    try:
        data = request.json or {}

        stock_code = data.get('stock_code', 'sh.600039')
        stock_name = data.get('stock_name', '股票')
        initial_cash = data.get('initial_cash', 100000.0)
        days = data.get('days', 250)
        strategy_name = data.get('strategy', 'enhanced')

        # 获取K线数据
        login()
        df = get_kline_data(stock_code, days=max(days, 120))
        logout()

        if df is None or len(df) < 60:
            return jsonify({
                'success': False,
                'message': f'获取{stock_code}数据失败或数据不足'
            })

        # 创建策略实例
        if strategy_name == 'enhanced':
            from backend.core.strategies.enhanced_strategy import EnhancedMACDKDJStrategy
            strategy = EnhancedMACDKDJStrategy()
        else:
            # 默认使用MACD+KDJ策略
            from backend.core.strategies.enhanced_strategy import EnhancedMACDKDJStrategy
            strategy = EnhancedMACDKDJStrategy({'min_score': 60})

        # 运行回测
        engine = BacktestEngine(initial_cash=initial_cash)
        result = engine.run_single_stock(df, strategy, stock_code, stock_name)

        # 准备返回数据
        equity_history = []
        drawdown_history = []

        for idx, (date, equity) in enumerate(result.equity_curve.items()):
            date_str = date.strftime('%Y-%m-%d') if hasattr(date, 'strftime') else str(date)
            equity_history.append({
                'date': date_str,
                'equity': float(equity)
            })

        for idx, (date, drawdown) in enumerate(result.drawdown_curve.items()):
            date_str = date.strftime('%Y-%m-%d') if hasattr(date, 'strftime') else str(date)
            drawdown_history.append({
                'date': date_str,
                'drawdown': float(drawdown) * 100
            })

        # 准备交易列表
        trade_list = []
        for trade in result.trades:
            if trade.direction == 'SELL':
                entry_date = ''
                entry_price = 0.0
                # 找到对应的买入交易
                for t in result.trades:
                    if t.direction == 'BUY' and t.stock_code == trade.stock_code:
                        entry_date = t.trade_time.strftime('%Y-%m-%d') if hasattr(t.trade_time, 'strftime') else str(t.trade_time)
                        entry_price = float(t.price)

                trade_list.append({
                    'entry_date': entry_date,
                    'exit_date': trade.trade_time.strftime('%Y-%m-%d') if hasattr(trade.trade_time, 'strftime') else str(trade.trade_time),
                    'entry_price': entry_price,
                    'exit_price': float(trade.price),
                    'quantity': int(trade.quantity),
                    'pnl': float(trade.pnl) if trade.pnl else 0.0,
                    'pnl_ratio': float(trade.pnl_ratio) * 100 if trade.pnl_ratio else 0.0
                })

        win_trades = [t for t in trade_list if t.get('pnl', 0) > 0]
        loss_trades = [t for t in trade_list if t.get('pnl', 0) <= 0]

        return jsonify({
            'success': True,
            'result': {
                'initial_cash': float(result.initial_cash),
                'final_equity': float(result.final_equity),
                'total_return': float(result.total_return) * 100,
                'annual_return': float(result.annual_return) * 100,
                'max_drawdown': float(result.max_drawdown) * 100,
                'sharpe_ratio': float(result.sharpe_ratio),
                'calmar_ratio': float(result.calmar_ratio),
                'total_trades': int(result.total_trades),
                'win_count': len(win_trades),
                'loss_count': len(loss_trades),
                'win_rate': float(result.win_rate) * 100,
                'avg_win': float(result.avg_win),
                'avg_loss': float(result.avg_loss),
                'profit_factor': float(result.profit_factor),
                'equity_curve': equity_history,
                'drawdown_curve': drawdown_history,
                'trade_list': trade_list
            }
        })

    except Exception as e:
        print(f"回测异常: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'回测失败: {str(e)}'
        })
