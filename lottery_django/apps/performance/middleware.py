"""
性能中间件
"""
import logging
import time
import threading
from typing import Dict, Any
from django.utils.deprecation import MiddlewareMixin
from django.core.cache import cache
from django.db import connection
from django.conf import settings
from django.utils import timezone

from .monitors import performance_monitor, db_performance_monitor

logger = logging.getLogger('lottery_django.performance')


class PerformanceMiddleware(MiddlewareMixin):
    """性能中间件"""
    
    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.async_mode = False  # 设置为同步模式
        self.request_stats = {
            'total_requests': 0,
            'avg_response_time': 0,
            'slow_requests': 0,
            'error_requests': 0
        }
        self.slow_request_threshold = 1.0  # 慢请求阈值（秒）
        self._lock = threading.Lock()
        
        # 设置全局实例用于统计
        global performance_middleware
        performance_middleware = self
    
    def process_request(self, request):
        """处理请求开始"""
        request._performance_start_time = time.time()
        request._performance_db_queries_start = len(connection.queries)
        
        # 添加请求ID
        request._performance_request_id = self._generate_request_id()
        
        return None
    
    def process_response(self, request, response):
        """处理响应结束"""
        try:
            # 计算响应时间
            if hasattr(request, '_performance_start_time'):
                response_time = time.time() - request._performance_start_time
                
                # 计算数据库查询次数
                db_queries_count = len(connection.queries) - getattr(request, '_performance_db_queries_start', 0)
                
                # 更新统计
                self._update_request_stats(response_time, response.status_code)
                
                # 添加性能头部
                response['X-Response-Time'] = f"{response_time:.3f}s"
                response['X-Request-ID'] = getattr(request, '_performance_request_id', '')
                response['X-DB-Queries'] = str(db_queries_count)
                
                # 记录慢请求
                if response_time > self.slow_request_threshold:
                    logger.warning(f"慢请求检测: {request.path} - {response_time:.3f}s")
                
                # 记录数据库查询
                if db_queries_count > 0:
                    self._log_db_queries(request, db_queries_count, response_time)
            
            return response
            
        except Exception as e:
            logger.error(f"性能中间件处理响应失败: {e}")
            return response
    
    def process_exception(self, request, exception):
        """处理异常"""
        try:
            if hasattr(request, '_performance_start_time'):
                response_time = time.time() - request._performance_start_time
                self._update_request_stats(response_time, 500)
                
                logger.error(f"请求异常: {request.path} - {response_time:.3f}s - {str(exception)}")
            
            return None
            
        except Exception as e:
            logger.error(f"性能中间件处理异常失败: {e}")
            return None
    
    def _update_request_stats(self, response_time: float, status_code: int):
        """更新请求统计"""
        try:
            with self._lock:
                self.request_stats['total_requests'] += 1
                
                # 更新平均响应时间
                total = self.request_stats['total_requests']
                current_avg = self.request_stats['avg_response_time']
                self.request_stats['avg_response_time'] = (
                    (current_avg * (total - 1) + response_time) / total
                )
                
                # 更新慢请求计数
                if response_time > self.slow_request_threshold:
                    self.request_stats['slow_requests'] += 1
                
                # 更新错误请求计数
                if status_code >= 400:
                    self.request_stats['error_requests'] += 1
                
        except Exception as e:
            logger.error(f"更新请求统计失败: {e}")
    
    def _log_db_queries(self, request, query_count: int, response_time: float):
        """记录数据库查询"""
        try:
            # 记录查询统计
            query_log = {
                'timestamp': timezone.now().isoformat(),
                'path': request.path,
                'method': request.method,
                'query_count': query_count,
                'response_time': response_time,
                'queries': connection.queries[-query_count:] if query_count > 0 else []
            }
            
            # 存储到缓存
            cache_key = f"db_queries_{request._performance_request_id}"
            cache.set(cache_key, query_log, 300)  # 5分钟过期
            
        except Exception as e:
            logger.error(f"记录数据库查询失败: {e}")
    
    def _generate_request_id(self) -> str:
        """生成请求ID"""
        import uuid
        return str(uuid.uuid4())
    
    def get_request_stats(self) -> Dict[str, Any]:
        """获取请求统计信息"""
        with self._lock:
            return self.request_stats.copy()


class DatabaseQueryLoggingMiddleware(MiddlewareMixin):
    """数据库查询日志中间件"""
    
    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.async_mode = False  # 设置为同步模式
        self.slow_query_threshold = 0.5  # 慢查询阈值（秒）
        
        # 设置全局实例用于统计
        global db_query_logging_middleware
        db_query_logging_middleware = self
    
    def process_request(self, request):
        """处理请求开始"""
        request._db_queries_start = len(connection.queries)
        request._db_queries_start_time = time.time()
        return None
    
    def process_response(self, request, response):
        """处理响应结束"""
        try:
            if hasattr(request, '_db_queries_start'):
                query_count = len(connection.queries) - request._db_queries_start
                total_time = time.time() - request._db_queries_start_time
                
                if query_count > 0:
                    avg_query_time = total_time / query_count
                    
                    # 记录慢查询
                    if avg_query_time > self.slow_query_threshold:
                        logger.warning(f"慢查询检测: {request.path} - "
                                     f"{query_count} queries, "
                                     f"avg time: {avg_query_time:.3f}s")
                    
                    # 记录查询详情
                    self._log_query_details(request, query_count, total_time)
            
            return response
            
        except Exception as e:
            logger.error(f"数据库查询日志中间件失败: {e}")
            return response
    
    def _log_query_details(self, request, query_count: int, total_time: float):
        """记录查询详情"""
        try:
            # 获取查询详情
            queries = connection.queries[-query_count:] if query_count > 0 else []
            
            query_details = {
                'timestamp': timezone.now().isoformat(),
                'path': request.path,
                'method': request.method,
                'query_count': query_count,
                'total_time': total_time,
                'avg_time': total_time / query_count if query_count > 0 else 0,
                'queries': [
                    {
                        'sql': query['sql'],
                        'time': float(query['time'])
                    }
                    for query in queries
                ]
            }
            
            # 存储到缓存
            cache_key = f"query_details_{request._performance_request_id}"
            cache.set(cache_key, query_details, 300)  # 5分钟过期
            
        except Exception as e:
            logger.error(f"记录查询详情失败: {e}")


