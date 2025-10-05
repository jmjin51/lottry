#!/usr/bin/env python3
"""
数据库连接池优化配置
基于现有Django配置，实施连接池优化策略
"""

import os
import sys
import django
from django.conf import settings
from django.db import connections
from django.core.management import execute_from_command_line

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

def create_connection_pool_config():
    """创建连接池配置"""
    print("🔧 创建数据库连接池配置...")
    
    # 连接池配置
    connection_pool_config = """
# 数据库连接池优化配置
# 添加到 settings.py 中

# 数据库连接池配置
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'lottery_django',
        'USER': 'lottery_user',
        'PASSWORD': 'lottery_pass',
        'HOST': 'localhost',
        'PORT': '5432',
        
        # 连接池配置
        'CONN_MAX_AGE': 600,  # 连接最大存活时间（秒）
        'CONN_HEALTH_CHECKS': True,  # 连接健康检查
        'OPTIONS': {
            # 连接池参数
            'MAX_CONNS': 20,  # 最大连接数
            'MIN_CONNS': 5,   # 最小连接数
            'INITIAL_CONNS': 10,  # 初始连接数
            
            # 连接超时
            'connect_timeout': 10,  # 连接超时（秒）
            'command_timeout': 30,  # 命令超时（秒）
            
            # 连接池选项
            'application_name': 'lottery_django',
            'options': '-c default_transaction_isolation=read_committed',
        },
    },
    
    # 只读数据库（用于查询优化）
    'readonly': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'lottery_django',
        'USER': 'lottery_user',
        'PASSWORD': 'lottery_pass',
        'HOST': 'localhost',
        'PORT': '5432',
        'CONN_MAX_AGE': 300,
        'CONN_HEALTH_CHECKS': True,
        'OPTIONS': {
            'MAX_CONNS': 10,
            'MIN_CONNS': 3,
            'INITIAL_CONNS': 5,
            'connect_timeout': 10,
            'command_timeout': 30,
            'application_name': 'lottery_django_readonly',
            'options': '-c default_transaction_isolation=read_committed',
        },
    },
}

# 数据库路由配置
DATABASE_ROUTERS = ['lottery_django.db_router.DatabaseRouter']

# 连接池监控配置
DATABASE_POOL_MONITORING = {
    'ENABLED': True,
    'LOG_LEVEL': 'INFO',
    'METRICS_INTERVAL': 60,  # 指标收集间隔（秒）
    'ALERT_THRESHOLDS': {
        'MAX_CONNECTIONS': 0.8,  # 最大连接数告警阈值
        'AVG_RESPONSE_TIME': 1000,  # 平均响应时间告警阈值（毫秒）
        'ERROR_RATE': 0.05,  # 错误率告警阈值
    }
}
"""
    
    # 写入配置文件
    with open('lottery_django/database_pool_config.py', 'w', encoding='utf-8') as f:
        f.write(connection_pool_config)
    
    print("  ✅ 连接池配置文件已创建: lottery_django/database_pool_config.py")

def create_database_router():
    """创建数据库路由器"""
    print("🛣️ 创建数据库路由器...")
    
    router_code = '''
"""
数据库路由器
实现读写分离和数据库路由
"""

class DatabaseRouter:
    """数据库路由器"""
    
    # 只读操作
    read_operations = {
        'select', 'get', 'filter', 'exclude', 'order_by', 
        'distinct', 'values', 'values_list', 'count', 'exists',
        'aggregate', 'annotate', 'extra', 'raw'
    }
    
    # 写操作
    write_operations = {
        'create', 'update', 'delete', 'save', 'bulk_create',
        'bulk_update', 'bulk_delete', 'get_or_create', 'update_or_create'
    }
    
    def db_for_read(self, model, **hints):
        """选择读数据库"""
        # 对于查询操作，使用只读数据库
        if hints.get('read_only', False):
            return 'readonly'
        
        # 根据模型选择数据库
        if hasattr(model, '_meta') and model._meta.app_label in ['payments', 'betting']:
            return 'readonly'  # 支付和投注查询使用只读数据库
        
        return 'default'
    
    def db_for_write(self, model, **hints):
        """选择写数据库"""
        # 所有写操作都使用主数据库
        return 'default'
    
    def allow_relation(self, obj1, obj2, **hints):
        """允许关系操作"""
        # 允许同一数据库内的关系
        db_set = {'default', 'readonly'}
        return obj1._state.db in db_set and obj2._state.db in db_set
    
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """允许迁移操作"""
        # 迁移只在主数据库进行
        return db == 'default'
'''
    
    # 写入路由器文件
    with open('lottery_django/db_router.py', 'w', encoding='utf-8') as f:
        f.write(router_code)
    
    print("  ✅ 数据库路由器已创建: lottery_django/db_router.py")

