
"""
股票选股系统 - 简化版启动脚本
"""
from flask import Flask, render_template, jsonify, request
from pathlib import Path
import sys
from datetime import datetime, timedelta
import random

# 添加模块路径
sys.path.insert(0, str(Path(__file__).parent))

# 导入实时数据模块
try:
    from backend.core.data.realtime_data import get_realtime_price
    has_realtime = True
except Exception as e:
    print(f'实时数据模块导入失败: {e}')
    has_realtime = False

# 初始化Flask
app = Flask(__name__,
            template_folder=str(Path(__file__).parent / 'backend' / 'web' / 'templates'),
            static_folder=str(Path(__file__).parent / 'backend' / 'web' / 'static'),
            static_url_path='/static')

app.config['SECRET_KEY'] = 'dev-secret-key'

# 模拟数据库 - 自选股
watchlist = []
portfolio = []
trades = []

def generate_realistic_data(days=120, base_price=10.0):
    """生成更真实的股票数据"""
    data = []
    current_price = base_price
    date_current = datetime.now() - timedelta(days=days)

    for i in range(days):
        # 更真实的价格波动
        change_pct = random.uniform(-0.05, 0.05)
        open_price = current_price
        close_price = current_price * (1 + change_pct)
        high_price = max(open_price, close_price) * (1 + random.uniform(0, 0.02))
        low_price = min(open_price, close_price) * (1 - random.uniform(0, 0.02))
        volume = random.randint(100000, 5000000)

        # 计算技术指标
        prev_close = data[-1]['close'] if data else close_price

        # MA 均线
        ma5 = sum([d['close'] for d in data[-5:]]) / 5 if len(data) >= 5 else close_price * random.uniform(0.98, 1.02)
        ma10 = sum([d['close'] for d in data[-10:]]) / 10 if len(data) >= 10 else close_price * random.uniform(0.97, 1.03)
        ma20 = sum([d['close'] for d in data[-20:]]) / 20 if len(data) >= 20 else close_price * random.uniform(0.95, 1.05)

        # MACD (简化计算)
        ema12 = close_price * 0.15 + (data[-1]['ema12'] if data else close_price) * 0.85
        ema26 = close_price * 0.075 + (data[-1]['ema26'] if data else close_price) * 0.925
        dif = ema12 - ema26
        dea = dif * 0.2 + (data[-1]['dea'] if data else dif) * 0.8
        macd_bar = (dif - dea) * 2

        # KDJ (简化计算)
        low_min = min([d['low'] for d in data[-9:]] + [low_price])
        high_max = max([d['high'] for d in data[-9:]] + [high_price])
        rsv = (close_price - low_min) / (high_max - low_min) * 100 if high_max != low_min else 50
        k = rsv * 0.33 + (data[-1]['k'] if data else 50) * 0.67
        d_val = k * 0.33 + (data[-1]['d'] if data else 50) * 0.67
        j = 3 * k - 2 * d_val

        # RSI
        gains = [d['close'] - d['open'] for d in data[-6:] if d['close'] > d['open']]
        losses = [d['open'] - d['close'] for d in data[-6:] if d['close'] < d['open']]
        avg_gain = sum(gains) / 6 if gains else 0
        avg_loss = sum(losses) / 6 if losses else 1
        rsi6 = 100 - (100 / (1 + avg_gain / avg_loss))

        # BOLL
        boll_mid = ma20
        std = (sum([(d['close'] - boll_mid) ** 2 for d in data[-20:]]) / 20) ** 0.5 if len(data) >= 20 else close_price * 0.05
        boll_upper = boll_mid + 2 * std
        boll_lower = boll_mid - 2 * std

        # CCI
        tp = (high_price + low_price + close_price) / 3
        ma_tp = sum([(d['high'] + d['low'] + d['close']) / 3 for d in data[-20:]] + [tp]) / 20
        md = sum([abs(((d['high'] + d['low'] + d['close']) / 3) - ma_tp) for d in data[-20:]]) / 20 if data else 1
        cci = (tp - ma_tp) / (0.015 * md) if md != 0 else 0

        # WR
        wr = -100 * (high_max - close_price) / (high_max - low_min) if high_max != low_min else -50

        # OBV
        obv = (data[-1]['obv'] if data else 1000000) + (volume if close_price >= prev_close else -volume)

        # DMI (简化)
        pdi = random.uniform(10, 40)
        mdi = random.uniform(10, 40)
        adx = random.uniform(20, 40)

        data.append({
            'date': date_current.strftime('%Y-%m-%d'),
            'open': round(open_price, 2),
            'high': round(high_price, 2),
            'low': round(low_price, 2),
            'close': round(close_price, 2),
            'volume': volume,
            'ma5': round(ma5, 2),
            'ma10': round(ma10, 2),
            'ma20': round(ma20, 2),
            'dif': round(dif, 4),
            'dea': round(dea, 4),
            'macd_bar': round(macd_bar, 4),
            'k': round(k, 2),
            'd': round(d_val, 2),
            'j': round(j, 2),
            'rsi6': round(rsi6, 2),
            'rsi12': round(rsi6 * 0.9 + random.uniform(-5, 5), 2),
            'rsi24': round(rsi6 * 0.85 + random.uniform(-5, 5), 2),
            'boll_upper': round(boll_upper, 2),
            'boll_mid': round(boll_mid, 2),
            'boll_lower': round(boll_lower, 2),
            'cci': round(cci, 2),
            'wr': round(wr, 2),
            'obv': obv,
            'pdi': round(pdi, 2),
            'mdi': round(mdi, 2),
            'adx': round(adx, 2),
            'ema12': ema12,
            'ema26': ema26
        })

        current_price = close_price
        date_current += timedelta(days=1)

    return data