class CachePerformanceMiddleware(MiddlewareMixin):
    """缓存性能中间件"""
    
    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.async_mode = False  # 设置为同步模式
        self.cache_stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0
        }
        self._lock = threading.Lock()
        
        # 设置全局实例用于统计
        global cache_performance_middleware
        cache_performance_middleware = self
    
    def process_request(self, request):
        """处理请求开始"""
        request._cache_operations_start = {
            'hits': self.cache_stats['hits'],
            'misses': self.cache_stats['misses'],
            'sets': self.cache_stats['sets'],
            'deletes': self.cache_stats['deletes']
        }
        return None
    
    def process_response(self, request, response):
        """处理响应结束"""
        try:
            if hasattr(request, '_cache_operations_start'):
                # 计算本次请求的缓存操作
                cache_ops = {
                    'hits': self.cache_stats['hits'] - request._cache_operations_start['hits'],
                    'misses': self.cache_stats['misses'] - request._cache_operations_start['misses'],
                    'sets': self.cache_stats['sets'] - request._cache_operations_start['sets'],
                    'deletes': self.cache_stats['deletes'] - request._cache_operations_start['deletes']
                }
                
                # 添加缓存性能头部
                response['X-Cache-Hits'] = str(cache_ops['hits'])
                response['X-Cache-Misses'] = str(cache_ops['misses'])
                response['X-Cache-Sets'] = str(cache_ops['sets'])
                response['X-Cache-Deletes'] = str(cache_ops['deletes'])
                
                # 计算命中率
                total_ops = cache_ops['hits'] + cache_ops['misses']
                if total_ops > 0:
                    hit_rate = (cache_ops['hits'] / total_ops) * 100
                    response['X-Cache-Hit-Rate'] = f"{hit_rate:.1f}%"
            
            return response
            
        except Exception as e:
            logger.error(f"缓存性能中间件失败: {e}")
            return response
    
    def log_cache_hit(self):
        """记录缓存命中"""
        with self._lock:
            self.cache_stats['hits'] += 1
    
    def log_cache_miss(self):
        """记录缓存未命中"""
        with self._lock:
            self.cache_stats['misses'] += 1
    
    def log_cache_set(self):
        """记录缓存设置"""
        with self._lock:
            self.cache_stats['sets'] += 1
    
    def log_cache_delete(self):
        """记录缓存删除"""
        with self._lock:
            self.cache_stats['deletes'] += 1
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        with self._lock:
            stats = self.cache_stats.copy()
            total_ops = stats['hits'] + stats['misses']
            stats['hit_rate'] = (stats['hits'] / total_ops * 100) if total_ops > 0 else 0
            return stats


class MemoryUsageMiddleware(MiddlewareMixin):
    """内存使用监控中间件"""
    
    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.async_mode = False  # 设置为同步模式
        self.memory_threshold = 100 * 1024 * 1024  # 100MB阈值
        self._lock = threading.Lock()
        
        # 设置全局实例用于统计
        global memory_usage_middleware
        memory_usage_middleware = self
    
    def process_request(self, request):
        """处理请求开始"""
        try:
            try:
                import psutil
                process = psutil.Process()
                request._memory_start = process.memory_info().rss
            except ImportError:
                request._memory_start = 0
        except Exception as e:
            logger.error(f"获取内存使用失败: {e}")
            request._memory_start = 0
        return None
    
    def process_response(self, request, response):
        """处理响应结束"""
        try:
            if hasattr(request, '_memory_start') and request._memory_start > 0:
                try:
                    import psutil
                    process = psutil.Process()
                    memory_end = process.memory_info().rss
                    memory_diff = memory_end - request._memory_start
                except ImportError:
                    memory_end = request._memory_start
                    memory_diff = 0
                
                # 添加内存使用头部
                response['X-Memory-Usage'] = f"{memory_end / 1024 / 1024:.1f}MB"
                response['X-Memory-Diff'] = f"{memory_diff / 1024 / 1024:.1f}MB"
                
                # 检查内存泄漏
                if memory_diff > self.memory_threshold:
                    logger.warning(f"内存使用异常: {request.path} - "
                                 f"增加 {memory_diff / 1024 / 1024:.1f}MB")
            
            return response
            
        except Exception as e:
            logger.error(f"内存使用监控中间件失败: {e}")
            return response


# 全局中间件实例（这些实例仅用于获取统计信息，不用于实际中间件处理）
performance_middleware = None
db_query_logging_middleware = None
cache_performance_middleware = None
memory_usage_middleware = None


def get_middleware_stats():
    """获取中间件统计信息"""
    stats = {}
    
    if performance_middleware:
        stats['performance'] = performance_middleware.get_request_stats()
    
    if cache_performance_middleware:
        stats['cache'] = cache_performance_middleware.get_cache_stats()
    
    return stats
