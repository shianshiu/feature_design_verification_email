# 郵件驗證服務範例

## 快速開始

### 1. 安裝依賴

```bash
pip install -r requirements.txt
```

### 2. 設置環境變數

創建 `.env` 文件：

```bash
# Brevo 配置
EMAIL_PROVIDER=brevo
BREVO_API_KEY=your-brevo-api-key
SENDER_EMAIL=noreply@yourdomain.com
SENDER_NAME=Your App

# 或 SMTP 配置
# EMAIL_PROVIDER=smtp
# SMTP_HOST=smtp.gmail.com
# SMTP_PORT=587
# SMTP_USERNAME=your-email@gmail.com
# SMTP_PASSWORD=your-app-password
# SENDER_EMAIL=your-email@gmail.com

# 服務配置
HOST=0.0.0.0
PORT=8080
DEBUG=true

# 回調配置
CALLBACK_BASE_URL=https://api.yourservice.com
CALLBACK_TIMEOUT=30

# 測試郵件
TEST_EMAIL=test@example.com
```

### 3. 測試提供商

```bash
python test_providers.py
```

### 4. 啟動服務

```bash
python flask_service.py
```

### 5. 測試 API

```bash
# 發送認證信
curl -X POST "http://localhost:8080/api/v1/send-verification" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "user_id": "user_12345",
    "callback_url": "https://api.yourservice.com/verification-callback"
  }'

# 查詢狀態
curl "http://localhost:8080/api/v1/verification/{token}/status"
```

## 文件結構

```
examples/
├── flask_service.py              # Flask 服務主文件
├── test_providers.py             # 提供商測試腳本
├── requirements.txt              # Python 依賴
├── README.md                     # 使用說明
├── email_providers/              # 郵件服務提供商
│   ├── __init__.py
│   ├── base.py                   # 基礎抽象類
│   ├── brevo_provider.py         # Brevo 提供商
│   ├── smtp_provider.py          # SMTP 提供商
│   └── email_provider_factory.py # 提供商工廠
├── templates/                    # HTML 模板
│   └── verification.html         # 驗證頁面模板
└── config/                       # 配置文件
    ├── development.yaml          # 開發環境配置
    └── production.yaml           # 生產環境配置
```

## API 端點

### 發送認證信
- **POST** `/api/v1/send-verification`
- 請求體: `{"email": "user@example.com", "user_id": "user_12345"}`

### 查詢認證狀態
- **GET** `/api/v1/verification/{token}/status`

### 認證頁面
- **GET** `/verify/{token}`

## 自定義模板

將自定義的 HTML 模板放在 `templates/` 目錄中，並在環境變數中指定：

```bash
TEMPLATE_DIR=./templates
DEFAULT_TEMPLATE=your_custom_template.html
```

## 添加新的郵件提供商

1. 在 `email_providers/` 目錄中創建新的提供商類
2. 繼承 `EmailProvider` 基類
3. 實現所有抽象方法
4. 在 `email_provider_factory.py` 中註冊新提供商

## 部署

參考 `../deployment_guide.md` 獲取詳細的部署指南。
