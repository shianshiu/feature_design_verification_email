# 郵件服務提供商接口設計

## 概述

為了支持多種郵件服務提供商，我們設計了一個統一的接口，使得系統可以輕鬆切換不同的郵件服務。

## 接口定義

### EmailProvider 抽象基類

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass

@dataclass
class EmailResult:
    """郵件發送結果"""
    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None
    provider: Optional[str] = None

class EmailProvider(ABC):
    """郵件服務提供商抽象基類"""
    
    def __init__(self, config: Dict[str, Any]):
        """初始化郵件服務提供商"""
        self.config = config
        self._validate_config()
    
    @abstractmethod
    def _validate_config(self) -> None:
        """驗證配置參數"""
        pass
    
    @abstractmethod
    def send_verification_email(
        self, 
        to_email: str, 
        subject: str, 
        html_content: str,
        text_content: Optional[str] = None
    ) -> EmailResult:
        """發送驗證郵件"""
        pass
    
    @abstractmethod
    def get_provider_name(self) -> str:
        """獲取提供商名稱"""
        pass
    
    def test_connection(self) -> bool:
        """測試連接（可選實現）"""
        return True
```

## 實現範例

### 1. Brevo 提供商

```python
import requests
from typing import Dict, Any, Optional
from .base import EmailProvider, EmailResult

