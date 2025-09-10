"""
SMTP 郵件服務提供商
Author: Shawn
Date: 2025-01-27
"""

import smtplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any, Optional
from .base import EmailProvider, EmailResult


class SMTPProvider(EmailProvider):
    """SMTP 郵件服務提供商"""

    def __init__(self, config: Dict[str, Any]):
        self.smtp_host = config.get("smtp_host")
        self.smtp_port = config.get("smtp_port", 587)
        self.smtp_username = config.get("smtp_username")
        self.smtp_password = config.get("smtp_password")
        self.sender_email = config.get("sender_email")
        self.sender_name = config.get("sender_name", "GisellAI")
        super().__init__(config)

    def _validate_config(self) -> None:
        """驗證 SMTP 配置"""
        required_fields = [
            "smtp_host",
            "smtp_username",
            "smtp_password",
            "sender_email",
        ]
        for field in required_fields:
            if not getattr(self, field):
                raise ValueError(f"SMTP {field} is required")

    def send_verification_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
    ) -> EmailResult:
        """發送驗證郵件"""
        try:
            # 創建郵件
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{self.sender_name} <{self.sender_email}>"
            msg["To"] = to_email

            # 添加 HTML 內容
            html_part = MIMEText(html_content, "html", "utf-8")
            msg.attach(html_part)

            # 添加純文字內容（如果提供）
            if text_content:
                text_part = MIMEText(text_content, "plain", "utf-8")
                msg.attach(text_part)

            # 連接到 SMTP 服務器
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.starttls()
            server.login(self.smtp_username, self.smtp_password)

            # 發送郵件
            text = msg.as_string()
            server.sendmail(self.sender_email, to_email, text)
            server.quit()

            return EmailResult(
                success=True, message_id=f"smtp-{int(time.time())}", provider="smtp"
            )

        except Exception as e:
            return EmailResult(
                success=False, error=f"SMTP error: {str(e)}", provider="smtp"
            )

    def get_provider_name(self) -> str:
        return "smtp"

    def test_connection(self) -> bool:
        """測試 SMTP 連接"""
        try:
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.starttls()
            server.login(self.smtp_username, self.smtp_password)
            server.quit()
            return True
        except:
            return False
