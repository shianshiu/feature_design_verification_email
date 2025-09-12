# API 規格說明

## 概述

郵件驗證服務提供 RESTful API 接口，支持發送認證郵件、查詢認證狀態等功能。

## 基礎信息

- **Base URL**: `https://your-domain.com/api/v1`
- **Content-Type**: `application/json`
- **認證方式**: API Key (可選)

## API 端點

### 1. 發送認證信

**POST** `/send-verification`

發送認證郵件到指定用戶的郵箱。

#### 請求參數

**Headers:**
```
Content-Type: application/json
X-API-Key: your-api-key (可選)
```

**Body:**
```json
{
  "email": "user@example.com",
  "user_id": "user_12345",
  "callback_url": "https://api.yourservice.com/verification-callback" (可選)
}
```

**參數說明:**
- `email` (string, required): 用戶郵箱地址
- `user_id` (string, required): 用戶唯一標識
- `callback_url` (string, optional): 認證成功後的回調 URL

#### 響應

**成功響應 (200):**
```json
{
  "success": true,
  "message": "認證信已發送",
  "data": {
    "verification_id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "user@example.com",
    "user_id": "user_12345",
    "expires_at": "2025-01-28T10:00:00Z"
  }
}
```

**錯誤響應 (400):**
```json
{
  "success": false,
  "message": "郵箱格式不正確",
  "error_code": "INVALID_EMAIL"
}
```

**錯誤響應 (429):**
```json
{
  "success": false,
  "message": "發送頻率過高，請稍後再試",
  "error_code": "RATE_LIMIT_EXCEEDED"
}
```

### 2. 查詢認證狀態

**GET** `/verification/{token}/status`

查詢指定 token 的認證狀態。

#### 請求參數

**Path Parameters:**
- `token` (string): 認證 token

#### 響應

**成功響應 (200):**
```json
{
  "success": true,
  "data": {
    "token": "550e8400-e29b-41d4-a716-446655440000",
    "status": "verified",
    "email": "user@example.com",
    "user_id": "user_12345",
    "created_at": "2025-01-27T10:00:00Z",
    "expires_at": "2025-01-28T10:00:00Z",
    "verified_at": "2025-01-27T10:05:00Z"
  }
}
```

**狀態說明:**
- `pending`: 等待認證
- `verified`: 已認證
- `expired`: 已過期

### 3. 認證頁面

**GET** `/verify/{token}`

返回認證頁面，用戶點擊後完成認證。

#### 請求參數

**Path Parameters:**
- `token` (string): 認證 token

#### 響應

返回 HTML 頁面，包含：
- 認證狀態顯示
- 自動處理認證邏輯
- 美觀的用戶界面

## 錯誤代碼

| 錯誤代碼 | HTTP 狀態碼 | 說明 |
|---------|------------|------|
| `INVALID_EMAIL` | 400 | 郵箱格式不正確 |
| `INVALID_USER_ID` | 400 | 用戶 ID 格式不正確 |
| `MISSING_PARAMETERS` | 400 | 缺少必要參數 |
| `RATE_LIMIT_EXCEEDED` | 429 | 發送頻率過高 |
| `EMAIL_SEND_FAILED` | 500 | 郵件發送失敗 |
| `TOKEN_NOT_FOUND` | 404 | Token 不存在 |
| `TOKEN_EXPIRED` | 410 | Token 已過期 |
| `ALREADY_VERIFIED` | 409 | 已經認證過 |
| `CALLBACK_FAILED` | 500 | 回調失敗 |

## 速率限制

- **發送認證信**: 每 IP 每分鐘最多 10 次
- **查詢狀態**: 每 IP 每分鐘最多 100 次

## 認證和授權

### API Key 認證 (可選)

如果啟用 API Key 認證，需要在請求頭中包含：

```
X-API-Key: your-api-key
```

### IP 白名單 (可選)

可以配置 IP 白名單，只允許特定 IP 訪問 API。

## 回調機制

### 認證成功回調

當用戶成功認證後，系統會向 `callback_url` 發送 POST 請求：

**請求體:**
```json
{
  "event": "verification_success",
  "token": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "user_id": "user_12345",
  "verified_at": "2025-01-27T10:05:00Z"
}
```

**響應要求:**
- 必須返回 HTTP 200 狀態碼
- 響應體可以是任意內容
- 超時時間: 30 秒

### 重試機制

如果回調失敗，系統會進行重試：
- 重試次數: 3 次
- 重試間隔: 1秒, 5秒, 15秒
- 重試條件: HTTP 狀態碼非 200

## 示例代碼

### cURL 示例

**發送認證信:**
```bash
curl -X POST "https://your-domain.com/api/v1/send-verification" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "user_id": "user_12345",
    "callback_url": "https://api.yourservice.com/verification-callback"
  }'
```

**查詢狀態:**
```bash
curl "https://your-domain.com/api/v1/verification/550e8400-e29b-41d4-a716-446655440000/status"
```

### Python 示例

```python
import requests

# 發送認證信
response = requests.post(
    "https://your-domain.com/api/v1/send-verification",
    json={
        "email": "user@example.com",
        "user_id": "user_12345",
        "callback_url": "https://api.yourservice.com/verification-callback"
    }
)

if response.status_code == 200:
    data = response.json()
    print(f"認證信已發送: {data['data']['verification_id']}")
else:
    print(f"發送失敗: {response.json()['message']}")
```

### JavaScript 示例

```javascript
// 發送認證信
const response = await fetch('https://your-domain.com/api/v1/send-verification', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    email: 'user@example.com',
    user_id: 'user_12345',
    callback_url: 'https://api.yourservice.com/verification-callback'
  })
});

const data = await response.json();
if (data.success) {
  console.log('認證信已發送:', data.data.verification_id);
} else {
  console.error('發送失敗:', data.message);
}
```
