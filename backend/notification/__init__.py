"""实时通知系统模块"""

from .base import (
    Notification,
    NotificationLevel,
    NotificationType,
    BaseNotifier
)
from .manager import NotificationManager
from .templates import NotificationTemplates

__all__ = [
    'Notification',
    'NotificationLevel',
    'NotificationType',
    'BaseNotifier',
    'NotificationManager',
    'NotificationTemplates'
]

# 可选导入（需要requests库）
try:
    from .email_notifier import EmailNotifier
    __all__.append('EmailNotifier')
except ImportError:
    EmailNotifier = None

try:
    from .dingtalk_notifier import DingTalkNotifier
    __all__.append('DingTalkNotifier')
except ImportError:
    DingTalkNotifier = None

try:
    from .wechat_notifier import WechatNotifier
    __all__.append('WechatNotifier')
except ImportError:
    WechatNotifier = None
