"""
应用监控模块
提供应用状态监控和健康检查功能
"""
import time
import psutil
import logging
from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.utils import timezone
from datetime import datetime, timedelta
import threading
import json

logger = logging.getLogger('lottery_django.monitoring')


class ApplicationMonitor:
    """应用监控器"""
    
    def __init__(self):
        self.monitor_data = {}
        self._lock = threading.Lock()
        self.start_time = timezone.now()
        self.request_count = 0
        self.error_count = 0
        self.response_times = []
        
    def get_system_info(self):
        """获取系统信息"""
        try:
            # CPU信息
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            
            # 内存信息
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            memory_available = memory.available
            memory_total = memory.total
            
            # 磁盘信息
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            disk_free = disk.free
            disk_total = disk.total
            
            # 网络信息
            network = psutil.net_io_counters()
            
            return {
                'cpu': {
                    'percent': cpu_percent,
                    'count': cpu_count,
                    'status': 'normal' if cpu_percent < 80 else 'warning' if cpu_percent < 95 else 'critical'
                },
                'memory': {
                    'percent': memory_percent,
                    'available': memory_available,
                    'total': memory_total,
                    'status': 'normal' if memory_percent < 80 else 'warning' if memory_percent < 95 else 'critical'
                },
                'disk': {
                    'percent': disk_percent,
                    'free': disk_free,
                    'total': disk_total,
                    'status': 'normal' if disk_percent < 80 else 'warning' if disk_percent < 95 else 'critical'
                },
                'network': {
                    'bytes_sent': network.bytes_sent,
                    'bytes_recv': network.bytes_recv,
                    'packets_sent': network.packets_sent,
                    'packets_recv': network.packets_recv
                },
                'timestamp': timezone.now().isoformat()
            }
        except Exception as e:
            logger.error(f"获取系统信息失败: {e}")
            return None
    
    def get_application_info(self):
        """获取应用信息"""
        try:
            uptime = timezone.now() - self.start_time
            
            # 数据库连接状态
            db_status = 'connected'
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
            except Exception:
                db_status = 'disconnected'
            
            # Redis连接状态
            redis_status = 'connected'
            try:
                cache.get('test_key')
            except Exception:
                redis_status = 'disconnected'
            
            # 平均响应时间
            avg_response_time = 0
            if self.response_times:
                avg_response_time = sum(self.response_times) / len(self.response_times)
            
            # 错误率
            error_rate = 0
            if self.request_count > 0:
                error_rate = (self.error_count / self.request_count) * 100
            
            return {
                'uptime': str(uptime),
                'uptime_seconds': uptime.total_seconds(),
                'request_count': self.request_count,
                'error_count': self.error_count,
                'error_rate': error_rate,
                'avg_response_time': avg_response_time,
                'db_status': db_status,
                'redis_status': redis_status,
                'django_version': settings.DEBUG,
                'debug_mode': settings.DEBUG,
                'timestamp': timezone.now().isoformat()
            }
        except Exception as e:
            logger.error(f"获取应用信息失败: {e}")
            return None
    
    def get_database_info(self):
        """获取数据库信息"""
        try:
            with connection.cursor() as cursor:
                # 检查数据库类型
                db_engine = connection.vendor
                
                if db_engine == 'sqlite':
                    # SQLite数据库信息
                    cursor.execute("SELECT sqlite_version()")
                    db_version = cursor.fetchone()[0]
                    
                    return {
                        'version': f"SQLite {db_version}",
                        'connections': 1,  # SQLite是单连接
                        'queries': 0,  # SQLite没有查询统计
                        'slow_queries': 0,
                        'engine': 'sqlite',
                        'timestamp': timezone.now().isoformat()
                    }
                elif db_engine == 'mysql':
                    # MySQL数据库信息
                    cursor.execute("SELECT VERSION()")
                    db_version = cursor.fetchone()[0]
                    
                    cursor.execute("SHOW STATUS LIKE 'Threads_connected'")
                    connections = cursor.fetchone()[1]
                    
                    cursor.execute("SHOW STATUS LIKE 'Queries'")
                    queries = cursor.fetchone()[1]
                    
                    cursor.execute("SHOW STATUS LIKE 'Slow_queries'")
                    slow_queries = cursor.fetchone()[1]
                    
                    return {
                        'version': db_version,
                        'connections': int(connections),
                        'queries': int(queries),
                        'slow_queries': int(slow_queries),
                        'engine': 'mysql',
                        'timestamp': timezone.now().isoformat()
                    }
                elif db_engine == 'postgresql':
                    # PostgreSQL数据库信息
                    cursor.execute("SELECT version()")
                    db_version = cursor.fetchone()[0]
                    
                    cursor.execute("SELECT count(*) FROM pg_stat_activity")
                    connections = cursor.fetchone()[0]
                    
                    return {
                        'version': db_version,
                        'connections': int(connections),
                        'queries': 0,  # PostgreSQL需要额外配置
                        'slow_queries': 0,
                        'engine': 'postgresql',
                        'timestamp': timezone.now().isoformat()
                    }
                else:
                    return {
                        'version': 'Unknown',
                        'connections': 0,
                        'queries': 0,
                        'slow_queries': 0,
                        'engine': db_engine,
                        'timestamp': timezone.now().isoformat()
                    }
        except Exception as e:
            logger.error(f"获取数据库信息失败: {e}")
            return None
    
    def get_cache_info(self):
        """获取缓存信息"""
        try:
            # Redis信息
            redis_info = {}
            try:
                from django.core.cache import cache
                # 尝试获取Redis客户端信息
                if hasattr(cache, '_cache') and hasattr(cache._cache, 'get_client'):
                    redis_client = cache._cache.get_client()
                    redis_info = redis_client.info()
                elif hasattr(cache, 'client') and hasattr(cache.client, 'get_client'):
                    redis_client = cache.client.get_client()
                    redis_info = redis_client.info()
                else:
                    # 简单的连接测试
                    cache.set('test_key', 'test_value', timeout=1)
                    cache.get('test_key')
                    redis_info = {'status': 'connected'}
            except Exception as e:
                logger.warning(f"获取Redis信息失败: {e}")
            
            return {
                'redis': {
                    'connected_clients': redis_info.get('connected_clients', 0),
                    'used_memory': redis_info.get('used_memory', 0),
                    'used_memory_percent': redis_info.get('used_memory_percentage', 0),
                    'keyspace_hits': redis_info.get('keyspace_hits', 0),
                    'keyspace_misses': redis_info.get('keyspace_misses', 0),
                    'status': 'connected' if redis_info else 'disconnected'
                },
                'timestamp': timezone.now().isoformat()
            }
        except Exception as e:
            logger.error(f"获取缓存信息失败: {e}")
            return None
    
    def record_request(self, response_time, is_error=False):
        """记录请求信息"""
        with self._lock:
            self.request_count += 1
            if is_error:
                self.error_count += 1
            
            # 记录响应时间
            self.response_times.append(response_time)
            
            # 只保留最近1000个响应时间
            if len(self.response_times) > 1000:
                self.response_times = self.response_times[-1000:]
    
    def get_health_status(self):
        """获取健康状态"""
        try:
            system_info = self.get_system_info()
            app_info = self.get_application_info()
            db_info = self.get_database_info()
            cache_info = self.get_cache_info()
            
            # 计算整体健康状态
            status = 'healthy'
            issues = []
            
            if system_info:
                if system_info['cpu']['status'] != 'normal':
                    status = 'warning'
                    issues.append(f"CPU使用率过高: {system_info['cpu']['percent']}%")
                
                if system_info['memory']['status'] != 'normal':
                    status = 'warning'
                    issues.append(f"内存使用率过高: {system_info['memory']['percent']}%")
                
                if system_info['disk']['status'] != 'normal':
                    status = 'warning'
                    issues.append(f"磁盘使用率过高: {system_info['disk']['percent']}%")
            
            if app_info:
                if app_info['error_rate'] > 5:  # 错误率超过5%
                    status = 'critical'
                    issues.append(f"错误率过高: {app_info['error_rate']:.2f}%")
                
                if app_info['avg_response_time'] > 2:  # 平均响应时间超过2秒
                    status = 'warning'
                    issues.append(f"响应时间过长: {app_info['avg_response_time']:.2f}s")
            
            if db_info and db_info['slow_queries'] > 10:  # 慢查询过多
                status = 'warning'
                issues.append(f"慢查询过多: {db_info['slow_queries']}")
            
            return {
                'status': status,
                'issues': issues,
                'system': system_info,
                'application': app_info,
                'database': db_info,
                'cache': cache_info,
                'timestamp': timezone.now().isoformat()
            }
        except Exception as e:
            logger.error(f"获取健康状态失败: {e}")
            return {
                'status': 'error',
                'issues': [f"监控系统错误: {str(e)}"],
                'timestamp': timezone.now().isoformat()
            }
    
    def get_metrics_summary(self, hours=24):
        """获取指标摘要"""
        try:
            end_time = timezone.now()
            start_time = end_time - timedelta(hours=hours)
            
            # 从缓存获取历史数据
            metrics_key = f'monitoring_metrics_{hours}h'
            cached_metrics = cache.get(metrics_key)
            
            if cached_metrics:
                return cached_metrics
            
            # 生成摘要数据
            summary = {
                'period_hours': hours,
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat(),
                'total_requests': self.request_count,
                'total_errors': self.error_count,
                'error_rate': (self.error_count / self.request_count * 100) if self.request_count > 0 else 0,
                'avg_response_time': sum(self.response_times) / len(self.response_times) if self.response_times else 0,
                'max_response_time': max(self.response_times) if self.response_times else 0,
                'min_response_time': min(self.response_times) if self.response_times else 0,
                'uptime_hours': (timezone.now() - self.start_time).total_seconds() / 3600,
                'timestamp': timezone.now().isoformat()
            }
            
            # 缓存摘要数据
            cache.set(metrics_key, summary, timeout=300)  # 5分钟缓存
            
            return summary
        except Exception as e:
            logger.error(f"获取指标摘要失败: {e}")
            return None


