"""
简化版路由 - 先让基本页面工作
"""
from flask import render_template, jsonify, request
from backend.web.app import app
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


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
    """选股结果页"""
    return render_template('screener.html', active_page='screener')


@app.route('/portfolio')
def portfolio():
    """组合监控页"""
    return render_template('portfolio.html', active_page='portfolio')


@app.route('/backtest')
def backtest():
    """回测分析页"""
    return render_template('backtest.html', active_page='backtest')


@app.route('/api/analysis/data/<stock_code>', methods=['GET'])
def get_stock_data(stock_code):
    """简化版股票数据API"""
    return jsonify({
        'success': True,
        'code': stock_code,
        'data': [],
        'message': 'API可用'
    })


@app.route('/api/screener/scan', methods=['POST'])
def run_scan():
    """简化版选股API"""
    return jsonify({
        'success': True,
        'results': [],
        'count': 0,
        'elapsed_seconds': 0.1
    })


@app.route('/api/backtest/run', methods=['POST'])
def run_backtest():
    """简化版回测API"""
    return jsonify({
        'success': True,
        'result': {
            'initial_cash': 100000,
            'final_equity': 105000,
            'total_return': 5.0,
            'annual_return': 5.0,
            'max_drawdown': -2.0,
            'sharpe_ratio': 1.5,
            'calmar_ratio': 2.5,
            'win_rate': 60.0,
            'profit_factor': 1.8,
            'total_trades': 10,
            'equity_curve': [],
            'drawdown_curve': []
        }
    })
