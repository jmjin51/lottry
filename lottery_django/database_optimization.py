#!/usr/bin/env python3
"""
数据库性能优化脚本
基于现有PostgreSQL配置，实施深度性能优化策略
"""

import os
import sys
import django
from django.conf import settings
from django.db import connection, transaction
from django.core.management import execute_from_command_line

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

def analyze_database_performance():
    """分析数据库性能瓶颈"""
    print("🔍 分析数据库性能瓶颈...")
    
    with connection.cursor() as cursor:
        # 1. 检查当前数据库配置
        print("\n📊 当前数据库配置:")
        cursor.execute("""
            SELECT name, setting, unit, context 
            FROM pg_settings 
            WHERE name IN (
                'shared_buffers', 'effective_cache_size', 'work_mem', 
                'maintenance_work_mem', 'max_connections', 'checkpoint_completion_target',
                'log_statement', 'log_min_duration_statement', 'autovacuum'
            )
            ORDER BY name;
        """)
        
        for row in cursor.fetchall():
            print(f"  {row[0]}: {row[1]} {row[2] or ''} ({row[3]})")
        
        # 2. 检查慢查询
        print("\n🐌 慢查询分析:")
        cursor.execute("""
            SELECT query, mean_time, calls, total_time
            FROM pg_stat_statements 
            WHERE mean_time > 1000
            ORDER BY mean_time DESC 
            LIMIT 10;
        """)
        
        slow_queries = cursor.fetchall()
        if slow_queries:
            for query in slow_queries:
                print(f"  平均时间: {query[1]:.2f}ms, 调用次数: {query[2]}, 总时间: {query[3]:.2f}ms")
                print(f"  查询: {query[0][:100]}...")
        else:
            print("  未发现慢查询")
        
        # 3. 检查索引使用情况
        print("\n📈 索引使用情况:")
        cursor.execute("""
            SELECT schemaname, tablename, indexname, idx_scan, idx_tup_read, idx_tup_fetch
            FROM pg_stat_user_indexes 
            WHERE idx_scan = 0
            ORDER BY schemaname, tablename;
        """)
        
        unused_indexes = cursor.fetchall()
        if unused_indexes:
            print("  未使用的索引:")
            for idx in unused_indexes:
                print(f"    {idx[1]}.{idx[2]}")
        else:
            print("  所有索引都有使用")
        
        # 4. 检查表大小
        print("\n💾 表大小分析:")
        cursor.execute("""
            SELECT 
                schemaname,
                tablename,
                pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size,
                pg_total_relation_size(schemaname||'.'||tablename) as size_bytes
            FROM pg_tables 
            WHERE schemaname = 'public'
            ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
            LIMIT 10;
        """)
        
        for table in cursor.fetchall():
            print(f"  {table[1]}: {table[2]}")
        
        # 5. 检查连接数
        print("\n🔗 连接数统计:")
        cursor.execute("""
            SELECT 
                state,
                count(*) as connections
            FROM pg_stat_activity 
            WHERE state IS NOT NULL
            GROUP BY state;
        """)
        
        for conn in cursor.fetchall():
            print(f"  {conn[0]}: {conn[1]}")

def create_optimized_indexes():
    """创建优化的索引"""
    print("\n🚀 创建优化的索引...")
    
    with connection.cursor() as cursor:
        # 1. 支付相关索引
        payment_indexes = [
            # 支付表索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_user_status ON payments_payment(user_id, status);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_created_at ON payments_payment(created_at);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_amount ON payments_payment(amount);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_pending ON payments_payment(created_at) WHERE status = 'pending';",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_success ON payments_payment(created_at) WHERE status = 'success';",
            
            # 支付方式索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payment_methods_type_status ON payments_paymentmethod(payment_type, status);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payment_methods_active ON payments_paymentmethod(status, is_default);",
            
            # 交易记录索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_transactions_user ON payments_transaction(user_id);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_transactions_type ON payments_transaction(transaction_type);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_transactions_created ON payments_transaction(created_at);",
        ]
        
        # 2. 投注相关索引
        betting_indexes = [
            # 投注表索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_user_status ON betting_bet(user_id, status);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_created_at ON betting_bet(created_at);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_lottery_type ON betting_bet(lottery_type);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_draw_number ON betting_bet(draw_number);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_pending ON betting_bet(created_at) WHERE status = 'pending';",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_won ON betting_bet(created_at) WHERE status = 'won';",
            
            # 投注类型索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bet_types_active ON betting_bettype(is_active, sort_order);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bet_types_sport ON betting_bettype(sport_type, is_active);",
            
            # 投注选择索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bet_selections_bet ON betting_betselection(bet_id);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bet_selections_match ON betting_betselection(match_id);",
        ]
        
        # 3. 用户相关索引
        user_indexes = [
            # 用户表索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_username ON users_user(username);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_email ON users_user(email);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_phone ON users_user(phone_number);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_active ON users_user(is_active, is_staff);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_created ON users_user(date_joined);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_last_login ON users_user(last_login);",
            
            # 用户余额索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_user_balance_user ON users_userbalance(user_id);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_user_balance_created ON users_userbalance(created_at);",
        ]
        
        # 4. 聊天相关索引
        chat_indexes = [
            # 聊天室索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_rooms_active ON chat_chatroom(is_active);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_rooms_created ON chat_chatroom(created_at);",
            
            # 聊天消息索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_messages_room ON chat_chatmessage(room_id);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_messages_sender ON chat_chatmessage(sender_id);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_messages_created ON chat_chatmessage(created_at);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_messages_room_created ON chat_chatmessage(room_id, created_at);",
        ]
        
        # 5. 体育相关索引
        sports_indexes = [
            # 足球比赛索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_football_matches_date ON sports_footballmatch(match_date);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_football_matches_status ON sports_footballmatch(status);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_football_matches_league ON sports_footballmatch(league);",
            
            # 篮球比赛索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_basketball_matches_date ON sports_basketballmatch(match_date);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_basketball_matches_status ON sports_basketballmatch(status);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_basketball_matches_league ON sports_basketballmatch(league);",
            
            # 市场索引
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_markets_match ON sports_market(match_id);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_markets_type ON sports_market(market_type);",
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_markets_active ON sports_market(is_active);",
        ]
        
        # 执行所有索引创建
        all_indexes = payment_indexes + betting_indexes + user_indexes + chat_indexes + sports_indexes
        
        for i, index_sql in enumerate(all_indexes, 1):
            try:
                print(f"  创建索引 {i}/{len(all_indexes)}: {index_sql.split('idx_')[1].split(' ')[0]}")
                cursor.execute(index_sql)
                print(f"    ✅ 成功")
            except Exception as e:
                print(f"    ❌ 失败: {e}")

