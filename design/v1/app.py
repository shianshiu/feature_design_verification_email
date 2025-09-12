"""
Flask 郵件驗證服務範例
Author: Shawn
Date: 2025-01-27
"""

from flask import Flask, request, jsonify, render_template_string
import os
import uuid
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
import json
import requests
from dotenv import load_dotenv
from email_providers.email_provider_factory import EmailProviderFactory

# 載入環境變數
load_dotenv()

app = Flask(__name__)

# 配置
EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "brevo")
EMAIL_CONFIG = {
    "brevo": {
        "api_key": os.getenv("BREVO_API_KEY"),
        "sender_email": os.getenv("SENDER_EMAIL"),
        "sender_name": os.getenv("SENDER_NAME", "GisellAI"),
    },
    "smtp": {
        "smtp_host": os.getenv("SMTP_HOST"),
        "smtp_port": int(os.getenv("SMTP_PORT", 587)),
        "smtp_username": os.getenv("SMTP_USERNAME"),
        "smtp_password": os.getenv("SMTP_PASSWORD"),
        "sender_email": os.getenv("SENDER_EMAIL"),
        "sender_name": os.getenv("SENDER_NAME", "GisellAI"),
    },
}

# 回調配置
CALLBACK_BASE_URL = os.getenv("CALLBACK_BASE_URL")
CALLBACK_TIMEOUT = int(os.getenv("CALLBACK_TIMEOUT", 30))

# 基礎 URL 配置
BASE_URL = os.getenv("BASE_URL")  # 用於生成驗證連結的基礎 URL

# 模板配置
TEMPLATE_DIR = os.getenv("TEMPLATE_DIR", "./templates")
DEFAULT_TEMPLATE = os.getenv("DEFAULT_TEMPLATE", "verification.html")

# 數據存儲（生產環境應使用數據庫）
VERIFICATION_TOKENS = {}
STORAGE_FILE = "verifications.json"


@dataclass
class VerificationToken:
    """驗證 Token 數據結構"""

    id: str
    token: str
    email: str
    user_id: str
    status: str = "pending"  # pending, verified, expired
    created_at: float = None
    expires_at: float = None
    verified_at: Optional[float] = None
    callback_url: Optional[str] = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = time.time()
        if self.expires_at is None:
            self.expires_at = self.created_at + (24 * 3600)  # 24小時過期


