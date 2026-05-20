
"""
数据库操作模块 - SQLite数据存储
"""
import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
import pandas as pd

# 导入交易模块（在需要时再导入）
# from backend.trading.models import Order, Position, Trade, Performance


class StockDatabase:
    """股票数据库"""

    def __init__(self, db_path: str = "data/stock_data.db"):
        """
        初始化数据库

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_tables()
        self._init_trading_tables()

    def _get_connection(self):
        """获取数据库连接"""
        return sqlite3.connect(str(self.db_path))

    def _init_tables(self):
        """初始化数据表"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # K线数据表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS kline_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL,
                date TEXT NOT NULL,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume INTEGER,
                amount REAL,
                turn REAL,
                pctChg REAL,
                UNIQUE(code, date)
            )
        ''')

        # 选股结果表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS screener_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_date TEXT NOT NULL,
                strategy_name TEXT NOT NULL,
                stock_code TEXT NOT NULL,
                stock_name TEXT,
                signal_data TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 索引
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_kline_code ON kline_data(code)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_kline_date ON kline_data(date)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_screener_date ON screener_results(scan_date)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_screener_strategy ON screener_results(strategy_name)')

        conn.commit()
        conn.close()

    def _init_trading_tables(self):
        """初始化交易相关表"""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE NOT NULL,
                stock_code TEXT NOT NULL,
                stock_name TEXT,
                direction TEXT NOT NULL,
                order_type TEXT NOT NULL,
                price REAL,
                quantity INTEGER NOT NULL,
                status TEXT NOT NULL,
                filled_qty INTEGER DEFAULT 0,
                filled_price REAL,
                create_time TEXT NOT NULL,
                update_time TEXT NOT NULL,
                strategy_name TEXT,
                signal_id TEXT,
                retry_count INTEGER DEFAULT 0,
                last_error TEXT,
                is_retryable INTEGER DEFAULT 1,
                broker_order_id TEXT
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                position_id TEXT UNIQUE NOT NULL,
                stock_code TEXT NOT NULL UNIQUE,
                stock_name TEXT,
                quantity INTEGER NOT NULL,
                available_qty INTEGER NOT NULL,
                cost_price REAL NOT NULL,
                current_price REAL,
                stop_loss REAL,
                take_profit REAL,
                entry_time TEXT NOT NULL,
                strategy_name TEXT
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_id TEXT UNIQUE NOT NULL,
                stock_code TEXT NOT NULL,
                stock_name TEXT,
                direction TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                amount REAL NOT NULL,
                trade_time TEXT NOT NULL,
                order_id TEXT,
                strategy_name TEXT,
                pnl REAL,
                pnl_ratio REAL,
                hold_days INTEGER
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_date TEXT NOT NULL UNIQUE,
                total_trades INTEGER,
                win_count INTEGER,
                loss_count INTEGER,
                win_rate REAL,
                total_pnl REAL,
                total_pnl_ratio REAL,
                avg_win REAL,
                avg_loss REAL,
                profit_factor REAL,
                max_drawdown REAL,
                sharpe_ratio REAL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('CREATE INDEX IF NOT EXISTS idx_orders_order_id ON orders(order_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_orders_stock_code ON orders(stock_code)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_positions_stock_code ON positions(stock_code)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_trades_trade_id ON trades(trade_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_trades_stock_code ON trades(stock_code)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_trades_trade_time ON trades(trade_time)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_performance_snapshot_date ON performance(snapshot_date)')

        conn.commit()
        conn.close()

    def save_kline_data(self, code: str, df: pd.DataFrame):
        """
        保存K线数据

        Args:
            code: 股票代码
            df: K线数据DataFrame
        """
        conn = self._get_connection()

        # 转换数据
        records = []
        for _, row in df.iterrows():
            records.append((
                code,
                row.get('date') or row.get('日期'),
                row.get('open') or row.get('开盘价'),
                row.get('high') or row.get('最高价'),
                row.get('low') or row.get('最低价'),
                row.get('close') or row.get('收盘价'),
                int(row.get('volume', 0) or row.get('成交量', 0)),
                row.get('amount'),
                row.get('turn') or row.get('换手率'),
                row.get('pctChg') or row.get('涨跌幅')
            ))

        # 插入数据
        cursor = conn.cursor()
        cursor.executemany('''
            INSERT OR REPLACE INTO kline_data
            (code, date, open, high, low, close, volume, amount, turn, pctChg)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', records)

        conn.commit()
        conn.close()

    def get_kline_data(self, code: str, start_date: Optional[str] = None,
                       end_date: Optional[str] = None) -> Optional[pd.DataFrame]:
        """
        获取K线数据

        Args:
            code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            K线数据DataFrame
        """
        conn = self._get_connection()

        query = 'SELECT * FROM kline_data WHERE code = ?'
        params = [code]

        if start_date:
            query += ' AND date >= ?'
            params.append(start_date)
        if end_date:
            query += ' AND date <= ?'
            params.append(end_date)

        query += ' ORDER BY date'

        df = pd.read_sql(query, conn, params=params)
        conn.close()

        if len(df) == 0:
            return None

        return df

    def save_screener_result(self, scan_date: str, strategy_name: str,
                            stock_code: str, stock_name: Optional[str],
                            signal_data: Dict[str, Any]):
        """
        保存选股结果

        Args:
            scan_date: 扫描日期
            strategy_name: 策略名称
            stock_code: 股票代码
            stock_name: 股票名称
            signal_data: 信号数据
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO screener_results
            (scan_date, strategy_name, stock_code, stock_name, signal_data)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            scan_date,
            strategy_name,
            stock_code,
            stock_name,
            json.dumps(signal_data, ensure_ascii=False)
        ))

        conn.commit()
        conn.close()

    def get_screener_results(self, scan_date: Optional[str] = None,
                            strategy_name: Optional[str] = None) -> List[Dict]:
        """
        获取选股结果

        Args:
            scan_date: 扫描日期
            strategy_name: 策略名称

        Returns:
            选股结果列表
        """
        conn = self._get_connection()

        query = 'SELECT * FROM screener_results WHERE 1=1'
        params = []

        if scan_date:
            query += ' AND scan_date = ?'
            params.append(scan_date)
        if strategy_name:
            query += ' AND strategy_name = ?'
            params.append(strategy_name)

        query += ' ORDER BY scan_date DESC, created_at DESC'

        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()

        results = []
        for row in rows:
            results.append({
                'id': row[0],
                'scan_date': row[1],
                'strategy_name': row[2],
                'stock_code': row[3],
                'stock_name': row[4],
                'signal_data': json.loads(row[5]) if row[5] else None,
                'created_at': row[6]
            })

        conn.close()
        return results

    def save_order(self, order):
        """保存订单"""
        conn = self._get_connection()
        cursor = conn.cursor()

        data = order.to_dict()
        columns = list(data.keys())
        placeholders = ', '.join(['?'] * len(data))
        updates = ', '.join([f'{k}=?' for k in data.keys()])
        values = list(data.values())

        cursor.execute(f'''
            INSERT OR REPLACE INTO orders ({', '.join(columns)})
            VALUES ({placeholders})
        ''', values)

        conn.commit()
        conn.close()

    def get_order(self, order_id: str):
        """获取订单"""
        from backend.trading.models import Order

        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM orders WHERE order_id = ?', (order_id,))
        row = cursor.fetchone()

        if row:
            columns = [desc[0] for desc in cursor.description]
            data = dict(zip(columns, row))
            conn.close()
            return Order.from_dict(data)

        conn.close()
        return None

    def get_all_orders(self):
        """获取所有订单"""
        from backend.trading.models import Order

        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM orders ORDER BY create_time DESC')
        rows = cursor.fetchall()

        columns = [desc[0] for desc in cursor.description]
        orders = []
        for row in rows:
            data = dict(zip(columns, row))
            orders.append(Order.from_dict(data))

        conn.close()
        return orders

    def save_position(self, position):
        """保存持仓"""
        conn = self._get_connection()
        cursor = conn.cursor()

        data = position.to_dict()
        cursor.execute('''
            INSERT OR REPLACE INTO positions
            (position_id, stock_code, stock_name, quantity, available_qty,
             cost_price, current_price, stop_loss, take_profit, entry_time, strategy_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['position_id'], data['stock_code'], data['stock_name'],
            data['quantity'], data['available_qty'], data['cost_price'],
            data['current_price'], data['stop_loss'], data['take_profit'],
            data['entry_time'], data['strategy_name']
        ))

        conn.commit()
        conn.close()

    def get_position(self, stock_code: str):
        """获取持仓"""
        from backend.trading.models import Position

        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM positions WHERE stock_code = ?', (stock_code,))
        row = cursor.fetchone()

        if row:
            columns = [desc[0] for desc in cursor.description]
            data = dict(zip(columns, row))
            conn.close()
            return Position.from_dict(data)

        conn.close()
        return None

    def get_all_positions(self):
        """获取所有持仓"""
        from backend.trading.models import Position

        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM positions')
        rows = cursor.fetchall()

        columns = [desc[0] for desc in cursor.description]
        positions = []
        for row in rows:
            data = dict(zip(columns, row))
            positions.append(Position.from_dict(data))

        conn.close()
        return positions

    def delete_position(self, stock_code: str):
        """删除持仓"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM positions WHERE stock_code = ?', (stock_code,))
        conn.commit()
        conn.close()

    def save_trade(self, trade):
        """保存交易记录"""
        conn = self._get_connection()
        cursor = conn.cursor()

        data = trade.to_dict()
        cursor.execute('''
            INSERT OR REPLACE INTO trades
            (trade_id, stock_code, stock_name, direction, quantity, price,
             amount, trade_time, order_id, strategy_name, pnl, pnl_ratio, hold_days)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['trade_id'], data['stock_code'], data['stock_name'],
            data['direction'], data['quantity'], data['price'],
            data['amount'], data['trade_time'], data['order_id'],
            data['strategy_name'], data['pnl'], data['pnl_ratio'], data['hold_days']
        ))

        conn.commit()
        conn.close()

    def get_all_trades(self):
        """获取所有交易记录"""
        from backend.trading.models import Trade

        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM trades ORDER BY trade_time DESC')
        rows = cursor.fetchall()

        columns = [desc[0] for desc in cursor.description]
        trades = []
        for row in rows:
            data = dict(zip(columns, row))
            trades.append(Trade.from_dict(data))

        conn.close()
        return trades

    def save_performance(self, performance):
        """保存绩效记录"""
        conn = self._get_connection()
        cursor = conn.cursor()

        data = performance.to_dict()
        cursor.execute('''
            INSERT OR REPLACE INTO performance
            (snapshot_date, total_trades, win_count, loss_count, win_rate,
             total_pnl, total_pnl_ratio, avg_win, avg_loss, profit_factor,
             max_drawdown, sharpe_ratio, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['snapshot_date'], data['total_trades'], data['win_count'],
            data['loss_count'], data['win_rate'], data['total_pnl'],
            data['total_pnl_ratio'], data['avg_win'], data['avg_loss'],
            data['profit_factor'], data['max_drawdown'], data['sharpe_ratio'],
            data['created_at']
        ))

        conn.commit()
        conn.close()


# 全局数据库实例
_db_instance: Optional[StockDatabase] = None


def get_database() -> StockDatabase:
    """获取数据库实例"""
    global _db_instance
    if _db_instance is None:
        _db_instance = StockDatabase()
    return _db_instance
