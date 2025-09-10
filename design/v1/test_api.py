"""
測試郵件驗證 API
Author: Shawn
Date: 2025-01-27
"""

import requests
import json
import time

BASE_URL = "http://localhost:8080"


def test_send_verification():
    """測試發送認證信"""
    print("🧪 測試發送認證信")
    print("-" * 40)

    url = f"{BASE_URL}/api/v1/send-verification"
    data = {
        "email": "shianhian327@gmail.com",
        "user_id": "test_user_123",
        "callback_url": "https://api.yourservice.com/verification-callback",
    }

    try:
        response = requests.post(url, json=data)
        print(f"狀態碼: {response.status_code}")
        print(f"響應: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")

        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                print("✅ 認證信發送成功！")
                return result["data"]["verification_id"]
            else:
                print("❌ 認證信發送失敗")
        else:
            print("❌ API 調用失敗")

    except Exception as e:
        print(f"❌ 請求失敗: {str(e)}")

    return None


def test_verification_status(token):
    """測試查詢認證狀態"""
    print(f"\n🧪 測試查詢認證狀態: {token}")
    print("-" * 40)

    url = f"{BASE_URL}/api/v1/verification/{token}/status"

    try:
        response = requests.get(url)
        print(f"狀態碼: {response.status_code}")
        print(f"響應: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")

        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                print("✅ 狀態查詢成功！")
                return result["data"]
            else:
                print("❌ 狀態查詢失敗")
        else:
            print("❌ API 調用失敗")

    except Exception as e:
        print(f"❌ 請求失敗: {str(e)}")

    return None


def test_verification_page(token):
    """測試認證頁面"""
    print(f"\n🧪 測試認證頁面: {token}")
    print("-" * 40)

    url = f"{BASE_URL}/verify/{token}"

    try:
        response = requests.get(url)
        print(f"狀態碼: {response.status_code}")

        if response.status_code == 200:
            print("✅ 認證頁面訪問成功！")
            print("📄 頁面內容預覽:")
            content = response.text
            if "驗證成功" in content:
                print("🎉 認證成功！")
            elif "驗證連結已過期" in content:
                print("⏰ 認證連結已過期")
            elif "已驗證" in content:
                print("ℹ️ 已經驗證過了")
            else:
                print("⏳ 等待驗證中...")
        else:
            print("❌ 頁面訪問失敗")

    except Exception as e:
        print(f"❌ 請求失敗: {str(e)}")


def test_service_info():
    """測試服務信息"""
    print("🧪 測試服務信息")
    print("-" * 40)

    url = f"{BASE_URL}/"

    try:
        response = requests.get(url)
        print(f"狀態碼: {response.status_code}")
        print(f"響應: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")

        if response.status_code == 200:
            print("✅ 服務信息獲取成功！")
        else:
            print("❌ 服務信息獲取失敗")

    except Exception as e:
        print(f"❌ 請求失敗: {str(e)}")


def main():
    """主函數"""
    print("🚀 郵件驗證 API 測試")
    print("=" * 50)

    # 測試服務信息
    test_service_info()

    # 測試發送認證信
    verification_id = test_send_verification()

    if verification_id:
        # 等待一下讓郵件發送
        print("\n⏳ 等待郵件發送...")
        time.sleep(2)

        # 測試查詢狀態
        status_data = test_verification_status(verification_id)

        if status_data:
            # 測試認證頁面
            test_verification_page(verification_id)

    print("\n" + "=" * 50)
    print("🎉 測試完成！")
    print("\n💡 提示:")
    print("1. 檢查郵箱是否收到認證信")
    print("2. 點擊郵件中的連結完成認證")
    print("3. 認證成功後會自動調用回調 API")


if __name__ == "__main__":
    main()
