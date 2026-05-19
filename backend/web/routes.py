
"""
HTTP 路由定义模块
处理所有页面请求和 API 请求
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
    """选股结果页（占位）"""
    return render_template('index.html', active_page='screener')


@app.route('/portfolio')
def portfolio():
    """组合监控页（占位）"""
    return render_template('index.html', active_page='portfolio')


@app.route('/backtest')
def backtest():
    """回测分析页（占位）"""
    return render_template('index.html', active_page='backtest')


@app.route('/api/analysis/data/&lt;stock_code&gt;', methods=['GET'])
def get_stock_data(stock_code):
    """
    获取股票分析数据 API（占位）

    Args:
        stock_code: 股票代码，如 sh.600039

    Returns:
        JSON 格式的股票数据
    """
    # TODO: 实现真实的数据获取
    # 这里暂时返回空数据
    return jsonify({
        'success': True,
        'code': stock_code,
        'data': []
    })