def optimize_database_settings():
    """优化数据库设置"""
    print("\n⚙️ 优化数据库设置...")
    
    with connection.cursor() as cursor:
        # 1. 内存优化
        memory_settings = [
            "ALTER SYSTEM SET shared_buffers = '512MB';",  # 增加共享缓冲区
            "ALTER SYSTEM SET effective_cache_size = '1GB';",  # 设置有效缓存大小
            "ALTER SYSTEM SET work_mem = '8MB';",  # 增加工作内存
            "ALTER SYSTEM SET maintenance_work_mem = '128MB';",  # 增加维护工作内存
        ]
        
        # 2. 连接优化
        connection_settings = [
            "ALTER SYSTEM SET max_connections = 200;",  # 增加最大连接数
            "ALTER SYSTEM SET checkpoint_completion_target = 0.9;",  # 优化检查点
            "ALTER SYSTEM SET checkpoint_timeout = '10min';",  # 增加检查点间隔
        ]
        
        # 3. 查询优化
        query_settings = [
            "ALTER SYSTEM SET random_page_cost = 1.1;",  # 优化随机页面成本
            "ALTER SYSTEM SET seq_page_cost = 1.0;",  # 设置顺序页面成本
            "ALTER SYSTEM SET cpu_tuple_cost = 0.01;",  # 设置CPU元组成本
            "ALTER SYSTEM SET cpu_index_tuple_cost = 0.005;",  # 设置CPU索引元组成本
        ]
        
        # 4. 日志优化
        logging_settings = [
            "ALTER SYSTEM SET log_min_duration_statement = 500;",  # 记录慢查询（500ms）
            "ALTER SYSTEM SET log_statement = 'mod';",  # 记录修改语句
            "ALTER SYSTEM SET log_connections = on;",  # 记录连接
            "ALTER SYSTEM SET log_disconnections = on;",  # 记录断开连接
        ]
        
        # 5. 自动清理优化
        autovacuum_settings = [
            "ALTER SYSTEM SET autovacuum = on;",  # 启用自动清理
            "ALTER SYSTEM SET autovacuum_naptime = '30s';",  # 自动清理间隔
            "ALTER SYSTEM SET autovacuum_vacuum_threshold = 25;",  # 清理阈值
            "ALTER SYSTEM SET autovacuum_analyze_threshold = 25;",  # 分析阈值
        ]
        
        # 执行所有设置
        all_settings = (memory_settings + connection_settings + 
                       query_settings + logging_settings + autovacuum_settings)
        
        for i, setting_sql in enumerate(all_settings, 1):
            try:
                print(f"  应用设置 {i}/{len(all_settings)}: {setting_sql.split('SET ')[1].split(' =')[0]}")
                cursor.execute(setting_sql)
                print(f"    ✅ 成功")
            except Exception as e:
                print(f"    ❌ 失败: {e}")
        
        # 重新加载配置
        try:
            cursor.execute("SELECT pg_reload_conf();")
            print("  🔄 配置已重新加载")
        except Exception as e:
            print(f"  ❌ 重新加载配置失败: {e}")

