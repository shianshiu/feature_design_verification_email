"""
Author: Shawn
Date: 2025-09-11 00:12:02
LastEditTime: 2025-09-11 00:12:49
"""

"""
Brevo 郵件服務提供商
Author: Shawn
Date: 2025-01-27
"""

import requests
import json
from typing import Dict, Any, Optional
from .base import EmailProvider, EmailResult


class BrevoProvider(EmailProvider):
    """Brevo 郵件服務提供商"""

    def __init__(self, config: Dict[str, Any]):
        self.api_key = config.get("api_key")
        self.sender_email = config.get("sender_email")
        self.sender_name = config.get("sender_name", "GisellAI")
        self.base_url = "https://api.brevo.com/v3/smtp/email"
        super().__init__(config)

    def _validate_config(self) -> None:
        """驗證 Brevo 配置"""
        if not self.api_key:
            raise ValueError("Brevo API key is required")
        if not self.sender_email:
            raise ValueError("Sender email is required")

        if not self.api_key.startswith(("xkeys-", "xkeysib-", "xsmtpsib-")):
            raise ValueError("Invalid Brevo API key format")

    def send_verification_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
    ) -> EmailResult:
        """發送驗證郵件"""
        try:
            headers = {"api-key": self.api_key, "Content-Type": "application/json"}

            data = {
                "sender": {"name": self.sender_name, "email": self.sender_email},
                "to": [{"email": to_email}],
                "subject": subject,
                "htmlContent": html_content,
            }

            if text_content:
                data["textContent"] = text_content

            print(f"🔍 BREVO DEBUG: 發送請求到 {self.base_url}")
            print(
                f"🔍 BREVO DEBUG: 請求數據: {json.dumps(data, indent=2, ensure_ascii=False)}"
            )

            response = requests.post(
                self.base_url, headers=headers, json=data, timeout=30
            )

            print(f"🔍 BREVO DEBUG: 響應狀態碼: {response.status_code}")
            print(f"🔍 BREVO DEBUG: 響應內容: {response.text}")

            if response.status_code == 201:
                result = response.json()
                return EmailResult(
                    success=True, message_id=result.get("messageId"), provider="brevo"
                )
            else:
                return EmailResult(
                    success=False,
                    error=f"Brevo API error: {response.status_code} - {response.text}",
                    provider="brevo",
                )

        except requests.exceptions.RequestException as e:
            return EmailResult(
                success=False, error=f"Network error: {str(e)}", provider="brevo"
            )
        except Exception as e:
            return EmailResult(
                success=False, error=f"Unexpected error: {str(e)}", provider="brevo"
            )

    def get_provider_name(self) -> str:
        return "brevo"

    def test_connection(self) -> bool:
        """測試 Brevo API 連接"""
        try:
            headers = {"api-key": self.api_key}
            response = requests.get(
                "https://api.brevo.com/v3/account", headers=headers, timeout=10
            )
            return response.status_code == 200
        except:
            return False
