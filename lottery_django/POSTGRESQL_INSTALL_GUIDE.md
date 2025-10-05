# 🚀 PostgreSQL 快速安装指南

## 方法1: 使用Docker (推荐，最简单)

### 1. 启动Docker Desktop
- 打开Docker Desktop应用程序
- 等待Docker完全启动

### 2. 运行PostgreSQL容器
```bash
# 启动主数据库
docker run --name lottery-postgres \
  -e POSTGRES_DB=lottery_db \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=password \
  -p 5432:5432 \
  -d postgres:15

# 启动体育数据库
docker run --name lottery-sports-postgres \
  -e POSTGRES_DB=sports_db \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=password \
  -p 5433:5432 \
  -d postgres:15
```

### 3. 验证安装
```bash
# 检查容器状态
docker ps

# 测试连接
docker exec -it lottery-postgres psql -U postgres -d lottery_db -c "SELECT version();"
```

## 方法2: 本地安装PostgreSQL

### 1. 下载安装包
- 访问: https://www.postgresql.org/download/windows/
- 下载PostgreSQL 15 Windows安装包

### 2. 安装步骤
1. 运行安装程序
2. 选择安装路径（默认即可）
3. 设置超级用户密码（记住这个密码）
4. 选择端口（默认5432）
5. 完成安装

### 3. 创建数据库
```sql
-- 打开pgAdmin或命令行
psql -U postgres

-- 创建数据库
CREATE DATABASE lottery_db;
CREATE DATABASE sports_db;

-- 退出
\q
```

## 方法3: 使用Chocolatey (Windows包管理器)

```bash
# 安装Chocolatey (如果未安装)
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# 安装PostgreSQL
choco install postgresql

# 启动服务
net start postgresql-x64-15
```

## 🎯 推荐使用方法1 (Docker)

Docker方法最简单，因为：
- ✅ 无需复杂配置
- ✅ 自动管理数据库
- ✅ 易于清理和重置
- ✅ 跨平台兼容

## 下一步

安装完成后，运行：
```bash
python manage.py migrate
```

这将自动创建所有表结构！
