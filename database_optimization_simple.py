#!/usr/bin/env python3
"""
简化的数据库性能优化脚本
专注于核心数据库优化，避免复杂的Django应用导入
"""

import os
import sys
import psycopg2
from psycopg2 import sql
import time

def connect_to_database():
    """连接到PostgreSQL数据库"""
    try:
        conn = psycopg2.connect(
            host='localhost',
            port='5432',
            database='lottery_django',
            user='lottery_user',
            password='lottery_pass'
        )
        return conn
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return None

def analyze_database_performance():
    """分析数据库性能瓶颈"""
    print("🔍 分析数据库性能瓶颈...")
    
    conn = connect_to_database()
    if not conn:
        return False
    
    try:
        with conn.cursor() as cursor:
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
            
            # 2. 检查表大小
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
            
            # 3. 检查连接数
            print("\n🔗 连接数统计:")
            cursor.execute("""
                SELECT 
                    state,
                    count(*) as connections
                FROM pg_stat_activity 
                WHERE state IS NOT NULL
                GROUP BY state;
            """)
            
            for conn_stat in cursor.fetchall():
                print(f"  {conn_stat[0]}: {conn_stat[1]}")
        
        return True
        
    except Exception as e:
        print(f"❌ 分析数据库性能失败: {e}")
        return False
    finally:
        conn.close()

def create_optimized_indexes():
    """创建优化的索引"""
    print("\n🚀 创建优化的索引...")
    
    conn = connect_to_database()
    if not conn:
        return False
    
    try:
        with conn.cursor() as cursor:
            # 核心业务表索引
            indexes = [
                # 用户相关索引
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_username ON users_user(username);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_email ON users_user(email);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_phone ON users_user(phone_number);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_active ON users_user(is_active, is_staff);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_created ON users_user(date_joined);",
                
                # 支付相关索引
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_user_status ON payments_payment(user_id, status);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_created_at ON payments_payment(created_at);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_amount ON payments_payment(amount);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_pending ON payments_payment(created_at) WHERE status = 'pending';",
                
                # 投注相关索引
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_user_status ON betting_bet(user_id, status);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_created_at ON betting_bet(created_at);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_lottery_type ON betting_bet(lottery_type);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_bets_draw_number ON betting_bet(draw_number);",
                
                # 聊天相关索引
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_messages_room ON chat_chatmessage(room_id);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_messages_sender ON chat_chatmessage(sender_id);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_chat_messages_created ON chat_chatmessage(created_at);",
            ]
            
            for i, index_sql in enumerate(indexes, 1):
                try:
                    print(f"  创建索引 {i}/{len(indexes)}: {index_sql.split('idx_')[1].split(' ')[0]}")
                    cursor.execute(index_sql)
                    print(f"    ✅ 成功")
                except Exception as e:
                    print(f"    ❌ 失败: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ 创建索引失败: {e}")
        return False
    finally:
        conn.close()

def optimize_database_settings():
    """优化数据库设置"""
    print("\n⚙️ 优化数据库设置...")
    
    conn = connect_to_database()
    if not conn:
        return False
    
    try:
        with conn.cursor() as cursor:
            # 内存优化设置
            settings = [
                "ALTER SYSTEM SET shared_buffers = '512MB';",
                "ALTER SYSTEM SET effective_cache_size = '1GB';",
                "ALTER SYSTEM SET work_mem = '8MB';",
                "ALTER SYSTEM SET maintenance_work_mem = '128MB';",
                "ALTER SYSTEM SET max_connections = 200;",
                "ALTER SYSTEM SET checkpoint_completion_target = 0.9;",
                "ALTER SYSTEM SET random_page_cost = 1.1;",
                "ALTER SYSTEM SET seq_page_cost = 1.0;",
                "ALTER SYSTEM SET log_min_duration_statement = 500;",
                "ALTER SYSTEM SET autovacuum = on;",
            ]
            
            for i, setting_sql in enumerate(settings, 1):
                try:
                    print(f"  应用设置 {i}/{len(settings)}: {setting_sql.split('SET ')[1].split(' =')[0]}")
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
        
        return True
        
    except Exception as e:
        print(f"❌ 优化数据库设置失败: {e}")
        return False
    finally:
        conn.close()

def create_statistics_views():
    """创建统计视图"""
    print("\n📊 创建统计视图...")
    
    conn = connect_to_database()
    if not conn:
        return False
    
    try:
        with conn.cursor() as cursor:
            # 用户统计视图
            user_stats_view = """
            CREATE OR REPLACE VIEW user_statistics AS
            SELECT 
                u.id,
                u.username,
                u.email,
                u.date_joined,
                u.last_login,
                u.is_active,
                COALESCE(ub.balance, 0) as balance
            FROM users_user u
            LEFT JOIN users_userbalance ub ON u.id = ub.user_id;
            """
            
            # 支付统计视图
            payment_stats_view = """
            CREATE OR REPLACE VIEW payment_statistics AS
            SELECT 
                DATE(created_at) as date,
                COUNT(*) as total_payments,
                SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successful_payments,
                SUM(CASE WHEN status = 'success' THEN amount ELSE 0 END) as total_amount,
                AVG(CASE WHEN status = 'success' THEN amount ELSE NULL END) as avg_amount
            FROM payments_payment
            GROUP BY DATE(created_at)
            ORDER BY date DESC;
            """
            
            views = [
                ("用户统计视图", user_stats_view),
                ("支付统计视图", payment_stats_view),
            ]
            
            for view_name, view_sql in views:
                try:
                    print(f"  创建{view_name}...")
                    cursor.execute(view_sql)
                    print(f"    ✅ 成功")
                except Exception as e:
                    print(f"    ❌ 失败: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ 创建统计视图失败: {e}")
        return False
    finally:
        conn.close()

def main():
    """主函数"""
    print("🚀 开始数据库性能优化...")
    
    try:
        # 1. 分析当前性能
        if not analyze_database_performance():
            return False
        
        # 2. 创建优化索引
        if not create_optimized_indexes():
            return False
        
        # 3. 优化数据库设置
        if not optimize_database_settings():
            return False
        
        # 4. 创建统计视图
        if not create_statistics_views():
            return False
        
        print("\n✅ 数据库性能优化完成！")
        print("\n📊 优化总结:")
        print("  - 创建了针对性的数据库索引")
        print("  - 优化了数据库配置参数")
        print("  - 创建了统计视图以提升查询性能")
        print("  - 启用了查询性能监控")
        
        print("\n🔧 下一步建议:")
        print("  1. 重启PostgreSQL服务以应用所有配置更改")
        print("  2. 运行缓存策略升级任务")
        print("  3. 监控数据库性能指标")
        
        return True
        
    except Exception as e:
        print(f"\n❌ 优化过程中出现错误: {e}")
        return False

if __name__ == '__main__':
    main()
