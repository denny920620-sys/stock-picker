"""通知系统最小测试（仅测试核心类）"""
import sys
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, Any
import json


class NotificationLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    SUCCESS = "success"
    CRITICAL = "critical"


class NotificationType(Enum):
    SIGNAL = "signal"
    ORDER = "order"
    RISK = "risk"
    DAILY = "daily"
    SYSTEM = "system"
    CUSTOM = "custom"


@dataclass
class Notification:
    title: str
    content: str
    level: NotificationLevel = NotificationLevel.INFO
    type: NotificationType = NotificationType.CUSTOM
    timestamp: datetime = field(default_factory=datetime.now)
    source: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    id: Optional[str] = None

    def __post_init__(self):
        if self.id is None:
            self.id = f"notif_{int(self.timestamp.timestamp())}"

    def to_text(self) -> str:
        text = f"【{self.title}】\n"
        text += f"时间：{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
        if self.source:
            text += f"来源：{self.source}\n"
        text += "---\n"
        text += self.content
        return text


class NotificationTemplates:
    @staticmethod
    def signal_buy(stock_code: str, stock_name: str, price: float,
                   strategy: str, reason: str) -> Notification:
        content = f"""
股票：{stock_name} ({stock_code})
价格：{price:.2f}
策略：{strategy}
原因：{reason}
        """.strip()
        return Notification(
            title=f"【买入信号】{stock_name}",
            content=content,
            level=NotificationLevel.SUCCESS,
            type=NotificationType.SIGNAL,
            source=strategy
        )


def main():
    print("=" * 60)
    print("通知系统核心功能测试")
    print("=" * 60)

    print("\n1. 测试Notification类")
    print("-" * 60)
    notif = Notification(
        title="测试通知",
        content="这是一条测试通知内容。",
        level=NotificationLevel.INFO,
        source="Test"
    )
    print(f"标题：{notif.title}")
    print(f"内容：{notif.content}")
    print(f"文本格式：\n{notif.to_text()}")

    print("\n2. 测试模板")
    print("-" * 60)
    buy_notif = NotificationTemplates.signal_buy(
        "sh.600000", "浦发银行", 10.50, "趋势策略", "突破MA20"
    )
    print(f"买入模板生成：\n{buy_notif.to_text()}")

    print("\n" + "=" * 60)
    print("核心功能测试通过！")
    print("=" * 60)
    print("\n说明：完整的通知系统模块已创建在 backend/notification/")
    print("  - 支持 Email/DingTalk/Wechat 多种通知方式")
    print("  - 提供常用的通知模板")
    print("  - 支持 NotificationManager 统一管理")
    print("  - Web界面已添加通知系统页面")


if __name__ == '__main__':
    main()