# 生成周K数据
def generate_week_data(day_data):
    week_data = []
    for i in range(0, len(day_data), 5):
        chunk = day_data[i:i+5]
        if chunk:
            week_data.append({
                'date': chunk[-1]['date'],
                'open': chunk[0]['open'],
                'high': max(d['high'] for d in chunk),
                'low': min(d['low'] for d in chunk),
                'close': chunk[-1]['close'],
                'volume': sum(d['volume'] for d in chunk),
                'ma5': chunk[-1]['ma5'],
                'ma10': chunk[-1]['ma10'],
                'ma20': chunk[-1]['ma20'],
                'dif': chunk[-1]['dif'],
                'dea': chunk[-1]['dea'],
                'macd_bar': chunk[-1]['macd_bar'],
                'k': chunk[-1]['k'],
                'd': chunk[-1]['d'],
                'j': chunk[-1]['j'],
                'rsi6': chunk[-1]['rsi6'],
                'rsi12': chunk[-1]['rsi12'],
                'rsi24': chunk[-1]['rsi24'],
                'boll_upper': chunk[-1]['boll_upper'],
                'boll_mid': chunk[-1]['boll_mid'],
                'boll_lower': chunk[-1]['boll_lower'],
                'cci': chunk[-1]['cci'],
                'wr': chunk[-1]['wr'],
                'obv': chunk[-1]['obv'],
                'pdi': chunk[-1]['pdi'],
                'mdi': chunk[-1]['mdi'],
                'adx': chunk[-1]['adx']
            })
    return week_data

# 生成月K数据
def generate_month_data(day_data):
    month_data = []
    for i in range(0, len(day_data), 22):
        chunk = day_data[i:i+22]
        if chunk:
            month_data.append({
                'date': chunk[-1]['date'],
                'open': chunk[0]['open'],
                'high': max(d['high'] for d in chunk),
                'low': min(d['low'] for d in chunk),
                'close': chunk[-1]['close'],
                'volume': sum(d['volume'] for d in chunk),
                'ma5': chunk[-1]['ma5'],
                'ma10': chunk[-1]['ma10'],
                'ma20': chunk[-1]['ma20'],
                'dif': chunk[-1]['dif'],
                'dea': chunk[-1]['dea'],
                'macd_bar': chunk[-1]['macd_bar'],
                'k': chunk[-1]['k'],
                'd': chunk[-1]['d'],
                'j': chunk[-1]['j'],
                'rsi6': chunk[-1]['rsi6'],
                'rsi12': chunk[-1]['rsi12'],
                'rsi24': chunk[-1]['rsi24'],
                'boll_upper': chunk[-1]['boll_upper'],
                'boll_mid': chunk[-1]['boll_mid'],
                'boll_lower': chunk[-1]['boll_lower'],
                'cci': chunk[-1]['cci'],
                'wr': chunk[-1]['wr'],
                'obv': chunk[-1]['obv'],
                'pdi': chunk[-1]['pdi'],
                'mdi': chunk[-1]['mdi'],
                'adx': chunk[-1]['adx']
            })
    return month_data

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

@app.route('/watchlist')
def watchlist_page():
    """自选股页"""
    return render_template('watchlist.html', active_page='watchlist')

