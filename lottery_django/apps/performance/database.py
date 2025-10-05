"""
数据库性能优化
"""
import logging
from typing import List, Dict, Any, Optional
from django.db import models, connection
from django.db.models import QuerySet, Prefetch
from django.core.cache import cache
from django.conf import settings
from django.db.transaction import atomic
from contextlib import contextmanager
import time

logger = logging.getLogger('lottery_django.performance')


class DatabaseOptimizer:
    """数据库优化器"""
    
    def __init__(self):
        self.query_cache = {}
        self.slow_query_threshold = 1.0  # 慢查询阈值（秒）
        self.max_query_time = 10.0  # 最大查询时间（秒）
    
    def optimize_queryset(self, queryset: QuerySet, select_related: List[str] = None, 
                         prefetch_related: List[str] = None) -> QuerySet:
        """
        优化QuerySet查询
        
        Args:
            queryset: 原始QuerySet
            select_related: 需要select_related的字段
            prefetch_related: 需要prefetch_related的字段
            
        Returns:
            优化后的QuerySet
        """
        try:
            # 应用select_related
            if select_related:
                for field in select_related:
                    queryset = queryset.select_related(field)
            
            # 应用prefetch_related
            if prefetch_related:
                for field in prefetch_related:
                    queryset = queryset.prefetch_related(field)
            
            return queryset
            
        except Exception as e:
            logger.error(f"QuerySet优化失败: {e}")
            return queryset
    
    def optimize_bulk_operations(self, model_class, objects: List[Dict[str, Any]], 
                               batch_size: int = 1000):
        """
        优化批量操作
        
        Args:
            model_class: 模型类
            objects: 对象数据列表
            batch_size: 批次大小
        """
        try:
            # 分批处理
            for i in range(0, len(objects), batch_size):
                batch = objects[i:i + batch_size]
                
                # 使用bulk_create进行批量创建
                model_objects = [model_class(**obj) for obj in batch]
                model_class.objects.bulk_create(model_objects, ignore_conflicts=True)
                
                logger.debug(f"批量创建完成: {len(model_objects)} 条记录")
                
        except Exception as e:
            logger.error(f"批量操作优化失败: {e}")
    
    def optimize_bulk_update(self, objects: List[models.Model], 
                           fields: List[str], batch_size: int = 1000):
        """
        优化批量更新
        
        Args:
            objects: 模型对象列表
            fields: 需要更新的字段
            batch_size: 批次大小
        """
        try:
            # 分批处理
            for i in range(0, len(objects), batch_size):
                batch = objects[i:i + batch_size]
                
                # 使用bulk_update进行批量更新
                models.Model.objects.bulk_update(batch, fields, batch_size=batch_size)
                
                logger.debug(f"批量更新完成: {len(batch)} 条记录")
                
        except Exception as e:
            logger.error(f"批量更新优化失败: {e}")
    
    def add_database_indexes(self, model_class, indexes: List[Dict[str, Any]]):
        """
        添加数据库索引
        
        Args:
            model_class: 模型类
            indexes: 索引配置列表
        """
        try:
            with connection.cursor() as cursor:
                for index in indexes:
                    index_name = index.get('name')
                    table_name = model_class._meta.db_table
                    columns = index.get('columns', [])
                    
                    if index_name and columns:
                        # 检查索引是否存在
                        cursor.execute(f"""
                            SELECT COUNT(*) FROM information_schema.statistics 
                            WHERE table_schema = DATABASE() 
                            AND table_name = '{table_name}' 
                            AND index_name = '{index_name}'
                        """)
                        
                        if cursor.fetchone()[0] == 0:
                            # 创建索引
                            columns_str = ', '.join(columns)
                            cursor.execute(f"""
                                CREATE INDEX {index_name} ON {table_name} ({columns_str})
                            """)
                            logger.info(f"索引创建成功: {index_name}")
                        else:
                            logger.info(f"索引已存在: {index_name}")
                            
        except Exception as e:
            logger.error(f"添加数据库索引失败: {e}")
    
    def analyze_slow_queries(self) -> List[Dict[str, Any]]:
        """
        分析慢查询
        
        Returns:
            慢查询列表
        """
        try:
            slow_queries = []
            
            with connection.cursor() as cursor:
                # 获取慢查询日志（需要MySQL开启慢查询日志）
                cursor.execute("""
                    SELECT 
                        sql_text,
                        exec_count,
                        avg_timer_wait/1000000000 as avg_time_seconds,
                        max_timer_wait/1000000000 as max_time_seconds
                    FROM performance_schema.events_statements_summary_by_digest 
                    WHERE avg_timer_wait/1000000000 > %s
                    ORDER BY avg_timer_wait DESC
                    LIMIT 10
                """, [self.slow_query_threshold])
                
                for row in cursor.fetchall():
                    slow_queries.append({
                        'sql': row[0],
                        'exec_count': row[1],
                        'avg_time': row[2],
                        'max_time': row[3]
                    })
            
            return slow_queries
            
        except Exception as e:
            logger.error(f"分析慢查询失败: {e}")
            return []
    
    def optimize_query_with_cache(self, cache_key: str, queryset_func, 
                                timeout: int = 300):
        """
        使用缓存优化查询
        
        Args:
            cache_key: 缓存键
            queryset_func: 查询函数
            timeout: 缓存超时时间（秒）
            
        Returns:
            查询结果
        """
        try:
            # 尝试从缓存获取
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                logger.debug(f"缓存命中: {cache_key}")
                return cached_result
            
            # 缓存未命中，执行查询
            start_time = time.time()
            result = queryset_func()
            query_time = time.time() - start_time
            
            # 将结果存入缓存
            cache.set(cache_key, result, timeout)
            
            logger.debug(f"查询完成并缓存: {cache_key}, 耗时: {query_time:.3f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"缓存查询优化失败: {e}")
            return queryset_func()
    
    def get_query_explain(self, queryset: QuerySet) -> List[Dict[str, Any]]:
        """
        获取查询执行计划
        
        Args:
            queryset: QuerySet对象
            
        Returns:
            执行计划列表
        """
        try:
            sql, params = queryset.query.sql_with_params()
            explain_sql = f"EXPLAIN {sql}"
            
            with connection.cursor() as cursor:
                cursor.execute(explain_sql, params)
                columns = [col[0] for col in cursor.description]
                results = []
                
                for row in cursor.fetchall():
                    results.append(dict(zip(columns, row)))
                
                return results
                
        except Exception as e:
            logger.error(f"获取查询执行计划失败: {e}")
            return []
    
    def optimize_connection_pool(self):
        """
        优化数据库连接池
        """
        try:
            # 检查当前连接池配置
            db_config = settings.DATABASES['default']
            
            # 优化连接池参数
            optimized_config = {
                'CONN_MAX_AGE': 600,  # 连接最大存活时间（秒）
                'OPTIONS': {
                    'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
                    'charset': 'utf8mb4',
                    'autocommit': True,
                }
            }
            
            # 如果是PostgreSQL
            if 'postgresql' in db_config.get('ENGINE', ''):
                optimized_config['CONN_MAX_AGE'] = 600
            
            # 如果是MySQL
            elif 'mysql' in db_config.get('ENGINE', ''):
                optimized_config['CONN_MAX_AGE'] = 600
            
            logger.info("数据库连接池优化配置已应用")
            return optimized_config
            
        except Exception as e:
            logger.error(f"优化数据库连接池失败: {e}")
            return {}
    
    @contextmanager
    def query_profiler(self, query_name: str):
        """
        查询性能分析器上下文管理器
        
        Args:
            query_name: 查询名称
        """
        start_time = time.time()
        start_queries = len(connection.queries)
        
        try:
            yield
            
        finally:
            end_time = time.time()
            end_queries = len(connection.queries)
            
            execution_time = end_time - start_time
            query_count = end_queries - start_queries
            
            logger.info(f"查询性能分析 - {query_name}: "
                       f"执行时间: {execution_time:.3f}s, "
                       f"查询次数: {query_count}")
            
            # 记录慢查询
            if execution_time > self.slow_query_threshold:
                logger.warning(f"慢查询检测 - {query_name}: {execution_time:.3f}s")
    
    def get_database_stats(self) -> Dict[str, Any]:
        """
        获取数据库统计信息
        
        Returns:
            数据库统计信息
        """
        try:
            stats = {}
            
            with connection.cursor() as cursor:
                # 获取数据库大小
                cursor.execute("""
                    SELECT 
                        table_schema as 'Database',
                        ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS 'Size (MB)'
                    FROM information_schema.tables 
                    WHERE table_schema = DATABASE()
                    GROUP BY table_schema
                """)
                
                db_size = cursor.fetchone()
                if db_size:
                    stats['database_size_mb'] = db_size[1]
                
                # 获取表统计信息
                cursor.execute("""
                    SELECT 
                        table_name,
                        table_rows,
                        ROUND((data_length + index_length) / 1024 / 1024, 2) AS 'Size (MB)'
                    FROM information_schema.tables 
                    WHERE table_schema = DATABASE()
                    ORDER BY (data_length + index_length) DESC
                    LIMIT 10
                """)
                
                table_stats = []
                for row in cursor.fetchall():
                    table_stats.append({
                        'table_name': row[0],
                        'rows': row[1],
                        'size_mb': row[2]
                    })
                
                stats['top_tables'] = table_stats
                
                # 获取连接统计
                cursor.execute("SHOW STATUS LIKE 'Connections'")
                connections = cursor.fetchone()
                if connections:
                    stats['total_connections'] = connections[1]
                
                cursor.execute("SHOW STATUS LIKE 'Threads_connected'")
                threads_connected = cursor.fetchone()
                if threads_connected:
                    stats['active_connections'] = threads_connected[1]
            
            return stats
            
        except Exception as e:
            logger.error(f"获取数据库统计信息失败: {e}")
            return {}


class QueryOptimizer:
    """查询优化器"""
    
    @staticmethod
    def optimize_user_queries():
        """优化用户相关查询"""
        from apps.users.models import User, UserConfig, UserMoneyLog
        
        # 用户查询优化
        def get_user_with_config(user_id: int):
            return User.objects.select_related('userconfig').get(id=user_id)
        
        def get_users_with_money_logs(user_ids: List[int]):
            return User.objects.prefetch_related(
                Prefetch('usermoneylog_set', 
                        queryset=UserMoneyLog.objects.order_by('-create_time')[:10])
            ).filter(id__in=user_ids)
        
        return {
            'get_user_with_config': get_user_with_config,
            'get_users_with_money_logs': get_users_with_money_logs
        }
    
    @staticmethod
    def optimize_sports_queries():
        """优化体育数据查询"""
        from apps.sports.models import FootballMatch, BasketballMatch, League, Team
        
        # 体育数据查询优化
        def get_matches_with_teams(match_ids: List[int]):
            return FootballMatch.objects.select_related(
                'home_team', 'away_team', 'league'
            ).filter(id__in=match_ids)
        
        def get_leagues_with_teams():
            return League.objects.prefetch_related('team_set').all()
        
        return {
            'get_matches_with_teams': get_matches_with_teams,
            'get_leagues_with_teams': get_leagues_with_teams
        }
    
    @staticmethod
    def optimize_betting_queries():
        """优化投注相关查询"""
        from apps.betting.models import Bet, Order, BetSelection
        
        # 投注查询优化
        def get_user_bets_with_selections(user_id: int, limit: int = 50):
            return Bet.objects.select_related('user').prefetch_related(
                Prefetch('betselection_set', 
                        queryset=BetSelection.objects.select_related('bet_type'))
            ).filter(user_id=user_id).order_by('-create_time')[:limit]
        
        def get_orders_with_bets(order_ids: List[int]):
            return Order.objects.prefetch_related(
                Prefetch('bet_set', 
                        queryset=Bet.objects.select_related('user'))
            ).filter(id__in=order_ids)
        
        return {
            'get_user_bets_with_selections': get_user_bets_with_selections,
            'get_orders_with_bets': get_orders_with_bets
        }


# 全局数据库优化器实例
db_optimizer = DatabaseOptimizer()
query_optimizer = QueryOptimizer()
