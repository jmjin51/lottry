-- 数据库初始化脚本
-- 创建数据库和用户

-- 创建数据库
CREATE DATABASE IF NOT EXISTS lottery_db;

-- 创建用户
CREATE USER IF NOT EXISTS lottery_user WITH PASSWORD 'lottery_password';

-- 授权
GRANT ALL PRIVILEGES ON DATABASE lottery_db TO lottery_user;

-- 创建扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- 设置时区
SET timezone = 'Asia/Shanghai';

-- 创建索引优化
-- 这些将在Django迁移后自动创建