def create_connection_monitor():
    """创建连接监控"""
    print("📊 创建连接监控...")
    
    monitor_code = '''
"""
数据库连接池监控
"""

import time
import logging
from django.db import connections
from django.conf import settings
from django.core.management.base import BaseCommand

logger = logging.getLogger('database_pool')

class ConnectionPoolMonitor:
    """连接池监控器"""
    
    def __init__(self):
        self.metrics = {
            'total_connections': 0,
            'active_connections': 0,
            'idle_connections': 0,
            'avg_response_time': 0,
            'error_count': 0,
            'last_check': time.time()
        }
    
    def collect_metrics(self):
        """收集连接池指标"""
        try:
            # 获取连接统计
            for alias in settings.DATABASES:
                connection = connections[alias]
                
                # 连接数统计
                if hasattr(connection, 'connection'):
                    self.metrics['total_connections'] += 1
                    if connection.connection:
                        self.metrics['active_connections'] += 1
                    else:
                        self.metrics['idle_connections'] += 1
            
            # 记录指标
            logger.info(f"连接池指标: {self.metrics}")
            
            # 检查告警阈值
            self.check_alerts()
            
        except Exception as e:
            logger.error(f"收集连接池指标失败: {e}")
            self.metrics['error_count'] += 1
    
    def check_alerts(self):
        """检查告警阈值"""
        pool_config = getattr(settings, 'DATABASE_POOL_MONITORING', {})
        thresholds = pool_config.get('ALERT_THRESHOLDS', {})
        
        # 检查最大连接数
        max_conns = thresholds.get('MAX_CONNECTIONS', 0.8)
        if self.metrics['active_connections'] / self.metrics['total_connections'] > max_conns:
            logger.warning(f"连接数告警: 活跃连接数 {self.metrics['active_connections']} 超过阈值")
        
        # 检查平均响应时间
        avg_time = thresholds.get('AVG_RESPONSE_TIME', 1000)
        if self.metrics['avg_response_time'] > avg_time:
            logger.warning(f"响应时间告警: 平均响应时间 {self.metrics['avg_response_time']}ms 超过阈值")
        
        # 检查错误率
        error_rate = thresholds.get('ERROR_RATE', 0.05)
        if self.metrics['error_count'] > 0:
            logger.warning(f"错误率告警: 错误次数 {self.metrics['error_count']}")

class Command(BaseCommand):
    """数据库连接池监控命令"""
    help = '监控数据库连接池状态'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--interval',
            type=int,
            default=60,
            help='监控间隔（秒）'
        )
    
    def handle(self, *args, **options):
        monitor = ConnectionPoolMonitor()
        interval = options['interval']
        
        self.stdout.write(f"开始监控数据库连接池，间隔: {interval}秒")
        
        try:
            while True:
                monitor.collect_metrics()
                time.sleep(interval)
        except KeyboardInterrupt:
            self.stdout.write("监控已停止")
'''
    
    # 写入监控文件
    with open('lottery_django/connection_monitor.py', 'w', encoding='utf-8') as f:
        f.write(monitor_code)
    
    print("  ✅ 连接监控已创建: lottery_django/connection_monitor.py")

