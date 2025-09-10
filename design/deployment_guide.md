# 部署指南

## 概述

本指南將幫助您部署郵件驗證服務到不同的環境中。

## 部署選項

### 1. Docker 部署

#### Dockerfile

```dockerfile
FROM python:3.11-slim

# 設置工作目錄
WORKDIR /app

# 安裝系統依賴
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 複製依賴文件
COPY requirements.txt .

# 安裝 Python 依賴
RUN pip install --no-cache-dir -r requirements.txt

# 複製應用代碼
COPY . .

# 創建非 root 用戶
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# 暴露端口
EXPOSE 8080

# 健康檢查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# 啟動命令
CMD ["python", "app.py"]
```

#### docker-compose.yml

```yaml
version: '3.8'

services:
  email-verification:
    build: .
    ports:
      - "8080:8080"
    environment:
      - EMAIL_PROVIDER=brevo
      - BREVO_API_KEY=${BREVO_API_KEY}
      - SENDER_EMAIL=${SENDER_EMAIL}
      - SENDER_NAME=${SENDER_NAME}
      - CALLBACK_BASE_URL=${CALLBACK_BASE_URL}
      - DB_HOST=postgres
      - DB_NAME=verification
      - DB_USER=verification_user
      - DB_PASSWORD=${DB_PASSWORD}
    depends_on:
      - postgres
      - redis
    volumes:
      - ./templates:/app/templates
      - ./logs:/app/logs
    restart: unless-stopped
    networks:
      - verification-network

  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=verification
      - POSTGRES_USER=verification_user
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - verification-network

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    networks:
      - verification-network

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/ssl/certs
    depends_on:
      - email-verification
    networks:
      - verification-network

volumes:
  postgres_data:
  redis_data:

networks:
  verification-network:
    driver: bridge
```

### 2. Kubernetes 部署

#### namespace.yaml

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: email-verification
```

#### configmap.yaml

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: email-verification-config
  namespace: email-verification
data:
  EMAIL_PROVIDER: "brevo"
  SENDER_NAME: "GisellAI"
  CALLBACK_TIMEOUT: "30"
  LOG_LEVEL: "INFO"
```

#### secret.yaml

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: email-verification-secrets
  namespace: email-verification
type: Opaque
data:
  BREVO_API_KEY: <base64-encoded-api-key>
  SENDER_EMAIL: <base64-encoded-email>
  CALLBACK_BASE_URL: <base64-encoded-url>
  DB_PASSWORD: <base64-encoded-password>
```

#### deployment.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: email-verification
  namespace: email-verification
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
          valueFrom:
            configMapKeyRef:
              name: email-verification-config
              key: EMAIL_PROVIDER
        - name: BREVO_API_KEY
          valueFrom:
            secretKeyRef:
              name: email-verification-secrets
              key: BREVO_API_KEY
        - name: SENDER_EMAIL
          valueFrom:
            secretKeyRef:
              name: email-verification-secrets
              key: SENDER_EMAIL
        - name: SENDER_NAME
          valueFrom:
            configMapKeyRef:
              name: email-verification-config
              key: SENDER_NAME
        - name: CALLBACK_BASE_URL
          valueFrom:
            secretKeyRef:
              name: email-verification-secrets
              key: CALLBACK_BASE_URL
        - name: DB_HOST
          value: "postgres-service"
        - name: DB_NAME
          value: "verification"
        - name: DB_USER
          value: "verification_user"
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: email-verification-secrets
              key: DB_PASSWORD
        resources:
          requests:
            memory: "128Mi"
            cpu: "100m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 5
```

#### service.yaml

```yaml
apiVersion: v1
kind: Service
metadata:
  name: email-verification-service
  namespace: email-verification
spec:
  selector:
    app: email-verification
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8080
  type: ClusterIP
```

#### ingress.yaml

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: email-verification-ingress
  namespace: email-verification
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  tls:
  - hosts:
    - verification.yourdomain.com
    secretName: verification-tls
  rules:
  - host: verification.yourdomain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: email-verification-service
            port:
              number: 80
