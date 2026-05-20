"""通知管理器模块"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from .base import (
    Notification,
    NotificationLevel,
    NotificationType,
    BaseNotifier
)


class NotificationManager:
    """
    通知管理器 - 统一管理多个通知器

    功能：
    - 支持添加多个通知器
    - 支持按级别、类型等条件过滤
    - 支持通知历史记录
    """

    def __init__(self):
        """初始化通知管理器"""
        self.notifiers: List[BaseNotifier] = []
        self.history: List[Notification] = []
        self.max_history_size: int = 1000

    def add_notifier(self, notifier: BaseNotifier) -> 'NotificationManager':
        """
        添加通知器

        Args:
            notifier: 通知器实例

        Returns:
            返回自身以支持链式调用
        """
        self.notifiers.append(notifier)
        return self

    def remove_notifier(self, name: str) -> 'NotificationManager':
        """
        移除通知器

        Args:
            name: 通知器名称

        Returns:
            返回自身以支持链式调用
        """
        self.notifiers = [n for n in self.notifiers if n.name != name]
        return self

    def get_notifier(self, name: str) -> Optional[BaseNotifier]:
        """
        获取指定名称的通知器

        Args:
            name: 通知器名称

        Returns:
            通知器实例或None
        """
        for notifier in self.notifiers:
            if notifier.name == name:
                return notifier
        return None

    def send(self, notification: Notification,
             notifier_names: Optional[List[str]] = None) -> Dict[str, bool]:
        """
        发送通知

        Args:
            notification: 通知对象
            notifier_names: 指定通知器名称列表，None表示使用全部

        Returns:
            各通知器的发送结果字典
        """
        results = {}

        # 选择要使用的通知器
        target_notifiers = self.notifiers
        if notifier_names:
            target_notifiers = [n for n in self.notifiers if n.name in notifier_names]

        # 发送通知
        for notifier in target_notifiers:
            results[notifier.name] = notifier.send(notification)

        # 记录到历史
        self._add_to_history(notification)

        return results

    def send_text(self, title: str, content: str,
                  level: NotificationLevel = NotificationLevel.INFO,
                  type: NotificationType = NotificationType.CUSTOM,
                  source: Optional[str] = None,
                  metadata: Optional[Dict[str, Any]] = None,
                  notifier_names: Optional[List[str]] = None) -> Dict[str, bool]:
        """
        便捷方法：发送文本通知

        Args:
            title: 标题
            content: 内容
            level: 级别
            type: 类型
            source: 来源
            metadata: 附加信息
            notifier_names: 指定通知器名称列表

        Returns:
            各通知器的发送结果字典
        """
        notification = Notification(
            title=title,
            content=content,
            level=level,
            type=type,
            source=source,
            metadata=metadata or {}
        )
        return self.send(notification, notifier_names)

    def broadcast(self, title: str, content: str,
                  level: NotificationLevel = NotificationLevel.INFO) -> Dict[str, bool]:
        """
        广播通知（使用全部通知器）

        Args:
            title: 标题
            content: 内容
            level: 级别

        Returns:
            各通知器的发送结果字典
        """
        return self.send_text(title, content, level=level)

    def test_all(self) -> Dict[str, bool]:
        """
        测试所有通知器

        Returns:
            各通知器的测试结果字典
        """
        results = {}
        for notifier in self.notifiers:
            results[notifier.name] = notifier.test()
        return results

    def _add_to_history(self, notification: Notification):
        """
        添加通知到历史记录

        Args:
            notification: 通知对象
        """
        self.history.append(notification)
        # 限制历史记录大小
        if len(self.history) > self.max_history_size:
            self.history = self.history[-self.max_history_size:]

    def get_history(self, limit: int = 100,
                    level: Optional[NotificationLevel] = None,
                    type: Optional[NotificationType] = None) -> List[Notification]:
        """
        获取通知历史

        Args:
            limit: 返回数量限制
            level: 按级别过滤
            type: 按类型过滤

        Returns:
            通知列表
        """
        history = self.history.copy()

        # 过滤
        if level:
            history = [n for n in history if n.level == level]
        if type:
            history = [n for n in history if n.type == type]

        # 返回最新的
        return history[-limit:]

    def clear_history(self):
        """清空历史记录"""
        self.history = []

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> 'NotificationManager':
        """
        从配置字典创建通知管理器

        配置格式：
        {
            "notifiers": [
                {
                    "type": "email",
                    "config": {...}
                },
                {
                    "type": "dingtalk",
                    "config": {...}
                },
                {
                    "type": "wechat",
                    "config": {...}
                }
            ]
        }

        Args:
            config: 配置字典

        Returns:
            NotificationManager实例
        """
        manager = cls()

        notifier_classes = {}

        # 导入各通知器类（延迟导入避免循环）
        try:
            from .email_notifier import EmailNotifier
            notifier_classes['email'] = EmailNotifier
        except ImportError:
            pass

        try:
            from .dingtalk_notifier import DingTalkNotifier
            notifier_classes['dingtalk'] = DingTalkNotifier
        except ImportError:
            pass

        try:
            from .wechat_notifier import WechatNotifier
            notifier_classes['wechat'] = WechatNotifier
        except ImportError:
            pass

        # 创建并添加通知器
        for notifier_config in config.get('notifiers', []):
            notifier_type = notifier_config.get('type')
            notifier_cls = notifier_classes.get(notifier_type)

            if notifier_cls:
                notifier = notifier_cls.from_config(notifier_config.get('config', {}))
                manager.add_notifier(notifier)

        return manager
