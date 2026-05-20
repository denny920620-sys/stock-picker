"""邮件通知器模块"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from typing import Optional, List, Dict, Any
from .base import BaseNotifier, Notification, NotificationLevel


class EmailNotifier(BaseNotifier):
    """邮件通知器 - 基于SMTP协议"""

    def __init__(self,
                 smtp_host: str,
                 smtp_port: int,
                 username: str,
                 password: str,
                 from_email: str,
                 to_emails: List[str],
                 use_ssl: bool = True,
                 use_tls: bool = False,
                 enabled: bool = True):
        """
        初始化邮件通知器

        Args:
            smtp_host: SMTP服务器地址
            smtp_port: SMTP服务器端口
            username: 登录用户名
            password: 登录密码
            from_email: 发件人邮箱
            to_emails: 收件人邮箱列表
            use_ssl: 是否使用SSL
            use_tls: 是否使用TLS
            enabled: 是否启用
        """
        super().__init__("EmailNotifier", enabled)
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.from_email = from_email
        self.to_emails = to_emails
        self.use_ssl = use_ssl
        self.use_tls = use_tls

    def _send(self, notification: Notification) -> bool:
        """
        发送邮件通知

        Args:
            notification: 通知对象

        Returns:
            是否发送成功
        """
        try:
            # 创建邮件
            msg = MIMEMultipart()
            msg['From'] = Header(self.from_email)
            msg['To'] = Header(", ".join(self.to_emails))

            # 构建标题
            level_prefix = {
                NotificationLevel.INFO: "[信息]",
                NotificationLevel.WARNING: "[警告]",
                NotificationLevel.ERROR: "[错误]",
                NotificationLevel.SUCCESS: "[成功]",
                NotificationLevel.CRITICAL: "[紧急]"
            }
            prefix = level_prefix.get(notification.level, "")
            subject = f"{prefix} {notification.title}"
            msg['Subject'] = Header(subject)

            # 添加HTML内容
            html_content = notification.to_html()
            msg.attach(MIMEText(html_content, 'html', 'utf-8'))

            # 连接SMTP服务器并发送
            if self.use_ssl:
                server = smtplib.SMTP_SSL(self.smtp_host, self.smtp_port)
            else:
                server = smtplib.SMTP(self.smtp_host, self.smtp_port)
                if self.use_tls:
                    server.starttls()

            server.login(self.username, self.password)
            server.sendmail(self.from_email, self.to_emails, msg.as_string())
            server.quit()

            return True

        except Exception as e:
            print(f"邮件发送失败：{e}")
            return False

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> 'EmailNotifier':
        """
        从配置字典创建邮件通知器

        Args:
            config: 配置字典，包含：
                - smtp_host
                - smtp_port
                - username
                - password
                - from_email
                - to_emails
                - use_ssl (可选，默认True)
                - use_tls (可选，默认False)
                - enabled (可选，默认True)

        Returns:
            EmailNotifier实例
        """
        return cls(
            smtp_host=config['smtp_host'],
            smtp_port=config['smtp_port'],
            username=config['username'],
            password=config['password'],
            from_email=config['from_email'],
            to_emails=config['to_emails'],
            use_ssl=config.get('use_ssl', True),
            use_tls=config.get('use_tls', False),
            enabled=config.get('enabled', True)
        )
