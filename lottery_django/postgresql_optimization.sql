-- PostgreSQL性能优化配置
-- 适用于彩票系统的PostgreSQL优化设置

-- 1. 内存配置
-- 设置共享缓冲区为系统内存的25%
ALTER SYSTEM SET shared_buffers = '256MB';

-- 设置有效缓存大小为系统内存的75%
ALTER SYSTEM SET effective_cache_size = '768MB';

-- 设置工作内存为4MB（用于排序和哈希操作）
ALTER SYSTEM SET work_mem = '4MB';

-- 设置维护工作内存为64MB（用于VACUUM、CREATE INDEX等）
ALTER SYSTEM SET maintenance_work_mem = '64MB';

-- 2. 连接配置
-- 设置最大连接数
ALTER SYSTEM SET max_connections = 100;

-- 3. 检查点配置
-- 设置检查点完成目标为200ms
ALTER SYSTEM SET checkpoint_completion_target = 0.7;

-- 设置检查点间隔为5分钟
ALTER SYSTEM SET checkpoint_timeout = '5min';

-- 4. 日志配置
-- 启用查询日志
ALTER SYSTEM SET log_statement = 'mod';

-- 启用慢查询日志（超过1秒的查询）
ALTER SYSTEM SET log_min_duration_statement = 1000;

-- 启用连接日志
ALTER SYSTEM SET log_connections = on;

-- 启用断开连接日志
ALTER SYSTEM SET log_disconnections = on;

-- 5. 查询优化
-- 启用并行查询
ALTER SYSTEM SET max_parallel_workers_per_gather = 2;

-- 设置随机页面成本
ALTER SYSTEM SET random_page_cost = 1.1;

-- 设置序列页面成本
ALTER SYSTEM SET seq_page_cost = 1.0;

-- 6. 锁配置
-- 设置死锁检测超时
ALTER SYSTEM SET deadlock_timeout = '1s';

-- 7. 统计信息
-- 启用统计信息收集
ALTER SYSTEM SET track_activities = on;
ALTER SYSTEM SET track_counts = on;
ALTER SYSTEM SET track_io_timing = on;
ALTER SYSTEM SET track_functions = all;

-- 8. 自动清理配置
-- 启用自动清理
ALTER SYSTEM SET autovacuum = on;

-- 设置自动清理间隔
ALTER SYSTEM SET autovacuum_naptime = '1min';

-- 设置自动清理阈值
ALTER SYSTEM SET autovacuum_vacuum_threshold = 50;
ALTER SYSTEM SET autovacuum_analyze_threshold = 50;

-- 9. 创建索引优化
-- 为常用查询字段创建索引
CREATE INDEX IF NOT EXISTS idx_payments_user_id ON payments_payment(user_id);
CREATE INDEX IF NOT EXISTS idx_payments_status ON payments_payment(status);
CREATE INDEX IF NOT EXISTS idx_payments_created_at ON payments_payment(created_at);

CREATE INDEX IF NOT EXISTS idx_user_withdraw_user_id ON users_userwithdraw(user_id);
CREATE INDEX IF NOT EXISTS idx_user_withdraw_status ON users_userwithdraw(status);
CREATE INDEX IF NOT EXISTS idx_user_withdraw_created_at ON users_userwithdraw(created_at);

CREATE INDEX IF NOT EXISTS idx_chat_messages_room_id ON chat_chatmessage(room_id);
CREATE INDEX IF NOT EXISTS idx_chat_messages_created_at ON chat_chatmessage(created_at);

CREATE INDEX IF NOT EXISTS idx_bet_user_id ON betting_bet(user_id);
CREATE INDEX IF NOT EXISTS idx_bet_status ON betting_bet(status);
CREATE INDEX IF NOT EXISTS idx_bet_created_at ON betting_bet(created_at);

-- 10. 创建复合索引
CREATE INDEX IF NOT EXISTS idx_payments_user_status ON payments_payment(user_id, status);
CREATE INDEX IF NOT EXISTS idx_user_withdraw_user_status ON users_userwithdraw(user_id, status);
CREATE INDEX IF NOT EXISTS idx_chat_messages_room_created ON chat_chatmessage(room_id, created_at);

-- 11. 创建部分索引（只对特定状态的数据建立索引）
CREATE INDEX IF NOT EXISTS idx_payments_pending ON payments_payment(created_at) WHERE status = 'pending';
CREATE INDEX IF NOT EXISTS idx_user_withdraw_pending ON users_userwithdraw(created_at) WHERE status = 'pending';

-- 12. 创建函数索引
CREATE INDEX IF NOT EXISTS idx_payments_date ON payments_payment(DATE(created_at));
CREATE INDEX IF NOT EXISTS idx_user_withdraw_date ON users_userwithdraw(DATE(created_at));

-- 重新加载配置
SELECT pg_reload_conf();

-- 显示当前配置
SELECT name, setting, unit, context FROM pg_settings 
WHERE name IN (
    'shared_buffers', 'effective_cache_size', 'work_mem', 
    'maintenance_work_mem', 'max_connections', 'checkpoint_completion_target',
    'log_statement', 'log_min_duration_statement', 'autovacuum'
);
