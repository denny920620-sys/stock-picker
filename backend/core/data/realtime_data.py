
# -*- coding: utf-8 -*-
"""
实时行情数据获取模块
支持多种免费数据源
"""
import requests
import time
import re
from datetime import datetime
from typing import Dict, Optional


def get_realtime_price_sina(stock_code: str) -> Optional[Dict]:
    """
    从新浪财经获取实时行情数据

    Args:
        stock_code: 股票代码，如 sh.600039 或 600039

    Returns:
        dict: 包含实时价格数据的字典
    """
    try:
        # 处理代码格式
        if '.' in stock_code:
            market, code = stock_code.split('.')
            if market.lower() in ['sh', 'sse']:
                sina_code = f'sh{code}'
            else:
                sina_code = f'sz{code}'
        else:
            # 默认根据代码长度判断
            if stock_code.startswith('6'):
                sina_code = f'sh{stock_code}'
            else:
                sina_code = f'sz{stock_code}'

        url = f'http://hq.sinajs.cn/list={sina_code}'
        headers = {
            'Referer': 'http://finance.sina.com.cn',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=5)
        response.encoding = 'gbk'
        text = response.text

        # 解析数据
        match = re.search(r'"([^"]+)"', text)
        if not match:
            return None

        data = match.group(1).split(',')
        if len(data) < 32:
            return None

        # 提取字段
        name = data[0]
        open_price = float(data[1]) if data[1] else 0.0
        pre_close = float(data[2]) if data[2] else 0.0
        current_price = float(data[3]) if data[3] else 0.0
        high = float(data[4]) if data[4] else 0.0
        low = float(data[5]) if data[5] else 0.0
        volume = int(float(data[8])) if data[8] else 0
        amount = float(data[9]) if data[9] else 0.0
        buy1 = float(data[10]) if data[10] else 0.0
        sell1 = float(data[20]) if data[20] else 0.0
        date_str = data[30]
        time_str = data[31]

        # 计算涨跌幅
        change = current_price - pre_close if pre_close > 0 else 0.0
        change_pct = (change / pre_close * 100) if pre_close > 0 else 0.0

        return {
            'code': stock_code,
            'name': name,
            'current': current_price,
            'open': open_price,
            'high': high,
            'low': low,
            'pre_close': pre_close,
            'change': change,
            'change_pct': change_pct,
            'volume': volume,
            'amount': amount,
            'buy1': buy1,
            'sell1': sell1,
            'datetime': f'{date_str} {time_str}',
            'source': 'sina',
            'success': True
        }
    except Exception as e:
        print(f'获取实时行情失败: {e}')
        return None


def get_realtime_price_163(stock_code: str) -> Optional[Dict]:
    """
    从网易财经获取实时行情数据

    Args:
        stock_code: 股票代码

    Returns:
        dict: 包含实时价格数据的字典
    """
    try:
        # 处理代码格式
        if '.' in stock_code:
            market, code = stock_code.split('.')
            if market.lower() in ['sh', 'sse']:
                netease_code = f'0{code}'
            else:
                netease_code = f'1{code}'
        else:
            if stock_code.startswith('6'):
                netease_code = f'0{stock_code}'
            else:
                netease_code = f'1{stock_code}'

        url = f'http://api.money.163.com/data/quotation/{netease_code}'
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=5)
        text = response.text

        # 解析JSONP格式
        match = re.search(r'({.*})', text)
        if not match:
            return None

        import json
        data = json.loads(match.group(1))

        quote = data.get('data', {}).get(netease_code, {})
        if not quote:
            return None

        name = quote.get('name', '')
        current_price = float(quote.get('price', 0))
        open_price = float(quote.get('open', 0))
        high = float(quote.get('high', 0))
        low = float(quote.get('low', 0))
        pre_close = float(quote.get('yestclose', 0))
        volume = int(quote.get('volume', 0))
        amount = float(quote.get('turnover', 0))
        change = float(quote.get('updown', 0))
        change_pct = float(quote.get('percent', 0)) * 100

        return {
            'code': stock_code,
            'name': name,
            'current': current_price,
            'open': open_price,
            'high': high,
            'low': low,
            'pre_close': pre_close,
            'change': change,
            'change_pct': change_pct,
            'volume': volume,
            'amount': amount,
            'datetime': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'source': '163',
            'success': True
        }
    except Exception as e:
        print(f'从网易获取实时行情失败: {e}')
        return None


def get_realtime_price(stock_code: str) -> Dict:
    """
    获取实时行情，优先从新浪获取，失败则从网易获取

    Args:
        stock_code: 股票代码

    Returns:
        dict: 包含实时价格数据的字典
    """
    # 优先从新浪获取
    result = get_realtime_price_sina(stock_code)
    if result and result.get('success'):
        return result

    # 备用从网易获取
    result = get_realtime_price_163(stock_code)
    if result and result.get('success'):
        return result

    # 都失败则返回模拟数据
    return generate_mock_realtime_data(stock_code)


def generate_mock_realtime_data(stock_code: str) -> Dict:
    """
    生成模拟实时行情数据

    Args:
        stock_code: 股票代码

    Returns:
        dict: 模拟数据
    """
    import random
    base_price = 8.0 + (hash(stock_code) % 30)
    pre_close = base_price * (1 + random.uniform(-0.02, 0.02))
    current_price = pre_close * (1 + random.uniform(-0.03, 0.03))

    return {
        'code': stock_code,
        'name': '四川路桥' if '600039' in stock_code else '示例股票',
        'current': round(current_price, 2),
        'open': round(pre_close * (1 + random.uniform(-0.01, 0.01)), 2),
        'high': round(max(current_price, pre_close) * (1 + random.uniform(0, 0.02)), 2),
        'low': round(min(current_price, pre_close) * (1 - random.uniform(0, 0.02)), 2),
        'pre_close': round(pre_close, 2),
        'change': round(current_price - pre_close, 2),
        'change_pct': round((current_price - pre_close) / pre_close * 100, 2),
        'volume': random.randint(1000000, 50000000),
        'amount': random.randint(10000000, 500000000),
        'buy1': round(current_price - 0.01, 2),
        'sell1': round(current_price + 0.01, 2),
        'datetime': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'source': 'mock',
        'success': True
    }


def get_multiple_realtime_prices(stock_codes: list) -> Dict[str, Dict]:
    """
    批量获取多只股票的实时行情

    Args:
        stock_codes: 股票代码列表

    Returns:
        dict: 以股票代码为key的实时行情数据
    """
    result = {}
    for code in stock_codes:
        data = get_realtime_price(code)
        result[code] = data
        time.sleep(0.1)  # 避免请求过快
    return result


if __name__ == '__main__':
    # 测试
    print('测试获取实时行情...')
    data = get_realtime_price('sh.600039')
    print(data)
