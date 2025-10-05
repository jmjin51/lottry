-- 彩票系统PostgreSQL性能优化配置
-- 基于现有系统特点的深度优化设置

-- ==============================================
-- 1. 内存配置优化
-- ==============================================

-- 共享缓冲区：设置为系统内存的25-30%
-- 对于4GB内存的系统，设置为1GB
ALTER SYSTEM SET shared_buffers = '1GB';

-- 有效缓存大小：设置为系统内存的75%
-- 包括操作系统缓存和PostgreSQL共享缓冲区
ALTER SYSTEM SET effective_cache_size = '3GB';

-- 工作内存：用于排序、哈希连接等操作
-- 根据并发连接数调整，避免内存溢出
ALTER SYSTEM SET work_mem = '16MB';

-- 维护工作内存：用于VACUUM、CREATE INDEX等维护操作
ALTER SYSTEM SET maintenance_work_mem = '256MB';

-- ==============================================
-- 2. 连接和并发配置
-- ==============================================

-- 最大连接数：根据应用需求设置
ALTER SYSTEM SET max_connections = 200;

-- 检查点配置：优化写入性能
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET checkpoint_timeout = '15min';
ALTER SYSTEM SET max_wal_size = '4GB';
ALTER SYSTEM SET min_wal_size = '1GB';

-- ==============================================
-- 3. 查询优化配置
-- ==============================================

-- 随机页面成本：针对SSD优化
ALTER SYSTEM SET random_page_cost = 1.1;

-- 顺序页面成本
ALTER SYSTEM SET seq_page_cost = 1.0;

-- CPU成本配置
ALTER SYSTEM SET cpu_tuple_cost = 0.01;
ALTER SYSTEM SET cpu_index_tuple_cost = 0.005;
ALTER SYSTEM SET cpu_operator_cost = 0.0025;

-- 并行查询配置
ALTER SYSTEM SET max_parallel_workers_per_gather = 4;
ALTER SYSTEM SET max_parallel_workers = 8;
ALTER SYSTEM SET max_parallel_maintenance_workers = 4;

-- ==============================================
-- 4. 日志和监控配置
-- ==============================================

-- 慢查询日志：记录超过500ms的查询
ALTER SYSTEM SET log_min_duration_statement = 500;

-- 记录修改语句
ALTER SYSTEM SET log_statement = 'mod';

-- 连接日志
ALTER SYSTEM SET log_connections = on;
ALTER SYSTEM SET log_disconnections = on;

-- 锁等待日志
ALTER SYSTEM SET log_lock_waits = on;

-- 死锁检测
ALTER SYSTEM SET deadlock_timeout = '1s';

-- ==============================================
-- 5. 自动清理优化
-- ==============================================

-- 启用自动清理
ALTER SYSTEM SET autovacuum = on;

-- 自动清理间隔
ALTER SYSTEM SET autovacuum_naptime = '30s';

-- 自动清理阈值
ALTER SYSTEM SET autovacuum_vacuum_threshold = 25;
ALTER SYSTEM SET autovacuum_analyze_threshold = 25;

-- 自动清理比例因子
ALTER SYSTEM SET autovacuum_vacuum_scale_factor = 0.1;
ALTER SYSTEM SET autovacuum_analyze_scale_factor = 0.05;

-- 自动清理工作进程数
ALTER SYSTEM SET autovacuum_max_workers = 3;

-- ==============================================
-- 6. 统计信息配置
-- ==============================================

-- 启用统计信息收集
ALTER SYSTEM SET track_activities = on;
ALTER SYSTEM SET track_counts = on;
ALTER SYSTEM SET track_io_timing = on;
ALTER SYSTEM SET track_functions = all;

-- 统计信息目标
ALTER SYSTEM SET default_statistics_target = 100;

-- ==============================================
-- 7. 彩票系统专用索引优化
-- ==============================================

-- 支付相关索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_user_status_created 
ON payments_payment(user_id, status, created_at);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_amount_status 
ON payments_payment(amount, status) WHERE status IN ('success', 'pending');

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_created_status 
ON payments_payment(created_at, status) WHERE status = 'pending';

-- 投注相关索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_user_status_created 
ON betting_bet(user_id, status, created_at);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_lottery_draw 
ON betting_bet(lottery_type, draw_number, status);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_amount_status 
ON betting_bet(bet_amount, status) WHERE status IN ('won', 'lost');

-- 用户相关索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_username_active 
ON users_user(username, is_active);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_email_active 
ON users_user(email, is_active);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_phone_active 
ON users_user(phone_number, is_active);

-- 聊天相关索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_messages_room_created 
ON chat_chatmessage(room_id, created_at DESC);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_messages_sender_created 
ON chat_chatmessage(sender_id, created_at DESC);

-- 体育相关索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_football_matches_date_status 
ON sports_footballmatch(match_date, status);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_basketball_matches_date_status 
ON sports_basketballmatch(match_date, status);

-- ==============================================
-- 8. 复合索引优化
-- ==============================================

-- 支付统计复合索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_stats 
ON payments_payment(user_id, status, created_at, amount) 
WHERE status IN ('success', 'failed');

-- 投注统计复合索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_stats 
ON betting_bet(user_id, lottery_type, status, created_at, bet_amount) 
WHERE status IN ('won', 'lost');

-- 用户活跃度复合索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_activity 
ON users_user(is_active, last_login, date_joined);

-- ==============================================
-- 9. 部分索引优化（针对特定状态）
-- ==============================================

-- 待处理支付索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_pending_created 
ON payments_payment(created_at) WHERE status = 'pending';

