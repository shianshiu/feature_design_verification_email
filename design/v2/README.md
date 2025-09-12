
# Email 驗證服務規格 v2

## 1. 概要

獨立 Server 提供 Email 驗證功能，包含：
- 發送驗證信
- 驗證連結處理
- 查詢驗證狀態

使用 Brevo 作為郵件服務商，採用簡單 Helper 封裝。

## 2. 核心需求

### 功能需求
- **FR1**: 發送驗證信（含一次性連結）
- **FR2**: 處理驗證連結點擊
- **FR3**: 查詢驗證狀態
- **FR4**: 使用 Brevo 寄信
- **FR5**: Token 限時有效（24小時）
- **FR6**: 基本頻率限制（每分鐘最多3次）

### 非功能需求
- **NFR1**: 環境變數配置
- **NFR2**: 基本錯誤處理
- **NFR3**: 簡單日誌記錄

## 3. 使用情境

- **UC1**: 註冊驗證 - 使用者輸入 email → 發送驗證信 → 點擊連結完成驗證
- **UC2**: 重新發送 - 未收到或過期時重新發送驗證信

## 4. API 介面

### 4.1 發送驗證信
```
POST /api/v1/send-verification
```

**Request Body:**
```json
{
  "email": "user@example.com",
  "user_id": "user123"
}
```

**Response 200:**
```json
{
  "success": true,
  "message": "驗證信已發送",
  "data": {
    "verification_id": "ver_abc123",
    "email": "user@example.com",
    "expires_at": 1640995200
  }
}
```

**錯誤回應:**
- `400` - 無效的 email 格式
- `429` - 發送頻率過高
- `500` - 郵件服務錯誤

### 4.2 驗證連結處理
```
GET /verify/{token}
```

**行為:**
- 驗證 token 有效性
- 標記 email 為已驗證
- 顯示驗證結果頁面

### 4.3 查詢驗證狀態
```
GET /api/v1/verification/{token}/status
```

**Response 200:**
```json
{
  "success": true,
  "data": {
    "email": "user@example.com",
    "verified": true,
    "verified_at": "2025-09-12T13:00:00Z"
  }
}
```

## 5. 資料模型

### EmailVerification（資料庫儲存）
```python
@dataclass
class EmailVerification:
    id: str                    # 主鍵
    token: str                 # 驗證 token（直接儲存）
    email: str                 # 驗證的 email
    user_id: str               # 使用者 ID
    status: str                # pending, verified, expired
    created_at: datetime       # 創建時間
    expires_at: datetime       # 過期時間
    verified_at: Optional[datetime] = None  # 驗證時間
```

### 資料庫設計
```sql
CREATE TABLE email_verifications (
    id VARCHAR(36) PRIMARY KEY,
    token VARCHAR(36) UNIQUE NOT NULL,
    email VARCHAR(255) NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    verified_at TIMESTAMP NULL,
    INDEX idx_email (email),
    INDEX idx_token (token),
    INDEX idx_expires_at (expires_at)
);
```

### Token 設計
- 使用 UUID4 生成隨機 token
- 24小時有效期
- 單次使用（驗證後失效）
- **直接儲存在資料庫中**（支援水平擴展）

## 6. 實作要點

### 6.1 郵件服務
- 使用 Brevo API 發送郵件
- 簡單 Helper 封裝，不使用工廠模式
- 支援 HTML 和純文字格式

### 6.2 安全考量
- 基本頻率限制（每分鐘最多3次）
- Token 隨機生成，不包含敏感資訊
- 驗證連結格式：`${BASE_URL}/verify/{token}`

### 6.3 資料庫配置
- **開發環境**: SQLite（簡單快速）
- **生產環境**: PostgreSQL/MySQL（支援水平擴展）
- **索引優化**: token、email、expires_at 建立索引

### 6.4 環境變數
```bash
# 服務配置
PORT=8080
HOST=0.0.0.0
DEBUG=true

# 資料庫配置
DATABASE_URL=sqlite:///verifications.db  # 開發環境
# DATABASE_URL=postgresql://user:pass@host:port/db  # 生產環境

# 郵件服務
BREVO_API_KEY=your_api_key
SENDER_EMAIL=your_email@domain.com
SENDER_NAME=GisellAI

# 基礎 URL
BASE_URL=http://localhost:8080
```

## 7. 錯誤處理

### 統一錯誤格式
```json
{
  "success": false,
  "message": "錯誤描述",
  "error": {
    "code": "ERROR_CODE",
    "details": "詳細錯誤資訊"
  }
}
```

### 常見錯誤碼
- `INVALID_EMAIL` - 無效的 email 格式
- `RATE_LIMITED` - 發送頻率過高
- `TOKEN_INVALID` - 無效的驗證 token
- `TOKEN_EXPIRED` - 驗證 token 已過期
- `TOKEN_USED` - 驗證 token 已使用
- `DELIVERY_ERROR` - 郵件發送失敗

## 8. 流程時序

### 驗證流程
1. **發送驗證信**: `POST /api/v1/send-verification`
2. **生成 token**: 創建隨機 token，24小時有效期
3. **發送郵件**: 透過 Brevo 發送包含驗證連結的郵件
4. **點擊連結**: 使用者點擊郵件中的驗證連結
5. **處理驗證**: `GET /verify/{token}` 驗證並標記為已驗證
6. **查詢狀態**: `GET /api/v1/verification/{token}/status` 確認驗證狀態

## 9. 快速上線檢查清單

### 核心功能
- [x] 發送驗證信 API
- [x] 驗證連結處理
- [x] 查詢驗證狀態
- [x] Brevo 郵件服務整合
- [x] 基本錯誤處理

### 安全與限制
- [x] 基本頻率限制
- [x] Token 有效期控制
- [x] 單次使用 token

### 測試重點
- [ ] Email 格式驗證
- [ ] Token 過期處理
- [ ] 重複使用 token 處理
- [ ] 頻率限制測試
- [ ] Brevo API 錯誤處理

---

**注意**: 此規格專注於快速上線，移除了複雜的 JWT、Redis、審計日誌等功能，可在後續版本中逐步添加。