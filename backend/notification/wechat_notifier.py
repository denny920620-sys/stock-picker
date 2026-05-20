"""微信通知器模块"""
import json
from typing import Optional, Dict, Any
from .base import BaseNotifier, Notification, NotificationLevel

# 可选导入
try:
    import requests
except ImportError:
    requests = None


class WechatNotifier(BaseNotifier):
    """微信通知器 - 支持Server酱和企业微信应用"""

    def __init__(self,
                 channel: str = "serverchan",
                 sendkey: Optional[str] = None,
                 corpid: Optional[str] = None,
                 corpsecret: Optional[str] = None,
                 agentid: Optional[int] = None,
                 touser: Optional[str] = None,
                 enabled: bool = True):
        """
        初始化微信通知器

        Args:
            channel: 通道类型，"serverchan" (Server酱) 或 "qywx" (企业微信)
            sendkey: Server酱的SendKey (channel=serverchan时必需)
            corpid: 企业ID (channel=qywx时必需)
            corpsecret: 应用Secret (channel=qywx时必需)
            agentid: 应用AgentId (channel=qywx时必需)
            touser: 接收用户 (channel=qywx时可选，默认@all)
            enabled: 是否启用
        """
        super().__init__("WechatNotifier", enabled)
        self.channel = channel
        self.sendkey = sendkey
        self.corpid = corpid
        self.corpsecret = corpsecret
        self.agentid = agentid
        self.touser = touser or "@all"
        self._access_token = None
        self._token_expires = 0

    def _get_access_token(self) -> Optional[str]:
        """
        获取企业微信Access Token

        Returns:
            Access Token或None
        """
        if requests is None:
            return None

        import time
        if self._access_token and time.time() < self._token_expires:
            return self._access_token

        try:
            url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={self.corpid}&corpsecret={self.corpsecret}"
            response = requests.get(url, timeout=10)
            result = response.json()

            if result.get('errcode') == 0:
                self._access_token = result.get('access_token')
                self._token_expires = time.time() + result.get('expires_in', 7200) - 300
                return self._access_token
            else:
                print(f"获取企业微信Access Token失败：{result.get('errmsg', '未知错误')}")
                return None
        except Exception as e:
            print(f"获取企业微信Access Token异常：{e}")
            return None

    def _send_serverchan(self, notification: Notification) -> bool:
        """
        通过Server酱发送通知

        Args:
            notification: 通知对象

        Returns:
            是否发送成功
        """
        if requests is None:
            print("微信通知需要安装 requests 库：pip install requests")
            return False

        try:
            url = f"https://sctapi.ftqq.com/{self.sendkey}.send"

            level_text = {
                NotificationLevel.INFO: "信息",
                NotificationLevel.WARNING: "警告",
                NotificationLevel.ERROR: "错误",
                NotificationLevel.SUCCESS: "成功",
                NotificationLevel.CRITICAL: "紧急"
            }
            level_str = level_text.get(notification.level, "信息")

            data = {
                "title": f"[{level_str}] {notification.title}",
                "desp": notification.to_markdown()
            }

            response = requests.post(url, data=data, timeout=10)
            result = response.json()

            if result.get('code') == 0:
                return True
            else:
                print(f"Server酱通知发送失败：{result.get('message', '未知错误')}")
                return False

        except Exception as e:
            print(f"Server酱通知发送异常：{e}")
            return False

    def _send_qywx(self, notification: Notification) -> bool:
        """
        通过企业微信发送通知

        Args:
            notification: 通知对象

        Returns:
            是否发送成功
        """
        if requests is None:
            print("微信通知需要安装 requests 库：pip install requests")
            return False

        try:
            access_token = self._get_access_token()
            if not access_token:
                return False

            url = f"https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token={access_token}"

            level_text = {
                NotificationLevel.INFO: "信息",
                NotificationLevel.WARNING: "警告",
                NotificationLevel.ERROR: "错误",
                NotificationLevel.SUCCESS: "成功",
                NotificationLevel.CRITICAL: "紧急"
            }
            level_str = level_text.get(notification.level, "信息")

            content = f"{notification.title}\n"
            content += f"级别：{level_str}\n"
            content += f"时间：{notification.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
            if notification.source:
                content += f"来源：{notification.source}\n"
            content += "---\n"
            content += notification.content

            if notification.metadata:
                content += "\n---\n"
                content += "附加信息：\n"
                for k, v in notification.metadata.items():
                    content += f"- {k}：{v}\n"

            data = {
                "touser": self.touser,
                "msgtype": "text",
                "agentid": self.agentid,
                "text": {
                    "content": content
                }
            }

            response = requests.post(url, data=json.dumps(data), timeout=10)
            result = response.json()

            if result.get('errcode') == 0:
                return True
            else:
                print(f"企业微信通知发送失败：{result.get('errmsg', '未知错误')}")
                return False

        except Exception as e:
            print(f"企业微信通知发送异常：{e}")
            return False

    def _send(self, notification: Notification) -> bool:
        """
        发送微信通知

        Args:
            notification: 通知对象

        Returns:
            是否发送成功
        """
        if self.channel == "serverchan":
            return self._send_serverchan(notification)
        elif self.channel == "qywx":
            return self._send_qywx(notification)
        else:
            print(f"不支持的微信通知通道：{self.channel}")
            return False

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> 'WechatNotifier':
        """
        从配置字典创建微信通知器

        Args:
            config: 配置字典，包含：
                - channel: "serverchan" 或 "qywx"
                - sendkey: Server酱的SendKey (channel=serverchan时)
                - corpid: 企业ID (channel=qywx时)
                - corpsecret: 应用Secret (channel=qywx时)
                - agentid: 应用AgentId (channel=qywx时)
                - touser: 接收用户 (channel=qywx时可选)
                - enabled: 是否启用 (可选)

        Returns:
            WechatNotifier实例
        """
        return cls(
            channel=config.get('channel', 'serverchan'),
            sendkey=config.get('sendkey'),
            corpid=config.get('corpid'),
            corpsecret=config.get('corpsecret'),
            agentid=config.get('agentid'),
            touser=config.get('touser'),
            enabled=config.get('enabled', True)
        )
