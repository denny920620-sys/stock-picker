"""通知系统基础模块"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, Any, List
from datetime import datetime
import json


class NotificationLevel(Enum):
    """通知级别"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    SUCCESS = "success"
    CRITICAL = "critical"


class NotificationType(Enum):
    """通知类型"""
    SIGNAL = "signal"          # 交易信号
    ORDER = "order"            # 订单通知
    RISK = "risk"              # 风险预警
    DAILY = "daily"            # 日报
    SYSTEM = "system"          # 系统通知
    CUSTOM = "custom"          # 自定义


@dataclass
class Notification:
    """通知数据类"""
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

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'level': self.level.value,
            'type': self.type.value,
            'timestamp': self.timestamp.isoformat(),
            'source': self.source,
            'metadata': self.metadata
        }

    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False)

    def to_markdown(self) -> str:
        """转换为Markdown格式"""
        level_emoji = {
            NotificationLevel.INFO: "ℹ️",
            NotificationLevel.WARNING: "⚠️",
            NotificationLevel.ERROR: "❌",
            NotificationLevel.SUCCESS: "✅",
            NotificationLevel.CRITICAL: "🚨"
        }
        emoji = level_emoji.get(self.level, "")

        md = f"# {emoji} {self.title}\n\n"
        md += f"**时间**：{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        if self.source:
            md += f"**来源**：{self.source}\n\n"
        md += "---\n\n"
        md += self.content

        if self.metadata:
            md += "\n\n---\n\n"
            md += "**附加信息**：\n"
            for k, v in self.metadata.items():
                md += f"- {k}：{v}\n"

        return md

    def to_html(self) -> str:
        """转换为HTML格式"""
        level_color = {
            NotificationLevel.INFO: "#17a2b8",
            NotificationLevel.WARNING: "#ffc107",
            NotificationLevel.ERROR: "#dc3545",
            NotificationLevel.SUCCESS: "#28a745",
            NotificationLevel.CRITICAL: "#6f42c1"
        }
        color = level_color.get(self.level, "#6c757d")

        html = f"<div style='border-left:4px solid {color};padding:15px;'>"
        html += f"<h3 style='margin-top:0;color:{color};'>{self.title}</h3>"
        html += f"<p style='color:#666;font-size:12px;margin:5px 0;'>"
        html += f"{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
        if self.source:
            html += f" | {self.source}"
        html += "</p>"
        html += f"<div style='margin-top:10px;'>{self.content.replace(chr(10), '<br>')}</div>"

        if self.metadata:
            html += "<div style='margin-top:15px;border-top:1px solid #eee;padding-top:10px;'>"
            html += "<p style='font-weight:bold;margin:0;'>附加信息：</p>"
            html += "<ul style='margin:5px 0;padding-left:20px;'>"
            for k, v in self.metadata.items():
                html += f"<li>{k}：{v}</li>"
            html += "</ul></div>"

        html += "</div>"
        return html

    def to_text(self) -> str:
        """转换为纯文本格式"""
        text = f"【{self.title}】\n"
        text += f"时间：{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
        if self.source:
            text += f"来源：{self.source}\n"
        text += "---\n"
        text += self.content

        if self.metadata:
            text += "\n\n---\n"
            text += "附加信息：\n"
            for k, v in self.metadata.items():
                text += f"- {k}：{v}\n"

        return text


class BaseNotifier:
    """通知器基类"""

    def __init__(self, name: str, enabled: bool = True):
        """
        初始化通知器

        Args:
            name: 通知器名称
            enabled: 是否启用
        """
        self.name = name
        self.enabled = enabled

    def send(self, notification: Notification) -> bool:
        """
        发送通知

        Args:
            notification: 通知对象

        Returns:
            是否发送成功
        """
        if not self.enabled:
            return False
        return self._send(notification)

    def _send(self, notification: Notification) -> bool:
        """
        实际发送通知的方法，子类必须实现

        Args:
            notification: 通知对象

        Returns:
            是否发送成功
        """
        raise NotImplementedError("子类必须实现_send方法")

    def send_text(self, title: str, content: str,
                  level: NotificationLevel = NotificationLevel.INFO,
                  type: NotificationType = NotificationType.CUSTOM,
                  source: Optional[str] = None,
                  metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        便捷方法：发送文本通知

        Args:
            title: 标题
            content: 内容
            level: 级别
            type: 类型
            source: 来源
            metadata: 附加信息

        Returns:
            是否发送成功
        """
        notification = Notification(
            title=title,
            content=content,
            level=level,
            type=type,
            source=source,
            metadata=metadata or {}
        )
        return self.send(notification)

    def test(self) -> bool:
        """
        测试通知器是否正常工作

        Returns:
            测试是否成功
        """
        test_notif = Notification(
            title="测试通知",
            content=f"这是一条来自 {self.name} 的测试通知。\n测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            level=NotificationLevel.INFO,
            type=NotificationType.SYSTEM,
            source=self.name
        )
        return self.send(test_notif)
