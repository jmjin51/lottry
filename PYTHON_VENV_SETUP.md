# Python虚拟环境设置指南

本指南将帮助您在Python虚拟环境中运行Django彩票系统项目。

## 📁 文件说明

| 文件名 | 描述 | 用途 |
|--------|------|------|
| `lottery_env/` | Python虚拟环境目录 | 隔离的Python环境 |
| `start_django_venv.sh` | 完整Django启动脚本 | 包含所有配置的启动脚本 |
| `start_celery_venv.sh` | Celery启动脚本 | 异步任务处理 |
| `run_django_simple.sh` | 简化Django启动脚本 | 快速启动Django服务器 |
| `PYTHON_VENV_SETUP.md` | 本说明文档 | 使用指南 |

## 🚀 快速开始

### 1. 激活虚拟环境

```bash
# 激活虚拟环境
source lottery_env/bin/activate

# 验证环境
python --version
pip list
```

### 2. 启动Django服务器

#### 方法一：使用简化脚本（推荐）
```bash
./run_django_simple.sh
```

#### 方法二：使用完整脚本
```bash
./start_django_venv.sh
```

#### 方法三：手动启动
```bash
# 激活环境
source lottery_env/bin/activate

# 设置环境变量
export DEBUG=True
export SECRET_KEY="django-insecure-change-this-in-production-key-123456789"
export ALLOWED_HOSTS="localhost,127.0.0.1,0.0.0.0"
export DJANGO_SETTINGS_MODULE="config.settings.development"

# 进入项目目录
cd lottery_django

# 运行迁移
python manage.py migrate

# 启动服务器
python manage.py runserver 0.0.0.0:8000
```

### 3. 启动Celery（可选）

```bash
./start_celery_venv.sh
```

## 🌐 访问地址

| 服务 | 地址 | 描述 |
|------|------|------|
| Django主页 | http://localhost:8000 | Django应用主页 |
| Django管理 | http://localhost:8000/admin | 后台管理系统 |
| API接口 | http://localhost:8000/api/ | REST API接口 |
| API文档 | http://localhost:8000/api/docs/ | API文档页面 |

### 默认管理员账户
- **用户名**: admin
- **密码**: admin123

## 📦 已安装的包

### 核心框架
- **Django 5.2** - Web框架
- **Django REST Framework 3.15.2** - API框架
- **Django Simple JWT 5.3.0** - JWT认证

### 数据库和缓存
- **Redis 5.0.1** - 缓存和消息队列
- **Django Redis 5.4.0** - Redis集成
- **Psycopg2 Binary 2.9.10** - PostgreSQL驱动

### 异步任务
- **Celery 5.3.6** - 异步任务队列
- **Django Celery Beat 2.8.1** - 定时任务

### WebSocket支持
- **Channels 4.1.0** - WebSocket框架
- **Channels Redis 4.2.0** - Redis通道层

### 工具库
- **Python Decouple 3.8** - 环境变量管理
- **Django CORS Headers 4.3.1** - 跨域支持
- **Django Filter 24.2** - 数据过滤
- **Pillow 10.4.0** - 图像处理
- **Requests 2.31.0** - HTTP客户端
- **BeautifulSoup4 4.12.2** - HTML解析

### 安全和认证
- **PyOTP 2.9.0** - 双因素认证
- **QRCode 8.2** - 二维码生成
- **Cryptography 46.0.2** - 加密库

### 系统监控
- **PSUtil 7.1.0** - 系统信息

### 开发工具
- **Black 24.4.2** - 代码格式化
- **Flake8 7.0.0** - 代码检查

### 生产部署
- **Gunicorn 21.2.0** - WSGI服务器
- **WhiteNoise 6.6.0** - 静态文件服务

## 🔧 环境变量

虚拟环境启动时会自动设置以下环境变量：

```bash
DEBUG=True
SECRET_KEY="django-insecure-change-this-in-production-key-123456789"
ALLOWED_HOSTS="localhost,127.0.0.1,0.0.0.0"
DATABASE_URL="sqlite:///db.sqlite3"
REDIS_URL="redis://localhost:6379/0"
CELERY_BROKER_URL="redis://localhost:6379/0"
CELERY_RESULT_BACKEND="redis://localhost:6379/0"
CORS_ALLOWED_ORIGINS="http://localhost:1667,http://127.0.0.1:1667"
CORS_ALLOW_CREDENTIALS=True
DJANGO_SETTINGS_MODULE="config.settings.development"
```

## 🛠️ 常用命令

### Django管理命令
```bash
# 激活环境
source lottery_env/bin/activate
cd lottery_django

# 数据库迁移
python manage.py makemigrations
python manage.py migrate

# 创建超级用户
python manage.py createsuperuser

# 收集静态文件
python manage.py collectstatic

# 运行测试
python manage.py test

# 检查项目
python manage.py check
```

### 包管理
```bash
# 查看已安装的包
pip list

# 安装新包
pip install package_name

# 更新包
pip install --upgrade package_name

# 导出依赖
pip freeze > requirements_new.txt
```

## 🚨 故障排除

### 常见问题

1. **虚拟环境激活失败**
   ```bash
   # 检查Python版本
   python3 --version
   
   # 重新创建虚拟环境
   rm -rf lottery_env
   python3 -m venv lottery_env
   ```

2. **Django启动失败**
   ```bash
   # 检查设置模块
   export DJANGO_SETTINGS_MODULE="config.settings.development"
   
   # 检查依赖
   pip install -r lottery_django/requirements.txt
   ```

3. **数据库错误**
   ```bash
   # 删除数据库文件重新创建
   rm lottery_django/db.sqlite3
   python manage.py migrate
   ```

4. **端口被占用**
   ```bash
   # 查找占用端口的进程
   lsof -i :8000
   
   # 杀死进程
   kill -9 PID
   ```

### 日志查看
```bash
# Django日志
tail -f logs/django.log

# 系统日志
journalctl -u django
```

## 📚 开发建议

1. **代码格式化**
   ```bash
   black lottery_django/
   flake8 lottery_django/
   ```

2. **数据库备份**
   ```bash
   cp lottery_django/db.sqlite3 backup/db_$(date +%Y%m%d_%H%M%S).sqlite3
   ```

3. **环境隔离**
   - 每个项目使用独立的虚拟环境
   - 不要在生产环境使用虚拟环境
   - 定期更新依赖包

## 🔄 更新和维护

### 更新依赖
```bash
source lottery_env/bin/activate
pip install --upgrade pip
pip install --upgrade -r lottery_django/requirements.txt
```

### 清理环境
```bash
# 清理pip缓存
pip cache purge

# 清理虚拟环境
deactivate
rm -rf lottery_env
```

---

**注意**: 这是一个开发环境配置，生产环境请使用适当的配置和安全措施。
