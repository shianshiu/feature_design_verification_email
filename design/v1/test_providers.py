"""
測試郵件服務提供商
Author: Shawn
Date: 2025-01-27
"""

import os
from email_providers.email_provider_factory import EmailProviderFactory
from dotenv import load_dotenv

# 載入環境變數
load_dotenv()


def test_brevo_provider():
    """測試 Brevo 提供商"""
    print("🧪 測試 Brevo 提供商")
    print("-" * 40)

    try:
        # 創建 Brevo 提供商
        config = {
            "api_key": os.getenv("BREVO_API_KEY"),
            "sender_email": os.getenv("SENDER_EMAIL"),
            "sender_name": "GisellAI",
        }

        provider = EmailProviderFactory.create_provider("brevo", config)
        print(f"✅ 提供商創建成功: {provider.get_provider_name()}")

        # 測試連接
        if provider.test_connection():
            print("✅ API 連接測試成功")
        else:
            print("❌ API 連接測試失敗")
            return

        # 測試發送郵件
        test_email = os.getenv("TEST_EMAIL", "test@example.com")
        result = provider.send_verification_email(
            to_email=test_email,
            subject="🧪 提供商測試郵件",
            html_content="<h1>這是一封測試郵件</h1><p>用於測試 Brevo 提供商功能。</p>",
            text_content="這是一封測試郵件，用於測試 Brevo 提供商功能。",
        )

        if result.success:
            print(f"✅ 郵件發送成功: {result.message_id}")
        else:
            print(f"❌ 郵件發送失敗: {result.error}")

    except Exception as e:
        print(f"❌ 測試失敗: {str(e)}")


def test_smtp_provider():
    """測試 SMTP 提供商"""
    print("\n🧪 測試 SMTP 提供商")
    print("-" * 40)

    try:
        # 創建 SMTP 提供商
        config = {
            "smtp_host": os.getenv("SMTP_HOST"),
            "smtp_port": int(os.getenv("SMTP_PORT", 587)),
            "smtp_username": os.getenv("SMTP_USERNAME"),
            "smtp_password": os.getenv("SMTP_PASSWORD"),
            "sender_email": os.getenv("SENDER_EMAIL"),
            "sender_name": "GisellAI",
        }

        provider = EmailProviderFactory.create_provider("smtp", config)
        print(f"✅ 提供商創建成功: {provider.get_provider_name()}")

        # 測試連接
        if provider.test_connection():
            print("✅ SMTP 連接測試成功")
        else:
            print("❌ SMTP 連接測試失敗")
            return

        # 測試發送郵件
        test_email = os.getenv("TEST_EMAIL", "test@example.com")
        result = provider.send_verification_email(
            to_email=test_email,
            subject="🧪 SMTP 測試郵件",
            html_content="<h1>這是一封 SMTP 測試郵件</h1><p>用於測試 SMTP 提供商功能。</p>",
            text_content="這是一封 SMTP 測試郵件，用於測試 SMTP 提供商功能。",
        )

        if result.success:
            print(f"✅ 郵件發送成功: {result.message_id}")
        else:
            print(f"❌ 郵件發送失敗: {result.error}")

    except Exception as e:
        print(f"❌ 測試失敗: {str(e)}")


def test_factory():
    """測試工廠類"""
    print("\n🧪 測試提供商工廠")
    print("-" * 40)

    # 測試獲取可用提供商
    providers = EmailProviderFactory.get_available_providers()
    print(f"✅ 可用提供商: {providers}")

    # 測試創建不存在的提供商
    try:
        EmailProviderFactory.create_provider("nonexistent", {})
        print("❌ 應該拋出異常")
    except ValueError as e:
        print(f"✅ 正確拋出異常: {str(e)}")


def main():
    """主函數"""
    print("🚀 郵件服務提供商測試")
    print("=" * 50)

    # 測試工廠
    test_factory()

    # 測試 Brevo 提供商
    if os.getenv("BREVO_API_KEY"):
        test_brevo_provider()
    else:
        print("\n⚠️  跳過 Brevo 測試（未設定 BREVO_API_KEY）")

    # 測試 SMTP 提供商
    if os.getenv("SMTP_HOST") and os.getenv("SMTP_USERNAME"):
        test_smtp_provider()
    else:
        print("\n⚠️  跳過 SMTP 測試（未設定 SMTP 配置）")

    print("\n" + "=" * 50)
    print("🎉 測試完成！")


if __name__ == "__main__":
    main()
