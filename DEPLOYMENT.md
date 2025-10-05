# 彩票系统部署指南

## 🚀 快速部署

### 1. 系统要求

- **操作系统**: macOS, Linux, Windows
- **Python**: 3.8+
- **Node.js**: 16+
- **PostgreSQL**: 12+
- **Redis**: 6+

### 2. 一键启动

```bash
# 启动所有服务
./quick_start.sh

# 停止所有服务
./quick_stop.sh
```

### 3. 手动启动

#### 后端服务 (Django)

```bash
cd lottery_django

# 安装依赖
pip install -r requirements.txt

# 数据库迁移
python manage.py migrate

# 启动服务
python manage.py runserver 0.0.0.0:8000
```

#### 前端服务 (Vue)

```bash
cd wap

# 安装依赖
npm install

# 启动服务
npm run dev
```

#### 数据库服务

```bash
# PostgreSQL
brew services start postgresql

# Redis
brew services start redis
```

## 🔧 配置说明

### 1. 数据库配置

编辑 `lottery_django/lottery_django/settings.py`:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'lottery_django',
        'USER': 'lottery_user',
        'PASSWORD': 'lottery_pass',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### 2. Redis配置

编辑 `lottery_django/lottery_django/settings.py`:

```python
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [('127.0.0.1', 6379)],
        },
    },
}
```

### 3. 支付配置

编辑 `lottery_django/apps/payments/config.py`:

```python
# 支付宝配置
ALIPAY_APP_ID = 'your_app_id'
ALIPAY_PRIVATE_KEY = 'your_private_key'
ALIPAY_PUBLIC_KEY = 'alipay_public_key'

# 微信支付配置
WECHAT_APP_ID = 'your_app_id'
WECHAT_MCH_ID = 'your_mch_id'
WECHAT_API_KEY = 'your_api_key'
```

## 📊 监控和维护

### 1. 系统监控

```bash
# 单次监控
python system_monitor.py --once

# 持续监控
python system_monitor.py --continuous 30
```

### 2. 健康检查

```bash
# 检查系统状态
python health_check.py
```

### 3. 性能测试

```bash
# 运行性能测试
python performance_test.py
```

## 🐳 Docker部署

### 1. 使用Docker Compose

```bash
# 启动所有服务
docker-compose up -d

# 停止所有服务
docker-compose down
```

### 2. 单独部署

```bash
# 构建镜像
docker build -t lottery-django ./lottery_django
docker build -t lottery-frontend ./wap

# 运行容器
docker run -d -p 8000:8000 lottery-django
docker run -d -p 3000:3000 lottery-frontend
```

## 🔒 安全配置

### 1. 环境变量

创建 `.env` 文件:

```bash
# 数据库配置
DATABASE_URL=postgresql://user:password@localhost:5432/lottery_django

# Redis配置
REDIS_URL=redis://localhost:6379/0

# 安全密钥
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=your-jwt-secret

# 支付配置
ALIPAY_APP_ID=your_app_id
WECHAT_APP_ID=your_app_id
```

### 2. 防火墙配置

```bash
# 开放必要端口
sudo ufw allow 8000  # Django API
sudo ufw allow 3000  # 前端服务
sudo ufw allow 5432  # PostgreSQL
sudo ufw allow 6379  # Redis
```

### 3. SSL证书

```bash
# 使用Let's Encrypt
sudo certbot --nginx -d yourdomain.com
```

## 📈 性能优化

### 1. 数据库优化

```bash
# 运行优化脚本
python lottery_django/postgresql_optimization.py
```

### 2. 缓存配置

```python
# Redis缓存
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
    }
}
```

### 3. 静态文件

```bash
# 收集静态文件
python manage.py collectstatic

# 使用CDN
STATIC_URL = 'https://cdn.yourdomain.com/static/'
```

## 🚨 故障排除

### 1. 常见问题

**问题**: 端口被占用
```bash
# 查看端口使用情况
lsof -ti:8000
lsof -ti:3000

# 杀死进程
kill -9 <PID>
```

**问题**: 数据库连接失败
```bash
# 检查PostgreSQL状态
brew services list | grep postgresql

# 重启PostgreSQL
brew services restart postgresql
```

**问题**: Redis连接失败
```bash
# 检查Redis状态
redis-cli ping

# 重启Redis
brew services restart redis
```

### 2. 日志查看

```bash
# Django日志
tail -f lottery_django/django.log

# 前端日志
tail -f wap/frontend.log

# 系统日志
tail -f /var/log/syslog
```

### 3. 性能分析

```bash
# 数据库查询分析
python manage.py shell
>>> from django.db import connection
>>> connection.queries

# 内存使用分析
python -m memory_profiler manage.py runserver
```

## 🔄 备份和恢复

### 1. 数据备份

```bash
# 自动备份
python django_backup.py

# 手动备份
python manage.py dumpdata > backup.json
```

### 2. 数据恢复

```bash
# 从备份恢复
python manage.py loaddata backup.json
```

### 3. 定期备份

```bash
# 添加到crontab
0 2 * * * /path/to/django_backup.py
```

## 📞 技术支持

- **文档**: [项目文档](./README.md)
- **问题报告**: [GitHub Issues](https://github.com/your-repo/issues)
- **安全报告**: security@yourdomain.com

## 📝 更新日志

- **v1.0.0**: 初始版本发布
- **v1.1.0**: 添加支付系统
- **v1.2.0**: 添加监控功能
- **v1.3.0**: 添加Docker支持

---

**注意**: 请根据实际环境调整配置参数，确保系统安全稳定运行。
