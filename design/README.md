# 郵件驗證服務設計文檔

## 📋 需求分析

### 核心功能
1. **POST API** - 發送認證信：接收 `email` 和 `user_id`，發送認證郵件
2. **GET 網頁** - 提供認證頁面：用戶點擊郵件連結進行認證
3. **認證回調** - 認證成功後調用外部 API 通知

### 設計原則
- **可擴展性** - 支持更換郵件服務提供商
- **可配置性** - HTML 模板可獨立管理
- **模組化** - 清晰的服務邊界
- **易集成** - 可作為微服務集成到其他系統

## 🏗️ 系統架構

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   外部系統      │    │   驗證服務      │    │   郵件服務      │
│                 │    │                 │    │                 │
│ ┌─────────────┐ │    │ ┌─────────────┐ │    │ ┌─────────────┐ │
│ │ POST /send  │─┼────┼→│ 發送認證信  │─┼────┼→│ Brevo API   │ │
│ └─────────────┘ │    │ └─────────────┘ │    │ └─────────────┘ │
│                 │    │                 │    │                 │
│ ┌─────────────┐ │    │ ┌─────────────┐ │    │                 │
│ │ 認證回調    │←┼────┼─│ 認證處理    │ │    │                 │
│ └─────────────┘ │    │ └─────────────┘ │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   用戶瀏覽器    │
                       │                 │
                       │ ┌─────────────┐ │
                       │ │ GET /verify │─┼─┐
                       │ └─────────────┘ │ │
                       │                 │ │
                       │ ┌─────────────┐ │ │
                       │ │ 認證頁面    │←┼─┘
                       │ └─────────────┘ │
                       └─────────────────┘
```

## 📁 文件結構

```
design/
├── README.md                    # 設計文檔
├── api_specification.md         # API 規格說明
├── database_schema.md           # 數據庫設計
├── email_provider_interface.md  # 郵件服務接口設計
├── template_system.md           # 模板系統設計
├── callback_system.md           # 回調系統設計
├── deployment_guide.md          # 部署指南
└── examples/                    # 範例代碼
    ├── flask_service.py         # Flask 服務範例
    ├── email_providers/         # 郵件服務提供商實現
    │   ├── brevo_provider.py
    │   └── smtp_provider.py
    ├── templates/               # HTML 模板
    │   ├── verification.html
    │   └── success.html
    └── config/                  # 配置文件
        ├── development.yaml
        └── production.yaml
```

## 🔌 API 設計

### 1. 發送認證信 API

**POST** `/api/v1/send-verification`

**請求體:**
```json
{
  "email": "user@example.com",
  "user_id": "user_12345"
}
```

**響應:**
```json
{
  "success": true,
  "message": "認證信已發送",
  "verification_id": "uuid-token"
}
```

### 2. 認證頁面

**GET** `/verify/{token}`

返回 HTML 認證頁面

### 3. 認證狀態查詢

**GET** `/api/v1/verification/{token}/status`

**響應:**
```json
{
  "status": "pending|verified|expired",
  "email": "user@example.com",
  "user_id": "user_12345",
  "created_at": "2025-01-27T10:00:00Z",
  "expires_at": "2025-01-28T10:00:00Z"
}
```

## 🗄️ 數據模型

### VerificationToken
```python
{
  "id": "uuid",
  "token": "uuid",
  "email": "string",
  "user_id": "string",
  "status": "pending|verified|expired",
  "created_at": "datetime",
  "expires_at": "datetime",
  "verified_at": "datetime|null",
  "callback_url": "string|null"
}
```

## 🔧 配置管理

### 環境變數
```bash
# 郵件服務配置
EMAIL_PROVIDER=brevo  # brevo, smtp, sendgrid
BREVO_API_KEY=your-key
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email
SMTP_PASSWORD=your-password

# 服務配置
HOST=0.0.0.0
PORT=8080
DEBUG=false

# 回調配置
CALLBACK_BASE_URL=https://api.yourservice.com
CALLBACK_TIMEOUT=30

# 模板配置
TEMPLATE_DIR=./templates
DEFAULT_TEMPLATE=verification.html
```

## 🚀 部署方案

### Docker 部署
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8080

CMD ["python", "app.py"]
```

### Kubernetes 部署
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: email-verification-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: email-verification
  template:
    metadata:
      labels:
        app: email-verification
    spec:
      containers:
      - name: email-verification
        image: your-registry/email-verification:latest
        ports:
        - containerPort: 8080
        env:
        - name: EMAIL_PROVIDER
          value: "brevo"
        - name: BREVO_API_KEY
          valueFrom:
            secretKeyRef:
              name: email-secrets
              key: brevo-api-key
```

## 📊 監控和日誌

### 關鍵指標
- 郵件發送成功率
- 認證完成率
- API 響應時間
- 錯誤率

### 日誌格式
```json
{
  "timestamp": "2025-01-27T10:00:00Z",
  "level": "INFO",
  "service": "email-verification",
  "action": "send_verification",
  "user_id": "user_12345",
  "email": "user@example.com",
  "verification_id": "uuid",
  "status": "success",
  "duration_ms": 150
}
```

## 🔒 安全考慮

1. **Token 安全** - 使用 UUID4 生成不可預測的 token
2. **過期機制** - 24 小時自動過期
3. **速率限制** - 防止濫用發送 API
4. **輸入驗證** - 嚴格驗證 email 格式和 user_id
5. **HTTPS** - 生產環境必須使用 HTTPS
6. **日誌脫敏** - 敏感信息不記錄到日誌

## 🧪 測試策略

### 單元測試
- 郵件服務提供商測試
- Token 管理測試
- API 端點測試

### 集成測試
- 完整認證流程測試
- 回調系統測試
- 錯誤處理測試

### 負載測試
- 並發發送測試
- 大量認證測試
- 性能基準測試