def create_query_optimizer():
    """创建查询优化器"""
    print("⚡ 创建查询优化器...")
    
    optimizer_code = '''
"""
数据库查询优化器
"""

import time
import logging
from django.db import connection
from django.conf import settings
from django.core.management.base import BaseCommand

logger = logging.getLogger('query_optimizer')

class QueryOptimizer:
    """查询优化器"""
    
    def __init__(self):
        self.slow_queries = []
        self.query_stats = {}
    
    def analyze_slow_queries(self):
        """分析慢查询"""
        try:
            with connection.cursor() as cursor:
                # 获取慢查询统计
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
                    WHERE mean_time > 1000
                    ORDER BY mean_time DESC 
                    LIMIT 20;
                """)
                
                slow_queries = cursor.fetchall()
                
                for query in slow_queries:
                    query_info = {
                        'query': query[0],
                        'calls': query[1],
                        'total_time': query[2],
                        'mean_time': query[3],
                        'stddev_time': query[4],
                        'rows': query[5],
                        'hit_percent': query[6]
                    }
                    
                    self.slow_queries.append(query_info)
                    
                    # 记录慢查询
                    logger.warning(f"慢查询检测: {query_info['mean_time']:.2f}ms - {query_info['query'][:100]}...")
                
                return slow_queries
                
        except Exception as e:
            logger.error(f"分析慢查询失败: {e}")
            return []
    
    def suggest_optimizations(self):
        """建议优化方案"""
        suggestions = []
        
        for query_info in self.slow_queries:
            query = query_info['query']
            mean_time = query_info['mean_time']
            
            # 分析查询类型并给出建议
            if 'SELECT' in query.upper():
                if 'WHERE' in query.upper():
                    suggestions.append({
                        'type': 'index_suggestion',
                        'query': query,
                        'suggestion': '考虑为WHERE子句中的字段创建索引'
                    })
                
                if 'ORDER BY' in query.upper():
                    suggestions.append({
                        'type': 'order_by_optimization',
                        'query': query,
                        'suggestion': '考虑为ORDER BY字段创建索引'
                    })
                
                if 'GROUP BY' in query.upper():
                    suggestions.append({
                        'type': 'group_by_optimization',
                        'query': query,
                        'suggestion': '考虑为GROUP BY字段创建复合索引'
                    })
            
            # 缓存命中率低
            if query_info['hit_percent'] < 80:
                suggestions.append({
                    'type': 'cache_optimization',
                    'query': query,
                    'suggestion': '缓存命中率低，考虑增加shared_buffers或优化查询'
                })
        
        return suggestions
    
    def generate_index_suggestions(self):
        """生成索引建议"""
        suggestions = []
        
        for query_info in self.slow_queries:
            query = query_info['query']
            
            # 简单的索引建议逻辑
            if 'WHERE' in query.upper():
                # 提取WHERE条件中的字段
                where_start = query.upper().find('WHERE')
                where_end = query.upper().find('ORDER BY', where_start)
                if where_end == -1:
                    where_end = query.upper().find('GROUP BY', where_start)
                if where_end == -1:
                    where_end = len(query)
                
                where_clause = query[where_start:where_end]
                
                # 查找字段名
                import re
                fields = re.findall(r'\\b([a-zA-Z_][a-zA-Z0-9_]*)\\b', where_clause)
                
                for field in fields:
                    if field.upper() not in ['WHERE', 'AND', 'OR', 'IN', 'LIKE', 'BETWEEN']:
                        suggestions.append(f"CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_{field} ON table_name({field});")
        
        return suggestions

class Command(BaseCommand):
    """查询优化命令"""
    help = '分析并优化数据库查询'
    
    def handle(self, *args, **options):
        optimizer = QueryOptimizer()
        
        self.stdout.write("开始分析慢查询...")
        
        # 分析慢查询
        slow_queries = optimizer.analyze_slow_queries()
        
        if slow_queries:
            self.stdout.write(f"发现 {len(slow_queries)} 个慢查询")
            
            # 生成优化建议
            suggestions = optimizer.suggest_optimizations()
            
            if suggestions:
                self.stdout.write("\\n优化建议:")
                for i, suggestion in enumerate(suggestions, 1):
                    self.stdout.write(f"{i}. {suggestion['suggestion']}")
            
            # 生成索引建议
            index_suggestions = optimizer.generate_index_suggestions()
            
            if index_suggestions:
                self.stdout.write("\\n索引建议:")
                for suggestion in index_suggestions:
                    self.stdout.write(f"  {suggestion}")
        else:
            self.stdout.write("未发现慢查询")
'''
    
    # 写入优化器文件
    with open('lottery_django/query_optimizer.py', 'w', encoding='utf-8') as f:
        f.write(optimizer_code)
    
    print("  ✅ 查询优化器已创建: lottery_django/query_optimizer.py")

