"""通知模板模块 - 提供常用的通知模板"""
from typing import Dict, Any, Optional
from datetime import datetime
from .base import Notification, NotificationLevel, NotificationType


class NotificationTemplates:
    """通知模板类"""

    @staticmethod
    def signal_buy(stock_code: str, stock_name: str, price: float,
                   strategy: str, reason: str,
                   metadata: Optional[Dict[str, Any]] = None) -> Notification:
        """
        买入信号通知模板

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            price: 价格
            strategy: 策略名称
            reason: 触发原因
            metadata: 附加信息

        Returns:
            Notification对象
        """
        content = f"""
股票：{stock_name} ({stock_code})
价格：{price:.2f}
策略：{strategy}
原因：{reason}
时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """.strip()

        return Notification(
            title=f"【买入信号】{stock_name}",
            content=content,
            level=NotificationLevel.SUCCESS,
            type=NotificationType.SIGNAL,
            source=strategy,
            metadata=metadata or {
                'stock_code': stock_code,
                'stock_name': stock_name,
                'price': price,
                'action': 'buy'
            }
        )

    @staticmethod
    def signal_sell(stock_code: str, stock_name: str, price: float,
                    strategy: str, reason: str,
                    profit_pct: Optional[float] = None,
                    metadata: Optional[Dict[str, Any]] = None) -> Notification:
        """
        卖出信号通知模板

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            price: 价格
            strategy: 策略名称
            reason: 触发原因
            profit_pct: 盈亏百分比
            metadata: 附加信息

        Returns:
            Notification对象
        """
        profit_text = f"盈亏：{profit_pct:.2%}" if profit_pct is not None else ""

        content = f"""
股票：{stock_name} ({stock_code})
价格：{price:.2f}
策略：{strategy}
原因：{reason}
{profit_text}
时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """.strip()

        return Notification(
            title=f"【卖出信号】{stock_name}",
            content=content,
            level=NotificationLevel.WARNING,
            type=NotificationType.SIGNAL,
            source=strategy,
            metadata=metadata or {
                'stock_code': stock_code,
                'stock_name': stock_name,
                'price': price,
                'profit_pct': profit_pct,
                'action': 'sell'
            }
        )

    @staticmethod
    def order_traded(stock_code: str, stock_name: str,
                     direction: str, quantity: int, price: float,
                     amount: float, order_id: Optional[str] = None,
                     metadata: Optional[Dict[str, Any]] = None) -> Notification:
        """
        订单成交通知模板

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            direction: 方向 "买入" 或 "卖出"
            quantity: 数量
            price: 价格
            amount: 金额
            order_id: 订单ID
            metadata: 附加信息

        Returns:
            Notification对象
        """
        content = f"""
股票：{stock_name} ({stock_code})
方向：{direction}
数量：{quantity}股
价格：{price:.2f}
金额：{amount:.2f}元
时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """.strip()

        if order_id:
            content += f"\n订单号：{order_id}"

        level = NotificationLevel.SUCCESS if direction == "买入" else NotificationLevel.INFO

        return Notification(
            title=f"【订单成交】{direction} {stock_name}",
            content=content,
            level=level,
            type=NotificationType.ORDER,
            source="TradingSystem",
            metadata=metadata or {
                'stock_code': stock_code,
                'stock_name': stock_name,
                'direction': direction,
                'quantity': quantity,
                'price': price,
                'amount': amount,
                'order_id': order_id
            }
        )

    @staticmethod
    def risk_warning(stock_code: str, stock_name: str,
                     warning_type: str, message: str,
                     current_price: Optional[float] = None,
                     metadata: Optional[Dict[str, Any]] = None) -> Notification:
        """
        风险预警通知模板

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            warning_type: 预警类型
            message: 预警信息
            current_price: 当前价格
            metadata: 附加信息

        Returns:
            Notification对象
        """
        content = f"""
股票：{stock_name} ({stock_code})
类型：{warning_type}
信息：{message}
        """.strip()

        if current_price:
            content += f"\n当前价格：{current_price:.2f}"

        content += f"\n时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

        return Notification(
            title=f"【风险预警】{warning_type} - {stock_name}",
            content=content,
            level=NotificationLevel.WARNING,
            type=NotificationType.RISK,
            source="RiskControl",
            metadata=metadata or {
                'stock_code': stock_code,
                'stock_name': stock_name,
                'warning_type': warning_type,
                'current_price': current_price
            }
        )

    @staticmethod
    def risk_critical(stock_code: str, stock_name: str,
                      message: str, action: str,
                      metadata: Optional[Dict[str, Any]] = None) -> Notification:
        """
        紧急风险通知模板

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            message: 信息
            action: 采取的行动
            metadata: 附加信息

        Returns:
            Notification对象
        """
        content = f"""
股票：{stock_name} ({stock_code})
信息：{message}
行动：{action}
时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """.strip()

        return Notification(
            title=f"【紧急风险】{stock_name}",
            content=content,
            level=NotificationLevel.CRITICAL,
            type=NotificationType.RISK,
            source="RiskControl",
            metadata=metadata or {
                'stock_code': stock_code,
                'stock_name': stock_name,
                'action': action
            }
        )

    @staticmethod
    def daily_report(date: Optional[str] = None,
                     total_pnl: Optional[float] = None,
                     pnl_pct: Optional[float] = None,
                     total_value: Optional[float] = None,
                     trade_count: int = 0,
                     position_count: int = 0,
                     metadata: Optional[Dict[str, Any]] = None) -> Notification:
        """
        日报通知模板

        Args:
            date: 日期
            total_pnl: 总盈亏
            pnl_pct: 盈亏百分比
            total_value: 总市值
            trade_count: 交易次数
            position_count: 持仓数
            metadata: 附加信息

        Returns:
            Notification对象
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        content = f"""
日报日期：{date}
        """.strip()

        if total_value is not None:
            content += f"\n总市值：{total_value:,.2f}元"
        if total_pnl is not None:
            content += f"\n总盈亏：{total_pnl:+.2f}元"
        if pnl_pct is not None:
            content += f"\n收益率：{pnl_pct:+.2%}"

        content += f"\n交易次数：{trade_count}次"
        content += f"\n持仓数：{position_count}只"
        content += f"\n报告时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

        level = NotificationLevel.SUCCESS if pnl_pct and pnl_pct > 0 else NotificationLevel.INFO

        return Notification(
            title=f"【日报】{date} 交易日报",
            content=content,
            level=level,
            type=NotificationType.DAILY,
            source="ReportSystem",
            metadata=metadata or {
                'date': date,
                'total_pnl': total_pnl,
                'pnl_pct': pnl_pct,
                'total_value': total_value,
                'trade_count': trade_count,
                'position_count': position_count
            }
        )

    @staticmethod
    def system_alert(message: str, level: NotificationLevel = NotificationLevel.ERROR,
                     metadata: Optional[Dict[str, Any]] = None) -> Notification:
        """
        系统告警通知模板

        Args:
            message: 信息
            level: 级别
            metadata: 附加信息

        Returns:
            Notification对象
        """
        content = f"""
信息：{message}
时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """.strip()

        return Notification(
            title="【系统告警】",
            content=content,
            level=level,
            type=NotificationType.SYSTEM,
            source="System",
            metadata=metadata or {}
        )