@app.route('/api/analysis/data/<stock_code>', methods=['GET'])
def get_stock_data(stock_code):
    """获取股票分析数据API"""
    days = request.args.get('days', 120, type=int)
    period = request.args.get('period', 'day')

    base_price = 8.0 + (hash(stock_code) % 20)
    day_data = generate_realistic_data(days, base_price)

    if period == 'week':
        data = generate_week_data(day_data)
    elif period == 'month':
        data = generate_month_data(day_data)
    else:
        data = day_data

    return jsonify({
        'success': True,
        'code': stock_code,
        'name': '四川路桥' if '600039' in stock_code else '示例股票',
        'data': data
    })

@app.route('/api/screener/scan', methods=['POST'])
def run_scan():
    """执行选股扫描"""
    return jsonify({'success': True, 'results': [], 'count': 0})

@app.route('/api/screener/results', methods=['GET'])
def get_scan_results():
    """获取选股扫描结果"""
    return jsonify({'success': True, 'results': [], 'count': 0})

@app.route('/api/screener/strategies', methods=['GET'])
def get_strategies():
    """获取可用策略列表 - 带说明"""
    strategies = [
        {
            'id': 'pregnancy',
            'name': '孕线擒牛战法',
            'description': 'K线形态：前一根K线完全包含后一根K线，是反转信号。'
        },
        {
            'id': 'bottom_volume',
            'name': '底量超顶量战法',
            'description': '成交量：底部成交量超过前期顶部成交量，是资金介入信号。'
        },
        {
            'id': 'macd_kdj',
            'name': 'MACD+KDJ共振',
            'description': '技术指标：MACD和KDJ同时出现买入信号，胜率更高。'
        }
    ]
    return jsonify({'success': True, 'strategies': strategies})

# 实时行情API
@app.route('/api/realtime/<stock_code>', methods=['GET'])
def get_realtime_quote(stock_code):
    """获取股票实时行情"""
    try:
        if has_realtime:
            data = get_realtime_price(stock_code)
            return jsonify(data)
        else:
            # 生成模拟实时数据
            from backend.core.data.realtime_data import generate_mock_realtime_data
            data = generate_mock_realtime_data(stock_code)
            return jsonify(data)
    except Exception as e:
        print(f'获取实时行情出错: {e}')
        # 返回模拟数据
        from backend.core.data.realtime_data import generate_mock_realtime_data
        return jsonify(generate_mock_realtime_data(stock_code))

@app.route('/api/realtime/batch', methods=['POST'])
def get_batch_realtime_quotes():
    """批量获取实时行情"""
    try:
        data = request.json or {}
        stock_codes = data.get('codes', [])

        results = {}
        for code in stock_codes:
            if has_realtime:
                results[code] = get_realtime_price(code)
            else:
                from backend.core.data.realtime_data import generate_mock_realtime_data
                results[code] = generate_mock_realtime_data(code)

        return jsonify({'success': True, 'data': results})
    except Exception as e:
        print(f'批量获取实时行情出错: {e}')
        return jsonify({'success': False, 'message': str(e)})

# 自选股API
@app.route('/api/watchlist', methods=['GET'])
def get_watchlist():
    """获取自选股列表"""
    return jsonify({'success': True, 'watchlist': watchlist})

@app.route('/api/watchlist/add', methods=['POST'])
def add_to_watchlist():
    """添加到自选股"""
    data = request.json or {}
    stock_code = data.get('code')
    stock_name = data.get('name', stock_code)
    if stock_code and stock_code not in [s['code'] for s in watchlist]:
        watchlist.append({
            'code': stock_code,
            'name': stock_name,
            'add_date': datetime.now().strftime('%Y-%m-%d')
        })
    return jsonify({'success': True, 'message': '添加成功'})

@app.route('/api/watchlist/<stock_code>', methods=['DELETE'])
def remove_from_watchlist(stock_code):
    """从自选股删除"""
    global watchlist
    watchlist = [s for s in watchlist if s['code'] != stock_code]
    return jsonify({'success': True, 'message': '删除成功'})

# 组合/股票监控API
@app.route('/api/portfolio/summary', methods=['GET'])
def get_portfolio_summary():
    """获取股票监控摘要"""
    return jsonify({
        'success': True,
        'summary': {
            'total_market_value': 125000.00,
            'total_pnl': 5000.00,
            'pnl_ratio': 4.17,
            'position_count': len(portfolio),
            'total_trades': len(trades),
            'win_count': len([t for t in trades if t.get('pnl', 0) > 0]),
            'loss_count': len([t for t in trades if t.get('pnl', 0) <= 0]),
            'total_trade_pnl': sum(t.get('pnl', 0) for t in trades)
        }
    })