def update_settings():
    """更新Django设置"""
    print("⚙️ 更新Django设置...")
    
    # 读取现有设置
    settings_file = 'lottery_django/lottery_django/settings.py'
    
    # 添加连接池配置到设置文件
    additional_settings = '''

# 数据库连接池优化配置
DATABASE_POOL_CONFIG = {
    'ENABLED': True,
    'MAX_CONNECTIONS': 20,
    'MIN_CONNECTIONS': 5,
    'INITIAL_CONNECTIONS': 10,
    'CONNECTION_TIMEOUT': 10,
    'COMMAND_TIMEOUT': 30,
    'HEALTH_CHECK_INTERVAL': 60,
}

# 数据库路由配置
DATABASE_ROUTERS = ['lottery_django.db_router.DatabaseRouter']

# 查询优化配置
QUERY_OPTIMIZATION = {
    'ENABLED': True,
    'SLOW_QUERY_THRESHOLD': 1000,  # 慢查询阈值（毫秒）
    'LOG_SLOW_QUERIES': True,
    'AUTO_OPTIMIZE': False,  # 是否自动优化
    'CACHE_QUERY_PLANS': True,  # 缓存查询计划
}

# 数据库监控配置
DATABASE_MONITORING = {
    'ENABLED': True,
    'METRICS_INTERVAL': 60,
    'ALERT_THRESHOLDS': {
        'MAX_CONNECTIONS': 0.8,
        'AVG_RESPONSE_TIME': 1000,
        'ERROR_RATE': 0.05,
    }
}
'''
    
    # 检查设置文件是否已包含这些配置
    with open(settings_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if 'DATABASE_POOL_CONFIG' not in content:
        with open(settings_file, 'a', encoding='utf-8') as f:
            f.write(additional_settings)
        print("  ✅ Django设置已更新")
    else:
        print("  ℹ️ Django设置已包含连接池配置")

def main():
    """主函数"""
    print("🚀 开始数据库连接池优化...")
    
    try:
        # 1. 创建连接池配置
        create_connection_pool_config()
        
        # 2. 创建数据库路由器
        create_database_router()
        
        # 3. 创建连接监控
        create_connection_monitor()
        
        # 4. 创建查询优化器
        create_query_optimizer()
        
        # 5. 更新Django设置
        update_settings()
        
        print("\\n✅ 数据库连接池优化完成！")
        print("\\n📊 优化总结:")
        print("  - 创建了连接池配置")
        print("  - 实现了读写分离")
        print("  - 添加了连接监控")
        print("  - 创建了查询优化器")
        print("  - 更新了Django设置")
        
        print("\\n🔧 使用方法:")
        print("  1. 运行数据库优化脚本: python lottery_django/database_optimization.py")
        print("  2. 应用PostgreSQL设置: psql -d lottery_django -f lottery_django/optimized_postgresql_settings.sql")
        print("  3. 启动连接池监控: python manage.py connection_monitor")
        print("  4. 运行查询优化: python manage.py query_optimizer")
        
    except Exception as e:
        print(f"\\n❌ 优化过程中出现错误: {e}")
        return False
    
    return True

if __name__ == '__main__':
    main()