-- 成功支付索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_success_created 
ON payments_payment(created_at) WHERE status = 'success';

-- 待处理投注索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_pending_created 
ON betting_bet(created_at) WHERE status = 'pending';

-- 中奖投注索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_won_created 
ON betting_bet(created_at) WHERE status = 'won';

-- ==============================================
-- 10. 函数索引优化
-- ==============================================

-- 日期函数索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_date 
ON payments_payment(DATE(created_at));

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_date 
ON betting_bet(DATE(created_at));

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_joined_date 
ON users_user(DATE(date_joined));

-- 时间范围索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_hour 
ON payments_payment(EXTRACT(hour FROM created_at));

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_hour 
ON betting_bet(EXTRACT(hour FROM created_at));

-- ==============================================
-- 11. 文本搜索索引
-- ==============================================

-- 用户名文本搜索
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_username_gin 
ON users_user USING gin(to_tsvector('english', username));

-- 邮箱文本搜索
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_email_gin 
ON users_user USING gin(to_tsvector('english', email));

-- ==============================================
-- 12. 外键索引优化
-- ==============================================

-- 确保所有外键都有对应索引
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_user_fk 
ON payments_payment(user_id);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_user_fk 
ON betting_bet(user_id);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_type_fk 
ON betting_bet(bet_type_id);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_messages_room_fk 
ON chat_chatmessage(room_id);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_messages_sender_fk 
ON chat_chatmessage(sender_id);

-- ==============================================
-- 13. 统计视图创建
-- ==============================================

-- 用户统计视图
CREATE OR REPLACE VIEW user_statistics AS
SELECT 
    u.id,
    u.username,
    u.email,
    u.date_joined,
    u.last_login,
    u.is_active,
    COALESCE(ub.balance, 0) as balance,
    COALESCE(payment_stats.total_deposits, 0) as total_deposits,
    COALESCE(payment_stats.total_withdrawals, 0) as total_withdrawals,
    COALESCE(betting_stats.total_bets, 0) as total_bets,
    COALESCE(betting_stats.total_wins, 0) as total_wins,
    COALESCE(betting_stats.win_rate, 0) as win_rate,
    COALESCE(betting_stats.total_bet_amount, 0) as total_bet_amount,
    COALESCE(betting_stats.total_winnings, 0) as total_winnings
FROM users_user u
LEFT JOIN users_userbalance ub ON u.id = ub.user_id
LEFT JOIN (
    SELECT 
        user_id,
        SUM(CASE WHEN transaction_type = 'deposit' THEN amount ELSE 0 END) as total_deposits,
        SUM(CASE WHEN transaction_type = 'withdrawal' THEN amount ELSE 0 END) as total_withdrawals
    FROM payments_transaction
    GROUP BY user_id
) payment_stats ON u.id = payment_stats.user_id
LEFT JOIN (
    SELECT 
        user_id,
        COUNT(*) as total_bets,
        SUM(CASE WHEN status = 'won' THEN 1 ELSE 0 END) as total_wins,
        SUM(bet_amount) as total_bet_amount,
        SUM(CASE WHEN status = 'won' THEN actual_win ELSE 0 END) as total_winnings,
        CASE 
            WHEN COUNT(*) > 0 THEN 
                (SUM(CASE WHEN status = 'won' THEN 1 ELSE 0 END)::float / COUNT(*)) * 100
            ELSE 0 
        END as win_rate
    FROM betting_bet
    GROUP BY user_id
) betting_stats ON u.id = betting_stats.user_id;

-- 支付统计视图
CREATE OR REPLACE VIEW payment_statistics AS
SELECT 
    DATE(created_at) as date,
    COUNT(*) as total_payments,
    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successful_payments,
    SUM(CASE WHEN status = 'success' THEN amount ELSE 0 END) as total_amount,
    AVG(CASE WHEN status = 'success' THEN amount ELSE NULL END) as avg_amount,
    COUNT(DISTINCT user_id) as unique_users,
    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END)::float / COUNT(*) * 100 as success_rate
FROM payments_payment
GROUP BY DATE(created_at)
ORDER BY date DESC;

-- 投注统计视图
CREATE OR REPLACE VIEW betting_statistics AS
SELECT 
    lottery_type,
    DATE(created_at) as date,
    COUNT(*) as total_bets,
    SUM(CASE WHEN status = 'won' THEN 1 ELSE 0 END) as winning_bets,
    SUM(bet_amount) as total_bet_amount,
    SUM(CASE WHEN status = 'won' THEN actual_win ELSE 0 END) as total_winnings,
    AVG(bet_amount) as avg_bet_amount,
    SUM(CASE WHEN status = 'won' THEN 1 ELSE 0 END)::float / COUNT(*) * 100 as win_rate
FROM betting_bet
GROUP BY lottery_type, DATE(created_at)
ORDER BY date DESC, lottery_type;

-- ==============================================
-- 14. 应用配置
-- ==============================================

-- 重新加载配置
SELECT pg_reload_conf();

-- 显示优化后的配置
SELECT name, setting, unit, context 
FROM pg_settings 
WHERE name IN (
    'shared_buffers', 'effective_cache_size', 'work_mem', 
    'maintenance_work_mem', 'max_connections', 'checkpoint_completion_target',
    'log_statement', 'log_min_duration_statement', 'autovacuum',
    'random_page_cost', 'seq_page_cost', 'cpu_tuple_cost'
)
ORDER BY name;

-- 显示索引使用统计
SELECT 
    schemaname,
    relname as tablename,
    indexrelname as indexname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes 
WHERE idx_scan > 0
ORDER BY idx_scan DESC
LIMIT 20;