class BrevoProvider(EmailProvider):
    """Brevo 郵件服務提供商"""
    
    def __init__(self, config: Dict[str, Any]):
        self.api_key = config.get('api_key')
        self.sender_email = config.get('sender_email')
        self.sender_name = config.get('sender_name', 'GisellAI')
        self.base_url = "https://api.brevo.com/v3/smtp/email"
        super().__init__(config)
    
    def _validate_config(self) -> None:
        """驗證 Brevo 配置"""
        if not self.api_key:
            raise ValueError("Brevo API key is required")
        if not self.sender_email:
            raise ValueError("Sender email is required")
        
        if not self.api_key.startswith(('xkeys-', 'xkeysib-', 'xsmtpsib-')):
            raise ValueError("Invalid Brevo API key format")
    
    def send_verification_email(
        self, 
        to_email: str, 
        subject: str, 
        html_content: str,
        text_content: Optional[str] = None
    ) -> EmailResult:
        """發送驗證郵件"""
        try:
            headers = {
                "api-key": self.api_key,
                "Content-Type": "application/json"
            }
            
            data = {
                "sender": {
                    "name": self.sender_name,
                    "email": self.sender_email
                },
                "to": [{"email": to_email}],
                "subject": subject,
                "htmlContent": html_content
            }
            
            if text_content:
                data["textContent"] = text_content
            
            response = requests.post(
                self.base_url,
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 201:
                result = response.json()
                return EmailResult(
                    success=True,
                    message_id=result.get("messageId"),
                    provider="brevo"
                )
            else:
                return EmailResult(
                    success=False,
                    error=f"Brevo API error: {response.status_code} - {response.text}",
                    provider="brevo"
                )
                
        except requests.exceptions.RequestException as e:
            return EmailResult(
                success=False,
                error=f"Network error: {str(e)}",
                provider="brevo"
            )
        except Exception as e:
            return EmailResult(
                success=False,
                error=f"Unexpected error: {str(e)}",
                provider="brevo"
            )
    
    def get_provider_name(self) -> str:
        return "brevo"
    
    def test_connection(self) -> bool:
        """測試 Brevo API 連接"""
        try:
            headers = {"api-key": self.api_key}
            response = requests.get(
                "https://api.brevo.com/v3/account",
                headers=headers,
                timeout=10
            )
            return response.status_code == 200
        except:
            return False
```

### 2. SMTP 提供商

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any, Optional
from .base import EmailProvider, EmailResult

class SMTPProvider(EmailProvider):
    """SMTP 郵件服務提供商"""
    
    def __init__(self, config: Dict[str, Any]):
        self.smtp_host = config.get('smtp_host')
        self.smtp_port = config.get('smtp_port', 587)
        self.smtp_username = config.get('smtp_username')
        self.smtp_password = config.get('smtp_password')
        self.sender_email = config.get('sender_email')
        self.sender_name = config.get('sender_name', 'GisellAI')
        super().__init__(config)
    
    def _validate_config(self) -> None:
        """驗證 SMTP 配置"""
        required_fields = ['smtp_host', 'smtp_username', 'smtp_password', 'sender_email']
        for field in required_fields:
            if not getattr(self, field):
                raise ValueError(f"SMTP {field} is required")
    
    def send_verification_email(
        self, 
        to_email: str, 
        subject: str, 
        html_content: str,
        text_content: Optional[str] = None
    ) -> EmailResult:
        """發送驗證郵件"""
        try:
            # 創建郵件
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f"{self.sender_name} <{self.sender_email}>"
            msg['To'] = to_email
            
            # 添加 HTML 內容
            html_part = MIMEText(html_content, 'html', 'utf-8')
            msg.attach(html_part)
            
            # 添加純文字內容（如果提供）
            if text_content:
                text_part = MIMEText(text_content, 'plain', 'utf-8')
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
                success=True,
                message_id=f"smtp-{int(time.time())}",
                provider="smtp"
            )
            
        except Exception as e:
            return EmailResult(
                success=False,
                error=f"SMTP error: {str(e)}",
                provider="smtp"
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
```

### 3. SendGrid 提供商

```python
import sendgrid
from sendgrid.helpers.mail import Mail, Email, To, Content
from typing import Dict, Any, Optional
from .base import EmailProvider, EmailResult

class SendGridProvider(EmailProvider):
    """SendGrid 郵件服務提供商"""
    
    def __init__(self, config: Dict[str, Any]):
        self.api_key = config.get('api_key')
        self.sender_email = config.get('sender_email')
        self.sender_name = config.get('sender_name', 'GisellAI')
        self.sg = sendgrid.SendGridAPIClient(api_key=self.api_key)
        super().__init__(config)
    
    def _validate_config(self) -> None:
        """驗證 SendGrid 配置"""
        if not self.api_key:
            raise ValueError("SendGrid API key is required")
        if not self.sender_email:
            raise ValueError("Sender email is required")
    
    def send_verification_email(
        self, 
        to_email: str, 
        subject: str, 
        html_content: str,
        text_content: Optional[str] = None
    ) -> EmailResult:
        """發送驗證郵件"""
        try:
            from_email = Email(self.sender_email, self.sender_name)
            to_email = To(to_email)
            
            if text_content:
                content = Content("text/plain", text_content)
            else:
                content = Content("text/html", html_content)
            
            mail = Mail(from_email, to_email, subject, content)
            
            if html_content and text_content:
                mail.add_content(Content("text/html", html_content))
            
            response = self.sg.send(mail)
            
            if response.status_code in [200, 201, 202]:
                return EmailResult(
                    success=True,
                    message_id=response.headers.get('X-Message-Id'),
                    provider="sendgrid"
                )
            else:
                return EmailResult(
                    success=False,
                    error=f"SendGrid API error: {response.status_code}",
                    provider="sendgrid"
                )
                
        except Exception as e:
            return EmailResult(
                success=False,
                error=f"SendGrid error: {str(e)}",
                provider="sendgrid"
            )
    
    def get_provider_name(self) -> str:
        return "sendgrid"
```

## 提供商工廠

```python
from typing import Dict, Any
from .brevo_provider import BrevoProvider
from .smtp_provider import SMTPProvider
from .sendgrid_provider import SendGridProvider

class EmailProviderFactory:
    """郵件服務提供商工廠"""
    
    PROVIDERS = {
        'brevo': BrevoProvider,
        'smtp': SMTPProvider,
        'sendgrid': SendGridProvider,
    }
    
    @classmethod
    def create_provider(cls, provider_name: str, config: Dict[str, Any]):
        """創建郵件服務提供商實例"""
        if provider_name not in cls.PROVIDERS:
            raise ValueError(f"Unsupported email provider: {provider_name}")
        
        provider_class = cls.PROVIDERS[provider_name]
        return provider_class(config)
    
    @classmethod
    def get_available_providers(cls):
        """獲取可用的郵件服務提供商列表"""
        return list(cls.PROVIDERS.keys())
```

## 配置示例

### Brevo 配置
```yaml
email:
  provider: brevo
  config:
    api_key: "xkeys-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
    sender_email: "noreply@yourdomain.com"
    sender_name: "Your App"
```

### SMTP 配置
```yaml
email:
  provider: smtp
  config:
    smtp_host: "smtp.gmail.com"
    smtp_port: 587
    smtp_username: "your-email@gmail.com"
    smtp_password: "your-app-password"
    sender_email: "your-email@gmail.com"
    sender_name: "Your App"
```

### SendGrid 配置
```yaml
email:
  provider: sendgrid
  config:
    api_key: "SG.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
    sender_email: "noreply@yourdomain.com"
    sender_name: "Your App"
```

## 使用方式

```python
from email_provider_factory import EmailProviderFactory

# 從配置創建提供商
provider = EmailProviderFactory.create_provider(
    provider_name="brevo",
    config={
        "api_key": "your-api-key",
        "sender_email": "noreply@yourdomain.com",
        "sender_name": "Your App"
    }
)

# 發送郵件
result = provider.send_verification_email(
    to_email="user@example.com",
    subject="驗證您的帳號",
    html_content="<h1>請點擊連結驗證</h1>",
    text_content="請點擊連結驗證您的帳號"
)

if result.success:
    print(f"郵件發送成功: {result.message_id}")
else:
    print(f"郵件發送失敗: {result.error}")
```

## 擴展指南

要添加新的郵件服務提供商：

1. 創建新的提供商類，繼承 `EmailProvider`
2. 實現所有抽象方法
3. 在 `EmailProviderFactory` 中註冊新提供商
4. 添加相應的配置文檔

這種設計使得系統具有很好的可擴展性和可維護性。