class HealthCheckMiddleware:
    """健康检查中间件"""
    
    def __init__(self, get_response=None):
        self.get_response = get_response
        self.async_mode = False
        self.monitor = ApplicationMonitor()
    
    def __call__(self, request):
        start_time = time.time()
        
        response = self.get_response(request)
        
        # 记录请求信息
        response_time = time.time() - start_time
        is_error = response.status_code >= 400
        self.monitor.record_request(response_time, is_error)
        
        return response
    
    def process_request(self, request):
        """处理请求"""
        return None
    
    def process_response(self, request, response):
        """处理响应"""
        return response


class MetricsCollector:
    """指标收集器"""
    
    def __init__(self):
        self.monitor = ApplicationMonitor()
        self.collection_interval = 60  # 60秒收集一次
        self.is_running = False
        self._thread = None
    
    def start_collection(self):
        """开始收集指标"""
        if not self.is_running:
            self.is_running = True
            self._thread = threading.Thread(target=self._collect_metrics_loop)
            self._thread.daemon = True
            self._thread.start()
            logger.info("Metrics collector started")
    
    def stop_collection(self):
        """停止收集指标"""
        self.is_running = False
        if self._thread:
            self._thread.join()
        logger.info("Metrics collector stopped")
    
    def _collect_metrics_loop(self):
        """指标收集循环"""
        while self.is_running:
            try:
                # 收集系统指标
                system_info = self.monitor.get_system_info()
                if system_info:
                    cache.set('monitoring_system_info', system_info, timeout=300)
                
                # 收集应用指标
                app_info = self.monitor.get_application_info()
                if app_info:
                    cache.set('monitoring_app_info', app_info, timeout=300)
                
                # 收集数据库指标
                db_info = self.monitor.get_database_info()
                if db_info:
                    cache.set('monitoring_db_info', db_info, timeout=300)
                
                # 收集缓存指标
                cache_info = self.monitor.get_cache_info()
                if cache_info:
                    cache.set('monitoring_cache_info', cache_info, timeout=300)
                
                # 收集健康状态
                health_status = self.monitor.get_health_status()
                cache.set('monitoring_health_status', health_status, timeout=300)
                
                logger.debug("指标收集完成")
                
            except Exception as e:
                logger.error(f"指标收集失败: {e}")
            
            time.sleep(self.collection_interval)


# 全局监控实例
app_monitor = ApplicationMonitor()
metrics_collector = MetricsCollector()


def start_monitoring():
    """启动监控"""
    metrics_collector.start_collection()
    logger.info("Application monitoring started")


def stop_monitoring():
    """停止监控"""
    metrics_collector.stop_collection()
    logger.info("Application monitoring stopped")


def get_monitoring_data():
    """获取监控数据"""
    return {
        'system': cache.get('monitoring_system_info'),
        'application': cache.get('monitoring_app_info'),
        'database': cache.get('monitoring_db_info'),
        'cache': cache.get('monitoring_cache_info'),
        'health': cache.get('monitoring_health_status')
    }
