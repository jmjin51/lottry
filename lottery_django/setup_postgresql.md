# PostgreSQL 设置指南

## 1. 安装PostgreSQL

### Windows
1. 下载PostgreSQL: https://www.postgresql.org/download/windows/
2. 安装时记住设置的密码
3. 默认端口: 5432

### 使用Docker (推荐)
```bash
# 启动PostgreSQL容器
docker run --name lottery-postgres \
  -e POSTGRES_DB=lottery_db \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=password \
  -p 5432:5432 \
  -d postgres:15

# 启动体育数据库容器
docker run --name lottery-sports-postgres \
  -e POSTGRES_DB=sports_db \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=password \
  -p 5433:5432 \
  -d postgres:15
```

## 2. 创建环境变量文件

创建 `.env` 文件：
```env
# 数据库配置
DB_NAME=lottery_db
DB_USER=postgres
DB_PASSWORD=password
DB_HOST=localhost
DB_PORT=5432

# 体育数据库配置
SPORTS_DB_NAME=sports_db
SPORTS_DB_USER=postgres
SPORTS_DB_PASSWORD=password
SPORTS_DB_HOST=localhost
SPORTS_DB_PORT=5433
```

## 3. 安装Python依赖

```bash
pip install psycopg2-binary
```

## 4. 创建数据库

```sql
-- 连接到PostgreSQL
psql -U postgres

-- 创建数据库
CREATE DATABASE lottery_db;
CREATE DATABASE sports_db;
```

## 5. 运行迁移

```bash
python manage.py migrate
```

## 优势

✅ **强大的迁移支持** - 支持复杂的字段操作
✅ **更好的性能** - 处理大量数据更高效
✅ **完整的功能** - 支持JSON字段、数组等高级功能
✅ **并发支持** - 多用户同时访问无问题
✅ **数据完整性** - 更好的约束和索引支持