@app.route('/api/portfolio/positions', methods=['GET'])
def get_positions():
    """获取监控股票列表"""
    return jsonify({'success': True, 'positions': portfolio})

@app.route('/api/portfolio/positions', methods=['POST'])
def add_position():
    """添加监控股票"""
    data = request.json or {}
    stock_code = data.get('code')
    if stock_code and stock_code not in [p['code'] for p in portfolio]:
        portfolio.append({
            'code': stock_code,
            'name': data.get('name', stock_code),
            'quantity': data.get('quantity', 100),
            'cost_price': data.get('cost_price', 10.0),
            'current_price': data.get('cost_price', 10.0) * 1.02,
            'pnl': data.get('cost_price', 10.0) * 2,
            'pnl_ratio': 2.0,
            'add_date': datetime.now().strftime('%Y-%m-%d')
        })
    return jsonify({'success': True, 'message': '添加成功'})

@app.route('/api/portfolio/positions/<stock_code>', methods=['DELETE'])
def remove_position(stock_code):
    """删除监控股票"""
    global portfolio
    portfolio = [p for p in portfolio if p['code'] != stock_code]
    return jsonify({'success': True, 'message': '删除成功'})

@app.route('/api/portfolio/trades', methods=['GET'])
def get_trades():
    """获取交易记录"""
    return jsonify({'success': True, 'trades': trades})

@app.route('/api/backtest/run', methods=['POST'])
def run_backtest():
    """运行回测 - 简化版"""
    from datetime import datetime, timedelta
    import random

    data = request.json or {}
    initial_cash = data.get('initial_cash', 100000.0)
    days = data.get('days', 250)

    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    equity_history = []
    drawdown_history = []

    current_equity = initial_cash
    peak_equity = initial_cash
    date_current = start_date

    for i in range(days):
        daily_return = random.uniform(-0.02, 0.025)
        current_equity = current_equity * (1 + daily_return)

        if current_equity > peak_equity:
            peak_equity = current_equity

        drawdown = (current_equity - peak_equity) / peak_equity * 100

        equity_history.append({
            'date': date_current.strftime('%Y-%m-%d'),
            'equity': current_equity
        })
        drawdown_history.append({
            'date': date_current.strftime('%Y-%m-%d'),
            'drawdown': drawdown
        })

        date_current += timedelta(days=1)

    final_equity = equity_history[-1]['equity']
    total_return = (final_equity - initial_cash) / initial_cash * 100
    annual_return = ((final_equity / initial_cash) ** (252 / days) - 1) * 100
    max_drawdown = min([d['drawdown'] for d in drawdown_history]) if drawdown_history else 0

    # 生成示例交易
    sample_trades = []
    for i in range(10):
        trade_date = start_date + timedelta(days=random.randint(30, days-30))
        pnl = random.uniform(-1000, 2000)
        sample_trades.append({
            'date': trade_date.strftime('%Y-%m-%d'),
            'code': f'SH{600000 + i}',
            'name': f'股票{i+1}',
            'direction': '买入' if pnl > 0 else '卖出',
            'quantity': random.randint(100, 1000),
            'price': random.uniform(5, 50),
            'pnl': pnl,
            'pnl_ratio': random.uniform(-5, 10)
        })

    return jsonify({
        'success': True,
        'result': {
            'initial_cash': initial_cash,
            'final_equity': final_equity,
            'total_return': total_return,
            'annual_return': annual_return,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': 1.25,
            'calmar_ratio': 0.85,
            'total_trades': len(sample_trades),
            'win_count': len([t for t in sample_trades if t['pnl'] > 0]),
            'loss_count': len([t for t in sample_trades if t['pnl'] <= 0]),
            'win_rate': (len([t for t in sample_trades if t['pnl'] > 0]) / len(sample_trades) * 100) if sample_trades else 0,
            'avg_win': 1500,
            'avg_loss': 800,
            'profit_factor': 1.875,
            'equity_curve': equity_history,
            'drawdown_curve': drawdown_history,
            'trade_list': sample_trades
        }
    })

if __name__ == '__main__':
    print("=" * 60)
    print("  股票选股系统 - Web 界面")
    print("=" * 60)
    print("  访问地址: http://localhost:5000")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=True)
