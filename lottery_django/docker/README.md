# Docker容器化部署指南

本文档介绍如何使用Docker部署Django彩票投注系统。

## 目录结构

```
docker/
├── Dockerfile              # 开发环境Dockerfile
├── Dockerfile.prod         # 生产环境Dockerfile
├── docker-compose.yml      # 开发环境编排文件
├── docker-compose.prod.yml # 生产环境编排文件
├── docker-compose.override.yml # 开发环境覆盖文件
├── nginx.conf              # 开发环境Nginx配置
├── nginx.prod.conf         # 生产环境Nginx配置
├── init.sql                # 数据库初始化脚本
├── env.example             # 环境变量示例文件
└── README.md               # 本文档
```

## 快速开始

### 1. 环境准备

确保已安装以下软件：
- Docker Desktop (Windows/Mac) 或 Docker Engine (Linux)
- Docker Compose

### 2. 配置环境变量

```bash
# 复制环境变量示例文件
cp docker/env.example docker/.env

# 编辑环境变量文件
vim docker/.env
```

### 3. 开发环境部署

```bash
# 使用部署脚本（推荐）
./scripts/deploy.sh deploy

# 或手动执行
docker-compose -f docker/docker-compose.yml up -d
```

### 4. 生产环境部署

```bash
# 配置生产环境变量
cp docker/env.example docker/.env.prod
vim docker/.env.prod

# 部署生产环境
./scripts/deploy.sh prod
```

## 服务说明

### 核心服务

- **web**: Django应用服务
- **db**: PostgreSQL数据库
- **redis**: Redis缓存服务
- **celery**: Celery异步任务处理
- **celery-beat**: Celery定时任务
- **nginx**: Nginx反向代理

### 开发工具（仅开发环境）

- **db-admin**: Adminer数据库管理界面 (http://localhost:8080)
- **redis-admin**: Redis Commander管理界面 (http://localhost:8081)

## 端口映射

| 服务 | 端口 | 说明 |
|------|------|------|
| web | 8000 | Django应用 |
| db | 5432 | PostgreSQL数据库 |
| redis | 6379 | Redis缓存 |
| nginx | 80/443 | HTTP/HTTPS |
| db-admin | 8080 | 数据库管理 |
| redis-admin | 8081 | Redis管理 |

## 环境变量配置

### 必需配置

```bash
# Django配置
SECRET_KEY=your-secret-key-here
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# 数据库配置
DATABASE_URL=postgresql://postgres:password@db:5432/lottery_db
POSTGRES_DB=lottery_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password

# Redis配置
REDIS_URL=redis://redis:6379/0

# Celery配置
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2
```

### 可选配置

```bash
# 邮件配置
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# 支付配置
ALIPAY_APP_ID=your-alipay-app-id
ALIPAY_PRIVATE_KEY=your-alipay-private-key
WECHAT_APP_ID=your-wechat-app-id
WECHAT_MCH_ID=your-wechat-mch-id
WECHAT_API_KEY=your-wechat-api-key
```

## 部署脚本使用

### Linux/Mac

```bash
# 开发环境部署
./scripts/deploy.sh deploy

# 生产环境部署
./scripts/deploy.sh prod

# 停止服务
./scripts/deploy.sh stop

# 重启服务
./scripts/deploy.sh restart

# 查看日志
./scripts/deploy.sh logs

# 清理资源
./scripts/deploy.sh cleanup

# 查看状态
./scripts/deploy.sh status
```

### Windows

```powershell
# 开发环境部署
.\scripts\deploy.ps1 deploy

# 生产环境部署
.\scripts\deploy.ps1 prod

# 停止服务
.\scripts\deploy.ps1 stop

# 重启服务
.\scripts\deploy.ps1 restart

# 查看日志
.\scripts\deploy.ps1 logs

# 清理资源
.\scripts\deploy.ps1 cleanup

# 查看状态
.\scripts\deploy.ps1 status
```

## 手动操作

### 构建镜像

```bash
# 开发环境
docker-compose -f docker/docker-compose.yml build

# 生产环境
docker-compose -f docker/docker-compose.prod.yml build
```

### 启动服务

```bash
# 开发环境
docker-compose -f docker/docker-compose.yml up -d

# 生产环境
docker-compose -f docker/docker-compose.prod.yml up -d
```

### 运行数据库迁移

```bash
# 开发环境
docker-compose -f docker/docker-compose.yml exec web python manage.py migrate

# 生产环境
docker-compose -f docker/docker-compose.prod.yml exec web python manage.py migrate
```

### 创建超级用户

```bash
# 开发环境
docker-compose -f docker/docker-compose.yml exec web python manage.py createsuperuser

# 生产环境
docker-compose -f docker/docker-compose.prod.yml exec web python manage.py createsuperuser
```

### 收集静态文件

```bash
# 开发环境
docker-compose -f docker/docker-compose.yml exec web python manage.py collectstatic --noinput

# 生产环境
docker-compose -f docker/docker-compose.prod.yml exec web python manage.py collectstatic --noinput
```

## 监控和日志

### 查看服务状态

```bash
docker-compose -f docker/docker-compose.yml ps
```

### 查看服务日志

```bash
# 查看所有服务日志
docker-compose -f docker/docker-compose.yml logs

# 查看特定服务日志
docker-compose -f docker/docker-compose.yml logs web

# 实时查看日志
docker-compose -f docker/docker-compose.yml logs -f
```

### 进入容器

```bash
# 进入Django容器
docker-compose -f docker/docker-compose.yml exec web bash

# 进入数据库容器
docker-compose -f docker/docker-compose.yml exec db psql -U postgres -d lottery_db
```

## 故障排除

### 常见问题

1. **端口冲突**
   - 检查端口是否被其他服务占用
   - 修改docker-compose.yml中的端口映射

2. **数据库连接失败**
   - 检查数据库服务是否正常启动
   - 验证环境变量配置

3. **静态文件404**
   - 运行`python manage.py collectstatic`
   - 检查Nginx配置中的静态文件路径

4. **Celery任务不执行**
   - 检查Redis连接
   - 验证Celery配置

### 清理和重置

```bash
# 停止并删除所有容器
docker-compose -f docker/docker-compose.yml down

# 删除所有数据卷
docker-compose -f docker/docker-compose.yml down -v

# 清理Docker系统
docker system prune -f
```

## 生产环境注意事项

1. **安全性**
   - 使用强密码
   - 配置HTTPS
   - 设置防火墙规则
   - 定期更新镜像

2. **性能优化**
   - 调整Nginx配置
   - 优化数据库连接池
   - 配置Redis内存限制
   - 使用CDN加速静态文件

3. **监控**
   - 配置日志收集
   - 设置健康检查
   - 监控资源使用情况
   - 设置告警机制

4. **备份**
   - 定期备份数据库
   - 备份配置文件
   - 测试恢复流程