class VerificationService:
    """驗證服務"""

    def __init__(self):
        self.email_provider = EmailProviderFactory.create_provider(
            EMAIL_PROVIDER, EMAIL_CONFIG[EMAIL_PROVIDER]
        )
        self._load_tokens()

    def _load_tokens(self):
        """載入 tokens"""
        global VERIFICATION_TOKENS
        try:
            if os.path.exists(STORAGE_FILE):
                with open(STORAGE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    VERIFICATION_TOKENS = {
                        k: VerificationToken(**v) for k, v in data.items()
                    }
        except Exception as e:
            print(f"載入 tokens 失敗: {e}")
            VERIFICATION_TOKENS = {}

    def _save_tokens(self):
        """保存 tokens"""
        try:
            data = {k: asdict(v) for k, v in VERIFICATION_TOKENS.items()}
            with open(STORAGE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存 tokens 失敗: {e}")

    def send_verification_email(
        self, email: str, user_id: str, callback_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """發送驗證郵件"""
        try:
            # 生成 token
            token_id = str(uuid.uuid4())
            token = str(uuid.uuid4())

            # 創建驗證記錄
            verification = VerificationToken(
                id=token_id,
                token=token,
                email=email,
                user_id=user_id,
                callback_url=callback_url,
            )

            VERIFICATION_TOKENS[token] = verification
            self._save_tokens()

            # 生成驗證連結
            if BASE_URL:
                # 使用環境變數中配置的基礎 URL
                base_url = BASE_URL.rstrip("/") + "/"
            else:
                # 自動檢測基礎 URL
                base_url = request.host_url
                if "0.0.0.0" in base_url:
                    base_url = base_url.replace("0.0.0.0", "localhost")

            verification_url = f"{base_url}verify/{token}"

            # 創建郵件內容
            subject = "驗證您的帳號"
            html_content = self._create_verification_email_html(verification_url, token)
            text_content = f"請點擊以下連結驗證您的帳號：{verification_url}"

            # 發送郵件
            print(f"🔍 DEBUG: 準備發送郵件到 {email}")
            print(f"🔍 DEBUG: 發件人: {self.email_provider.sender_email}")
            print(f"🔍 DEBUG: 主題: {subject}")
            print(f"🔍 DEBUG: 驗證連結: {verification_url}")

            result = self.email_provider.send_verification_email(
                to_email=email,
                subject=subject,
                html_content=html_content,
                text_content=text_content,
            )

            print(f"🔍 DEBUG: 郵件發送結果: {result}")

            if result.success:
                return {
                    "success": True,
                    "message": "認證信已發送",
                    "data": {
                        "verification_id": token_id,
                        "email": email,
                        "user_id": user_id,
                        "expires_at": verification.expires_at,
                    },
                }
            else:
                return {
                    "success": False,
                    "message": "郵件發送失敗",
                    "error": result.error,
                }

        except Exception as e:
            return {"success": False, "message": "系統錯誤", "error": str(e)}

    def verify_token(self, token: str) -> Dict[str, Any]:
        """驗證 token"""
        try:
            if token not in VERIFICATION_TOKENS:
                return {
                    "success": False,
                    "message": "無效的驗證連結",
                    "status": "invalid",
                }

            verification = VERIFICATION_TOKENS[token]

            # 檢查是否已過期
            if time.time() > verification.expires_at:
                verification.status = "expired"
                self._save_tokens()
                return {
                    "success": False,
                    "message": "驗證連結已過期，請重新申請",
                    "status": "expired",
                }

            # 檢查是否已驗證
            if verification.status == "verified":
                return {
                    "success": False,
                    "message": "此連結已經驗證過了",
                    "status": "already_verified",
                }

            # 執行驗證
            verification.status = "verified"
            verification.verified_at = time.time()
            self._save_tokens()

            # 發送回調
            if verification.callback_url:
                self._send_callback(verification)

            return {
                "success": True,
                "message": "驗證成功！帳號已綁定",
                "status": "verified",
                "email": verification.email,
                "user_id": verification.user_id,
            }

        except Exception as e:
            return {"success": False, "message": "系統錯誤", "error": str(e)}

    def get_token_status(self, token: str) -> Dict[str, Any]:
        """獲取 token 狀態"""
        if token not in VERIFICATION_TOKENS:
            return {"valid": False, "message": "無效的驗證連結", "status": "invalid"}

        verification = VERIFICATION_TOKENS[token]

        if time.time() > verification.expires_at:
            return {
                "valid": False,
                "message": "驗證連結已過期",
                "status": "expired",
                "expires_at": verification.expires_at,
            }

        if verification.status == "verified":
            return {
                "valid": True,
                "message": "已驗證",
                "status": "verified",
                "email": verification.email,
                "user_id": verification.user_id,
            }

        return {
            "valid": True,
            "message": "等待驗證",
            "status": "pending",
            "email": verification.email,
            "user_id": verification.user_id,
            "expires_at": verification.expires_at,
        }

    def _create_verification_email_html(self, verification_url: str, token: str) -> str:
        """創建驗證郵件 HTML 內容"""
        return f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="text-align: center; margin-bottom: 30px;">
                <h1 style="color: #007bff; margin: 0;">GisellAI</h1>
            </div>
            
            <div style="background: #f8f9fa; padding: 20px; border-radius: 8px; margin-bottom: 20px;">
                <h2 style="color: #333; margin-top: 0;">歡迎使用 GisellAI！</h2>
                <p style="color: #666; line-height: 1.6;">
                    請點擊下方按鈕完成帳號驗證，開始使用我們的服務。
                </p>
            </div>
            
            <div style="text-align: center; margin: 30px 0;">
                <a href="{verification_url}" 
                   style="background: #007bff; color: white; padding: 15px 30px; 
                          text-decoration: none; border-radius: 6px; font-size: 16px; 
                          font-weight: bold; display: inline-block;">
                    驗證我的帳號
                </a>
            </div>
            
            <div style="background: #e9ecef; padding: 15px; border-radius: 6px; margin: 20px 0;">
                <p style="margin: 0; color: #666; font-size: 14px;">
                    <strong>如果按鈕無法點擊，請複製以下連結到瀏覽器：</strong><br>
                    <code style="background: white; padding: 5px; border-radius: 3px; 
                                 word-break: break-all;">{verification_url}</code>
                </p>
            </div>
            
            <div style="border-top: 1px solid #dee2e6; padding-top: 20px; margin-top: 30px;">
                <p style="color: #999; font-size: 12px; margin: 0;">
                    此連結將在 24 小時後過期。如果這不是您的操作，請忽略此郵件。
                </p>
            </div>
        </div>
        """

    def _send_callback(self, verification: VerificationToken):
        """發送回調通知"""
        if not verification.callback_url:
            return

        try:
            callback_data = {
                "event": "verification_success",
                "token": verification.token,
                "email": verification.email,
                "user_id": verification.user_id,
                "verified_at": verification.verified_at,
            }

            response = requests.post(
                verification.callback_url, json=callback_data, timeout=CALLBACK_TIMEOUT
            )

            if response.status_code != 200:
                print(f"回調失敗: {response.status_code} - {response.text}")

        except Exception as e:
            print(f"回調錯誤: {e}")


# 延遲初始化服務
verification_service = None


def get_verification_service():
    """獲取驗證服務實例（延遲初始化）"""
    global verification_service
    if verification_service is None:
        verification_service = VerificationService()
    return verification_service


# HTML 模板
VERIFICATION_PAGE_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GisellAI 帳號驗證</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            margin: 0;
            padding: 0;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .container {
            background: white;
            border-radius: 12px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            padding: 40px;
            max-width: 500px;
            width: 90%;
            text-align: center;
        }
        .logo {
            font-size: 2.5em;
            font-weight: bold;
            color: #007bff;
            margin-bottom: 20px;
        }
        .status-icon {
            font-size: 4em;
            margin-bottom: 20px;
        }
        .success { color: #28a745; }
        .error { color: #dc3545; }
        .warning { color: #ffc107; }
        .message {
            font-size: 1.2em;
            margin-bottom: 20px;
            line-height: 1.6;
        }
        .email {
            background: #f8f9fa;
            padding: 10px;
            border-radius: 6px;
            margin: 10px 0;
            font-family: monospace;
        }
        .button {
            background: #007bff;
            color: white;
            padding: 12px 24px;
            border: none;
            border-radius: 6px;
            font-size: 1em;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
            margin: 10px;
        }
        .button:hover {
            background: #0056b3;
        }
        .button.secondary {
            background: #6c757d;
        }
        .button.secondary:hover {
            background: #545b62;
        }
        .expiry-info {
            font-size: 0.9em;
            color: #6c757d;
            margin-top: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="logo">GisellAI</div>
        
        {% if status == 'verified' %}
            <div class="status-icon success">✅</div>
            <div class="message">
                <strong>驗證成功！</strong><br>
                您的帳號已成功綁定
            </div>
            <div class="email">{{ email }}</div>
            <p>現在您可以開始使用 GisellAI 的所有功能了。</p>
            <a href="#" class="button" onclick="window.close()">關閉視窗</a>
            
        {% elif status == 'expired' %}
            <div class="status-icon error">⏰</div>
            <div class="message">
                <strong>驗證連結已過期</strong><br>
                此連結已超過 24 小時有效期
            </div>
            <p>請重新申請驗證郵件。</p>
            <a href="#" class="button" onclick="window.close()">關閉視窗</a>
            
        {% elif status == 'already_verified' %}
            <div class="status-icon warning">ℹ️</div>
            <div class="message">
                <strong>已驗證</strong><br>
                此連結已經驗證過了
            </div>
            <div class="email">{{ email }}</div>
            <p>您的帳號已經綁定，無需重複驗證。</p>
            <a href="#" class="button" onclick="window.close()">關閉視窗</a>
            
        {% elif status == 'invalid' %}
            <div class="status-icon error">❌</div>
            <div class="message">
                <strong>無效的驗證連結</strong><br>
                請檢查連結是否正確
            </div>
            <p>如果您是從郵件中點擊的連結，請聯繫客服。</p>
            <a href="#" class="button" onclick="window.close()">關閉視窗</a>
            
        {% else %}
            <div class="status-icon warning">⏳</div>
            <div class="message">
                <strong>等待驗證</strong><br>
                正在處理您的驗證請求...
            </div>
            <div class="email">{{ email }}</div>
            <p>請稍候，系統正在驗證您的帳號。</p>
        {% endif %}
        
        <div class="expiry-info">
            <p>如有問題，請聯繫客服：support@gisellai.com</p>
        </div>
    </div>
</body>
</html>
"""


# API 路由
@app.route("/api/v1/send-verification", methods=["POST"])
def send_verification():
    """發送認證信 API"""
    try:
        data = request.get_json()

        if not data:
            return (
                jsonify(
                    {
                        "success": False,
                        "message": "請求體不能為空",
                        "error_code": "MISSING_PARAMETERS",
                    }
                ),
                400,
            )

        email = data.get("email")
        user_id = data.get("user_id")
        callback_url = data.get("callback_url")

        if not email or not user_id:
            return (
                jsonify(
                    {
                        "success": False,
                        "message": "缺少必要參數",
                        "error_code": "MISSING_PARAMETERS",
                    }
                ),
                400,
            )

        # 簡單的郵箱格式驗證
        if "@" not in email or "." not in email.split("@")[1]:
            return (
                jsonify(
                    {
                        "success": False,
                        "message": "郵箱格式不正確",
                        "error_code": "INVALID_EMAIL",
                    }
                ),
                400,
            )

        service = get_verification_service()
        result = service.send_verification_email(email, user_id, callback_url)

        if result["success"]:
            return jsonify(result), 200
        else:
            return jsonify(result), 500

    except Exception as e:
        return jsonify({"success": False, "message": "系統錯誤", "error": str(e)}), 500


@app.route("/api/v1/verification/<token>/status")
def get_verification_status(token):
    """查詢認證狀態 API"""
    try:
        service = get_verification_service()
        status_info = service.get_token_status(token)
        return jsonify({"success": True, "data": status_info}), 200
    except Exception as e:
        return jsonify({"success": False, "message": "系統錯誤", "error": str(e)}), 500


@app.route("/verify/<token>")
def verify_page(token):
    """認證頁面"""
    try:
        # 執行驗證
        service = get_verification_service()
        verify_result = service.verify_token(token)

        if verify_result["success"]:
            status_info = {
                "status": "verified",
                "email": verify_result.get("email", ""),
                "message": verify_result["message"],
            }
        else:
            status_info = {
                "status": verify_result["status"],
                "email": "",
                "message": verify_result["message"],
            }

        return render_template_string(
            VERIFICATION_PAGE_TEMPLATE,
            status=status_info["status"],
            email=status_info.get("email", ""),
            message=status_info["message"],
        )

    except Exception as e:
        return render_template_string(
            VERIFICATION_PAGE_TEMPLATE,
            status="error",
            email="",
            message=f"系統錯誤: {str(e)}",
        )


@app.route("/")
def index():
    """首頁"""
    return jsonify(
        {
            "service": "Email Verification Service",
            "version": "1.0.0",
            "endpoints": {
                "send_verification": "POST /api/v1/send-verification",
                "verification_status": "GET /api/v1/verification/{token}/status",
                "verify_page": "GET /verify/{token}",
            },
        }
    )


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8080))
    debug = os.getenv("DEBUG", "False").lower() == "true"

    print(f"🚀 啟動郵件驗證服務: http://{host}:{port}")
    print(f"📧 發送認證信: POST http://{host}:{port}/api/v1/send-verification")
    print(f"🔍 查詢狀態: GET http://{host}:{port}/api/v1/verification/{{token}}/status")
    print(f"🌐 認證頁面: GET http://{host}:{port}/verify/{{token}}")

    app.run(host=host, port=port, debug=debug)