def create_database_views():
    """创建数据库视图以优化查询"""
    print("\n📊 创建数据库视图...")
    
    with connection.cursor() as cursor:
        # 1. 用户统计视图
        user_stats_view = """
        CREATE OR REPLACE VIEW user_statistics AS
        SELECT 
            u.id,
            u.username,
            u.email,
            u.date_joined,
            u.last_login,
            COALESCE(ub.balance, 0) as balance,
            COALESCE(payment_stats.total_deposits, 0) as total_deposits,
            COALESCE(payment_stats.total_withdrawals, 0) as total_withdrawals,
            COALESCE(betting_stats.total_bets, 0) as total_bets,
            COALESCE(betting_stats.total_wins, 0) as total_wins,
            COALESCE(betting_stats.win_rate, 0) as win_rate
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
                CASE 
                    WHEN COUNT(*) > 0 THEN 
                        (SUM(CASE WHEN status = 'won' THEN 1 ELSE 0 END)::float / COUNT(*)) * 100
                    ELSE 0 
                END as win_rate
            FROM betting_bet
            GROUP BY user_id
        ) betting_stats ON u.id = betting_stats.user_id;
        """
        
        # 2. 支付统计视图
        payment_stats_view = """
        CREATE OR REPLACE VIEW payment_statistics AS
        SELECT 
            DATE(created_at) as date,
            COUNT(*) as total_payments,
            SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successful_payments,
            SUM(CASE WHEN status = 'success' THEN amount ELSE 0 END) as total_amount,
            AVG(CASE WHEN status = 'success' THEN amount ELSE NULL END) as avg_amount,
            COUNT(DISTINCT user_id) as unique_users
        FROM payments_payment
        GROUP BY DATE(created_at)
        ORDER BY date DESC;
        """
        
        # 3. 投注统计视图
        betting_stats_view = """
        CREATE OR REPLACE VIEW betting_statistics AS
        SELECT 
            lottery_type,
            DATE(created_at) as date,
            COUNT(*) as total_bets,
            SUM(CASE WHEN status = 'won' THEN 1 ELSE 0 END) as winning_bets,
            SUM(bet_amount) as total_bet_amount,
            SUM(CASE WHEN status = 'won' THEN actual_win ELSE 0 END) as total_winnings,
            AVG(bet_amount) as avg_bet_amount
        FROM betting_bet
        GROUP BY lottery_type, DATE(created_at)
        ORDER BY date DESC, lottery_type;
        """
        
        views = [
            ("用户统计视图", user_stats_view),
            ("支付统计视图", payment_stats_view),
            ("投注统计视图", betting_stats_view),
        ]
        
        for view_name, view_sql in views:
            try:
                print(f"  创建{view_name}...")
                cursor.execute(view_sql)
                print(f"    ✅ 成功")
            except Exception as e:
                print(f"    ❌ 失败: {e}")

def analyze_query_performance():
    """分析查询性能"""
    print("\n📈 分析查询性能...")
    
    with connection.cursor() as cursor:
        # 1. 检查查询统计
        cursor.execute("""
            SELECT 
                query,
                calls,
                total_time,
                mean_time,
                stddev_time,
                rows,
                100.0 * shared_blks_hit / nullif(shared_blks_hit + shared_blks_read, 0) AS hit_percent
            FROM pg_stat_statements 
            WHERE calls > 10
            ORDER BY total_time DESC 
            LIMIT 10;
        """)
        
        print("  最耗时的查询:")
        for query in cursor.fetchall():
            print(f"    调用次数: {query[1]}, 总时间: {query[2]:.2f}ms, 平均时间: {query[3]:.2f}ms")
            print(f"    缓存命中率: {query[6]:.2f}%")
            print(f"    查询: {query[0][:100]}...")
            print()
        
        # 2. 检查索引使用情况
        cursor.execute("""
            SELECT 
                schemaname,
                tablename,
                indexname,
                idx_scan,
                idx_tup_read,
                idx_tup_fetch
            FROM pg_stat_user_indexes 
            WHERE idx_scan > 0
            ORDER BY idx_scan DESC 
            LIMIT 10;
        """)
        
        print("  最常用的索引:")
        for idx in cursor.fetchall():
            print(f"    {idx[1]}.{idx[2]}: 扫描次数 {idx[3]}, 读取元组 {idx[4]}")

def main():
    """主函数"""
    print("🚀 开始数据库性能优化...")
    
    try:
        # 1. 分析当前性能
        analyze_database_performance()
        
        # 2. 创建优化索引
        create_optimized_indexes()
        
        # 3. 优化数据库设置
        optimize_database_settings()
        
        # 4. 创建数据库视图
        create_database_views()
        
        # 5. 分析优化后的性能
        analyze_query_performance()
        
        print("\n✅ 数据库性能优化完成！")
        print("\n📊 优化总结:")
        print("  - 创建了针对性的数据库索引")
        print("  - 优化了数据库配置参数")
        print("  - 创建了统计视图以提升查询性能")
        print("  - 启用了查询性能监控")
        
    except Exception as e:
        print(f"\n❌ 优化过程中出现错误: {e}")
        return False
    
    return True

if __name__ == '__main__':
    main()
