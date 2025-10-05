#!/usr/bin/env python3
"""
应用PostgreSQL优化配置 - 修复版本
"""

import psycopg2
import sys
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
        # 设置自动提交模式，避免事务块问题
        conn.autocommit = True
        return conn
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return None

def apply_optimization_settings():
    """应用优化设置"""
    print("🚀 开始应用PostgreSQL优化配置...")
    
    conn = connect_to_database()
    if not conn:
        return False
    
    try:
        with conn.cursor() as cursor:
            # 1. 内存配置优化
            print("\n📊 应用内存配置优化...")
            memory_settings = [
                "ALTER SYSTEM SET shared_buffers = '512MB';",
                "ALTER SYSTEM SET effective_cache_size = '1GB';",
                "ALTER SYSTEM SET work_mem = '8MB';",
                "ALTER SYSTEM SET maintenance_work_mem = '128MB';",
            ]
            
            for setting in memory_settings:
                try:
                    cursor.execute(setting)
                    print(f"  ✅ {setting.split('SET ')[1].split(' =')[0]}")
                except Exception as e:
                    print(f"  ❌ {setting.split('SET ')[1].split(' =')[0]}: {e}")
            
            # 2. 连接和并发配置
            print("\n🔗 应用连接和并发配置...")
            connection_settings = [
                "ALTER SYSTEM SET max_connections = 200;",
                "ALTER SYSTEM SET checkpoint_completion_target = 0.9;",
                "ALTER SYSTEM SET max_parallel_workers_per_gather = 4;",
                "ALTER SYSTEM SET max_parallel_workers = 8;",
            ]
            
            for setting in connection_settings:
                try:
                    cursor.execute(setting)
                    print(f"  ✅ {setting.split('SET ')[1].split(' =')[0]}")
                except Exception as e:
                    print(f"  ❌ {setting.split('SET ')[1].split(' =')[0]}: {e}")
            
            # 3. 查询优化配置
            print("\n⚡ 应用查询优化配置...")
            query_settings = [
                "ALTER SYSTEM SET random_page_cost = 1.1;",
                "ALTER SYSTEM SET seq_page_cost = 1.0;",
                "ALTER SYSTEM SET cpu_tuple_cost = 0.01;",
                "ALTER SYSTEM SET cpu_index_tuple_cost = 0.005;",
                "ALTER SYSTEM SET cpu_operator_cost = 0.0025;",
            ]
            
            for setting in query_settings:
                try:
                    cursor.execute(setting)
                    print(f"  ✅ {setting.split('SET ')[1].split(' =')[0]}")
                except Exception as e:
                    print(f"  ❌ {setting.split('SET ')[1].split(' =')[0]}: {e}")
            
            # 4. 日志和监控配置
            print("\n📝 应用日志和监控配置...")
            logging_settings = [
                "ALTER SYSTEM SET log_min_duration_statement = 500;",
                "ALTER SYSTEM SET log_connections = on;",
                "ALTER SYSTEM SET log_disconnections = on;",
                "ALTER SYSTEM SET log_lock_waits = on;",
            ]
            
            for setting in logging_settings:
                try:
                    cursor.execute(setting)
                    print(f"  ✅ {setting.split('SET ')[1].split(' =')[0]}")
                except Exception as e:
                    print(f"  ❌ {setting.split('SET ')[1].split(' =')[0]}: {e}")
            
            # 5. 自动清理优化
            print("\n🧹 应用自动清理优化...")
            autovacuum_settings = [
                "ALTER SYSTEM SET autovacuum = on;",
                "ALTER SYSTEM SET autovacuum_max_workers = 3;",
                "ALTER SYSTEM SET autovacuum_vacuum_scale_factor = 0.1;",
                "ALTER SYSTEM SET autovacuum_analyze_scale_factor = 0.05;",
                "ALTER SYSTEM SET autovacuum_vacuum_cost_delay = 20;",
            ]
            
            for setting in autovacuum_settings:
                try:
                    cursor.execute(setting)
                    print(f"  ✅ {setting.split('SET ')[1].split(' =')[0]}")
                except Exception as e:
                    print(f"  ❌ {setting.split('SET ')[1].split(' =')[0]}: {e}")
            
            # 6. 重新加载配置
            print("\n🔄 重新加载配置...")
            try:
                cursor.execute("SELECT pg_reload_conf();")
                print("  ✅ 配置已重新加载")
            except Exception as e:
                print(f"  ❌ 重新加载配置失败: {e}")
            
            # 7. 显示当前配置
            print("\n📊 当前优化配置:")
            cursor.execute("""
                SELECT name, setting, unit, context 
                FROM pg_settings 
                WHERE name IN (
                    'shared_buffers', 'effective_cache_size', 'work_mem', 
                    'maintenance_work_mem', 'max_connections', 'checkpoint_completion_target',
                    'log_min_duration_statement', 'autovacuum', 'random_page_cost'
                )
                ORDER BY name;
            """)
            
            for row in cursor.fetchall():
                print(f"  {row[0]}: {row[1]} {row[2] or ''}")
        
        return True
        
    except Exception as e:
        print(f"❌ 应用优化配置失败: {e}")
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
            
            success_count = 0
            for i, index_sql in enumerate(indexes, 1):
                try:
                    index_name = index_sql.split('idx_')[1].split(' ')[0]
                    print(f"  创建索引 {i}/{len(indexes)}: {index_name}")
                    cursor.execute(index_sql)
                    print(f"    ✅ 成功")
                    success_count += 1
                except Exception as e:
                    print(f"    ❌ 失败: {e}")
            
            print(f"\n📊 索引创建统计: {success_count}/{len(indexes)} 成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 创建索引失败: {e}")
        return False
    finally:
        conn.close()

def main():
    """主函数"""
    print("🚀 开始应用PostgreSQL优化配置...")
    
    try:
        # 1. 应用优化设置
        if not apply_optimization_settings():
            return False
        
        # 2. 创建优化索引
        if not create_optimized_indexes():
            return False
        
        print("\n✅ PostgreSQL优化配置应用完成！")
        print("\n📊 优化总结:")
        print("  - 内存配置已优化")
        print("  - 连接和并发配置已调整")
        print("  - 查询优化参数已设置")
        print("  - 日志和监控已启用")
        print("  - 自动清理已优化")
        print("  - 核心业务索引已创建")
        
        print("\n🔧 重要提醒:")
        print("  1. 某些配置更改需要重启PostgreSQL服务才能完全生效")
        print("  2. 建议监控数据库性能指标以验证优化效果")
        print("  3. 可以根据实际使用情况进一步调整参数")
        
        return True
        
    except Exception as e:
        print(f"\n❌ 优化过程中出现错误: {e}")
        return False

if __name__ == '__main__':
    main()