```

### 3. 雲服務部署

#### AWS ECS

```json
{
  "family": "email-verification",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "256",
  "memory": "512",
  "executionRoleArn": "arn:aws:iam::account:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::account:role/ecsTaskRole",
  "containerDefinitions": [
    {
      "name": "email-verification",
      "image": "your-account.dkr.ecr.region.amazonaws.com/email-verification:latest",
      "portMappings": [
        {
          "containerPort": 8080,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "EMAIL_PROVIDER",
          "value": "brevo"
        }
      ],
      "secrets": [
        {
          "name": "BREVO_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:region:account:secret:email-verification/brevo-api-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/email-verification",
          "awslogs-region": "us-west-2",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

#### Google Cloud Run

```yaml
apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  name: email-verification
  annotations:
    run.googleapis.com/ingress: all
    run.googleapis.com/execution-environment: gen2
spec:
  template:
    metadata:
      annotations:
        autoscaling.knative.dev/maxScale: "10"
        run.googleapis.com/cpu-throttling: "false"
    spec:
      containerConcurrency: 100
      containers:
      - image: gcr.io/your-project/email-verification:latest
        ports:
        - containerPort: 8080
        env:
        - name: EMAIL_PROVIDER
          value: "brevo"
        - name: BREVO_API_KEY
          valueFrom:
            secretKeyRef:
              name: email-verification-secrets
              key: brevo-api-key
        resources:
          limits:
            cpu: "1"
            memory: "512Mi"
```

## 環境配置

### 開發環境

```bash
# 設置環境變數
export EMAIL_PROVIDER=brevo
export BREVO_API_KEY=your-api-key
export SENDER_EMAIL=noreply@yourdomain.com
export SENDER_NAME=Your App
export CALLBACK_BASE_URL=https://api.yourdomain.com
export DEBUG=true
export LOG_LEVEL=DEBUG

# 啟動服務
python app.py
```

### 生產環境

```bash
# 使用 systemd 服務
sudo systemctl enable email-verification
sudo systemctl start email-verification

# 或使用 Docker
docker run -d \
  --name email-verification \
  -p 8080:8080 \
  -e EMAIL_PROVIDER=brevo \
  -e BREVO_API_KEY=your-api-key \
  -e SENDER_EMAIL=noreply@yourdomain.com \
  -e SENDER_NAME=Your App \
  -e CALLBACK_BASE_URL=https://api.yourdomain.com \
  -e DEBUG=false \
  -e LOG_LEVEL=WARNING \
  your-registry/email-verification:latest
```

## 監控和日誌

### Prometheus 監控

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'email-verification'
    static_configs:
      - targets: ['email-verification:8080']
    metrics_path: '/metrics'
    scrape_interval: 5s
```

### Grafana 儀表板

```json
{
  "dashboard": {
    "title": "Email Verification Service",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ]
      },
      {
        "title": "Error Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total{status=~\"5..\"}[5m])",
            "legendFormat": "5xx errors"
          }
        ]
      }
    ]
  }
}
```

### 日誌聚合

```yaml
# fluentd.conf
<source>
  @type tail
  path /var/log/email-verification/*.log
  pos_file /var/log/fluentd/email-verification.log.pos
  tag email-verification
  format json
</source>

<match email-verification>
  @type elasticsearch
  host elasticsearch
  port 9200
  index_name email-verification
  type_name _doc
</match>
```

## 安全配置

### SSL/TLS 證書

```bash
# 使用 Let's Encrypt
certbot certonly --webroot -w /var/www/html -d verification.yourdomain.com

# 或使用自簽名證書
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes
```

### 防火牆配置

```bash
# UFW 配置
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

# 或使用 iptables
iptables -A INPUT -p tcp --dport 22 -j ACCEPT
iptables -A INPUT -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j ACCEPT
iptables -A INPUT -j DROP
```

## 備份和恢復

### 數據庫備份

```bash
# PostgreSQL 備份
pg_dump -h localhost -U verification_user verification > backup_$(date +%Y%m%d_%H%M%S).sql

# 恢復
psql -h localhost -U verification_user verification < backup_20250127_120000.sql
```

### 配置文件備份

```bash
# 備份配置
tar -czf config_backup_$(date +%Y%m%d_%H%M%S).tar.gz config/ templates/

# 恢復配置
tar -xzf config_backup_20250127_120000.tar.gz
```

## 故障排除

### 常見問題

1. **服務無法啟動**
   - 檢查環境變數是否正確設置
   - 檢查端口是否被佔用
   - 查看日誌文件

2. **郵件發送失敗**
   - 驗證 API Key 是否正確
   - 檢查網路連接
   - 確認發件人地址已驗證

3. **數據庫連接失敗**
   - 檢查數據庫服務是否運行
   - 驗證連接字符串
   - 確認用戶權限

### 日誌分析

```bash
# 查看錯誤日誌
grep "ERROR" /var/log/email-verification/verification.log

# 查看特定時間段的日誌
grep "2025-01-27 10:" /var/log/email-verification/verification.log

# 實時監控日誌
tail -f /var/log/email-verification/verification.log
```

## 性能優化

### 數據庫優化

```sql
-- 創建索引
CREATE INDEX idx_verification_token ON verification_tokens(token);
CREATE INDEX idx_verification_email ON verification_tokens(email);
CREATE INDEX idx_verification_status ON verification_tokens(status);
CREATE INDEX idx_verification_expires ON verification_tokens(expires_at);

-- 清理過期數據
DELETE FROM verification_tokens WHERE expires_at < NOW() - INTERVAL '7 days';
```

### 緩存配置

```python
# Redis 緩存配置
CACHE_CONFIG = {
    'CACHE_TYPE': 'redis',
    'CACHE_REDIS_HOST': 'localhost',
    'CACHE_REDIS_PORT': 6379,
    'CACHE_REDIS_DB': 0,
    'CACHE_DEFAULT_TIMEOUT': 300
}
```

這個部署指南涵蓋了從開發到生產環境的各種部署方式，包括 Docker、Kubernetes、雲服務等，以及監控、安全、備份等重要方面。
