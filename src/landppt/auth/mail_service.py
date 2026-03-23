"""
SMTP mail helpers for authentication flows.
"""

import smtplib
from email.message import EmailMessage

from ..core.config import app_config


class MailService:
    """Thin SMTP wrapper for registration emails"""

    def __init__(self):
        self.host = app_config.smtp_host
        self.port = app_config.smtp_port
        self.username = app_config.smtp_username
        self.password = app_config.smtp_password
        self.use_tls = app_config.smtp_use_tls
        self.from_email = app_config.smtp_from_email or self.username
        self.from_name = app_config.smtp_from_name

    def _ensure_configured(self):
        if not self.host or not self.from_email:
            raise ValueError("SMTP 未配置完成，暂时无法发送验证码")

    def send_registration_code(self, email: str, code: str, expires_in_seconds: int):
        self._ensure_configured()

        message = EmailMessage()
        message["Subject"] = "LandPPT 注册验证码"
        message["From"] = f"{self.from_name} <{self.from_email}>"
        message["To"] = email
        minutes = max(1, expires_in_seconds // 60)
        message.set_content(
            f"您好，\n\n您的 LandPPT 注册验证码是：{code}\n"
            f"验证码将在 {minutes} 分钟后过期。\n"
            "如果这不是您的操作，请忽略本邮件。\n"
        )

        with smtplib.SMTP(self.host, self.port, timeout=10) as server:
            if self.use_tls:
                server.starttls()
            if self.username and self.password:
                server.login(self.username, self.password)
            server.send_message(message)


mail_service = MailService()


def get_mail_service() -> MailService:
    return mail_service
