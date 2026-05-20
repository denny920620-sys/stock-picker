"""钉钉通知器模块"""
import json
import hashlib
import hmac
import base64
import time
from typing import Optional, Dict, Any
from urllib.parse import quote_plus
from .base import BaseNotifier, Notification, NotificationLevel

# 可选导入
try:
    import requests
except ImportError:
    requests = None


class DingTalkNotifier(BaseNotifier):
    """钉钉通知器 - 基于钉钉群机器人Webhook"""

    def __init__(self,
                 webhook_url: str,
                 secret: Optional[str] = None,
                 at_mobiles: Optional[list] = None,
                 at_all: bool = False,
                 enabled: bool = True):
        """
        初始化钉钉通知器

        Args:
            webhook_url: 钉钉机器人Webhook URL
            secret: 加签密钥（可选，如设置了安全设置则需要）
            at_mobiles: 需要@的手机号列表
            at_all: 是否@所有人
            enabled: 是否启用
        """
        super().__init__("DingTalkNotifier", enabled)
        self.webhook_url = webhook_url
        self.secret = secret
        self.at_mobiles = at_mobiles or []
        self.at_all = at_all

    def _get_signed_url(self) -> str:
        """
        获取加签后的URL（如果设置了secret）

        Returns:
            完整的URL（包含签名）
        """
        if not self.secret:
            return self.webhook_url

        timestamp = str(round(time.time() * 1000))
        secret_enc = self.secret.encode('utf-8')
        string_to_sign = f"{timestamp}\n{self.secret}"
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        sign = quote_plus(base64.b64encode(hmac_code))

        signed_url = f"{self.webhook_url}&timestamp={timestamp}&sign={sign}"
        return signed_url

    def _send(self, notification: Notification) -> bool:
        """
        发送钉钉通知

        Args:
            notification: 通知对象

        Returns:
            是否发送成功
        """
        if requests is None:
            print("钉钉通知需要安装 requests 库：pip install requests")
            return False

        try:
            url = self._get_signed_url()

            # 构建消息内容
            level_text = {
                NotificationLevel.INFO: "信息",
                NotificationLevel.WARNING: "警告",
                NotificationLevel.ERROR: "错误",
                NotificationLevel.SUCCESS: "成功",
                NotificationLevel.CRITICAL: "紧急"
            }
            level_str = level_text.get(notification.level, "信息")

            # 使用Markdown格式
            markdown_text = f"## {notification.title}\n\n"
            markdown_text += f"**级别**：{level_str}\n\n"
            markdown_text += f"**时间**：{notification.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            if notification.source:
                markdown_text += f"**来源**：{notification.source}\n\n"
            markdown_text += "---\n\n"
            markdown_text += notification.content

            if notification.metadata:
                markdown_text += "\n\n---\n\n"
                markdown_text += "**附加信息**：\n"
                for k, v in notification.metadata.items():
                    markdown_text += f"- {k}：{v}\n"

            # 构建请求体
            data = {
                "msgtype": "markdown",
                "markdown": {
                    "title": notification.title,
                    "text": markdown_text
                },
                "at": {
                    "atMobiles": self.at_mobiles,
                    "isAtAll": self.at_all
                }
            }

            # 发送请求
            headers = {'Content-Type': 'application/json'}
            response = requests.post(url, data=json.dumps(data), headers=headers, timeout=10)
            result = response.json()

            if result.get('errcode') == 0:
                return True
            else:
                print(f"钉钉通知发送失败：{result.get('errmsg', '未知错误')}")
                return False

        except Exception as e:
            print(f"钉钉通知发送异常：{e}")
            return False

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> 'DingTalkNotifier':
        """
        从配置字典创建钉钉通知器

        Args:
            config: 配置字典，包含：
                - webhook_url
                - secret (可选)
                - at_mobiles (可选)
                - at_all (可选，默认False)
                - enabled (可选，默认True)

        Returns:
            DingTalkNotifier实例
        """
        return cls(
            webhook_url=config['webhook_url'],
            secret=config.get('secret'),
            at_mobiles=config.get('at_mobiles', []),
            at_all=config.get('at_all', False),
            enabled=config.get('enabled', True)
        )
