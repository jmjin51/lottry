# Lottery Django 项目

一个专业的彩票管理系统，基于Django 5.2构建，提供完整的彩票管理、用户管理、支付处理等功能。

## 项目特性

- **用户管理**: 完整的用户注册、登录、权限管理
- **彩票管理**: 支持多种彩票类型的投注和管理
- **支付系统**: 集成多种支付方式
- **实时通信**: WebSocket支持实时消息推送
- **性能监控**: 内置性能监控和日志系统
- **API接口**: RESTful API设计，支持移动端和Web端

## 技术栈

- **后端框架**: Django 5.2
- **API框架**: Django REST Framework
- **认证系统**: JWT (JSON Web Token)
- **数据库**: SQLite (开发) / PostgreSQL (生产)
- **缓存**: Redis
- **异步任务**: Celery
- **WebSocket**: Django Channels
- **前端**: React (移动端)

## 项目结构

```
lottery_django/
├── config/                 # 配置文件
│   └── settings/          # 环境配置
├── apps/                  # 应用目录
│   ├── authentication/    # 认证应用
│   ├── users/            # 用户管理
│   ├── sports/           # 体育彩票
│   ├── betting/          # 投注管理
│   ├── payments/         # 支付处理
│   ├── chat/             # 聊天系统
│   ├── admin/            # 后台管理
│   └── ...
├── scripts/              # 工具脚本
├── docs/                 # 项目文档
└── manage.py            # Django管理脚本
```

## 快速开始

### 环境要求

- Python 3.11+
- Redis
- Node.js 16+ (前端开发)

### 安装步骤

1. **克隆项目**
```bash
git clone <repository-url>
cd lottery_django
```

2. **创建虚拟环境**
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **环境配置**
```bash
# 复制环境变量模板
cp env_template.txt .env
# 编辑.env文件，配置必要的环境变量
```

5. **数据库迁移**
```bash
python manage.py makemigrations
python manage.py migrate
```

6. **创建超级用户**
```bash
python manage.py createsuperuser
```

7. **启动服务**
```bash
# 启动Django服务器
python manage.py runserver

# 启动Celery (异步任务)
celery -A lottery_django worker -l info

# 启动Celery Beat (定时任务)
celery -A lottery_django beat -l info
```

## 环境配置

### 开发环境
```bash
# 使用开发配置
export DJANGO_SETTINGS_MODULE=config.settings.development
python manage.py runserver
```

### 生产环境
```bash
# 使用生产配置
export DJANGO_SETTINGS_MODULE=config.settings.production
gunicorn lottery_django.wsgi:application
```

## API文档

### 认证接口
- `POST /api/auth/login/` - 用户登录
- `POST /api/auth/register/` - 用户注册
- `POST /api/auth/refresh/` - 刷新Token
- `POST /api/auth/logout/` - 用户登出

### 用户接口
- `GET /api/user/profile/` - 获取用户信息
- `PUT /api/user/profile/` - 更新用户信息
- `GET /api/user/bets/` - 获取投注记录

### 彩票接口
- `GET /api/sports/games/` - 获取体育赛事
- `POST /api/betting/place/` - 下注
- `GET /api/betting/history/` - 投注历史

## 开发指南

### 代码规范
- 使用Black进行代码格式化
- 使用Flake8进行代码检查
- 遵循PEP 8编码规范

### 测试
```bash
# 运行测试
python manage.py test

# 使用pytest
pytest
```

### 代码格式化
```bash
# 格式化代码
black .

# 检查代码质量
flake8 .
```

## 部署指南

### Docker部署
```bash
# 构建镜像
docker build -t lottery-django .

# 运行容器
docker run -p 8000:8000 lottery-django
```

### 生产环境配置
1. 配置环境变量
2. 设置数据库连接
3. 配置Redis缓存
4. 设置静态文件服务
5. 配置HTTPS

## 贡献指南

1. Fork项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 许可证

本项目采用MIT许可证。

## 联系方式

如有问题或建议，请联系开发团队。