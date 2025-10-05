"""
性能监控器
"""
import logging
import time
try:
    import psutil
except ImportError:
    psutil = None
import threading
from typing import Dict, List, Any, Optional
from django.core.cache import cache
from django.db import connection
from django.conf import settings
from django.utils import timezone
from collections import deque
import json

logger = logging.getLogger('lottery_django.performance')


class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self):
        self.metrics_history = deque(maxlen=1000)  # 保留最近1000条记录
        self.is_monitoring = False
        self.monitor_thread = None
        self.monitor_interval = 30  # 监控间隔（秒）
        self.alert_thresholds = {
            'cpu_usage': 80,  # CPU使用率告警阈值
            'memory_usage': 85,  # 内存使用率告警阈值
            'disk_usage': 90,  # 磁盘使用率告警阈值
            'response_time': 2.0,  # 响应时间告警阈值（秒）
            'error_rate': 5.0  # 错误率告警阈值（%）
        }
        self.alerts_sent = set()
    
    def start_monitoring(self):
        """启动性能监控"""
        if not self.is_monitoring:
            self.is_monitoring = True
            self.monitor_thread = threading.Thread(target=self._monitoring_loop)
            self.monitor_thread.daemon = True
            self.monitor_thread.start()
            logger.info("性能监控已启动")
    
    def stop_monitoring(self):
        """停止性能监控"""
        if self.is_monitoring:
            self.is_monitoring = False
            if self.monitor_thread:
                self.monitor_thread.join(timeout=5)
            logger.info("性能监控已停止")
    
    def _monitoring_loop(self):
        """监控循环"""
        while self.is_monitoring:
            try:
                # 收集性能指标
                metrics = self._collect_metrics()
                
                # 存储指标
                self._store_metrics(metrics)
                
                # 检查告警
                self._check_alerts(metrics)
                
                # 等待下次监控
                time.sleep(self.monitor_interval)
                
            except Exception as e:
                logger.error(f"性能监控循环异常: {e}")
                time.sleep(60)  # 出错时等待更长时间
    
    def _collect_metrics(self) -> Dict[str, Any]:
        """收集性能指标"""
        try:
            metrics = {
                'timestamp': timezone.now().isoformat(),
                'system': self._get_system_metrics(),
                'database': self._get_database_metrics(),
                'cache': self._get_cache_metrics(),
                'application': self._get_application_metrics()
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"收集性能指标失败: {e}")
            return {'timestamp': timezone.now().isoformat()}
    
    def _get_system_metrics(self) -> Dict[str, Any]:
        """获取系统指标"""
        try:
            if psutil is None:
                return {
                    'cpu_percent': 0,
                    'memory_percent': 0,
                    'memory_total': 0,
                    'memory_available': 0,
                    'disk_percent': 0,
                    'disk_total': 0,
                    'disk_used': 0,
                    'network_bytes_sent': 0,
                    'network_bytes_recv': 0,
                    'process_memory_rss': 0,
                    'process_memory_vms': 0,
                    'process_cpu_percent': 0
                }
            
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # 内存使用率
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # 磁盘使用率
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            
            # 网络IO
            network = psutil.net_io_counters()
            
            # 进程信息
            process = psutil.Process()
            process_memory = process.memory_info()
            
            return {
                'cpu_percent': cpu_percent,
                'memory_percent': memory_percent,
                'memory_total': memory.total,
                'memory_available': memory.available,
                'disk_percent': disk_percent,
                'disk_total': disk.total,
                'disk_used': disk.used,
                'network_bytes_sent': network.bytes_sent,
                'network_bytes_recv': network.bytes_recv,
                'process_memory_rss': process_memory.rss,
                'process_memory_vms': process_memory.vms,
                'process_cpu_percent': process.cpu_percent()
            }
            
        except Exception as e:
            logger.error(f"获取系统指标失败: {e}")
            return {}
    
    def _get_database_metrics(self) -> Dict[str, Any]:
        """获取数据库指标"""
        try:
            with connection.cursor() as cursor:
                # 获取连接数
                cursor.execute("SHOW STATUS LIKE 'Connections'")
                connections = cursor.fetchone()
                total_connections = int(connections[1]) if connections else 0
                
                cursor.execute("SHOW STATUS LIKE 'Threads_connected'")
                threads_connected = cursor.fetchone()
                active_connections = int(threads_connected[1]) if threads_connected else 0
                
                # 获取查询统计
                cursor.execute("SHOW STATUS LIKE 'Queries'")
                queries = cursor.fetchone()
                total_queries = int(queries[1]) if queries else 0
                
                cursor.execute("SHOW STATUS LIKE 'Slow_queries'")
                slow_queries = cursor.fetchone()
                slow_query_count = int(slow_queries[1]) if slow_queries else 0
                
                # 获取数据库大小
                cursor.execute("""
                    SELECT 
                        ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS 'Size (MB)'
                    FROM information_schema.tables 
                    WHERE table_schema = DATABASE()
                """)
                db_size = cursor.fetchone()
                database_size = db_size[0] if db_size else 0
                
                return {
                    'total_connections': total_connections,
                    'active_connections': active_connections,
                    'total_queries': total_queries,
                    'slow_queries': slow_query_count,
                    'database_size_mb': database_size
                }
                
        except Exception as e:
            logger.error(f"获取数据库指标失败: {e}")
            return {}
    
    def _get_cache_metrics(self) -> Dict[str, Any]:
        """获取缓存指标"""
        try:
            # 这里需要根据具体的缓存后端实现
            # Redis支持获取更多指标
            cache_stats = {
                'backend': settings.CACHES['default']['BACKEND'],
                'location': settings.CACHES['default'].get('LOCATION', ''),
                'timeout': settings.CACHES['default'].get('TIMEOUT', 300)
            }
            
            # 尝试获取Redis指标
            if 'redis' in cache_stats['backend'].lower():
                try:
                    import redis
                    redis_client = redis.from_url(cache_stats['location'])
                    info = redis_client.info()
                    
                    cache_stats.update({
                        'redis_version': info.get('redis_version'),
                        'used_memory': info.get('used_memory'),
                        'used_memory_percent': info.get('used_memory_percent'),
                        'connected_clients': info.get('connected_clients'),
                        'total_commands_processed': info.get('total_commands_processed'),
                        'keyspace_hits': info.get('keyspace_hits'),
                        'keyspace_misses': info.get('keyspace_misses')
                    })
                    
                    # 计算命中率
                    hits = cache_stats.get('keyspace_hits', 0)
                    misses = cache_stats.get('keyspace_misses', 0)
                    if hits + misses > 0:
                        cache_stats['hit_rate'] = (hits / (hits + misses)) * 100
                    
                except Exception as e:
                    logger.debug(f"获取Redis指标失败: {e}")
            
            return cache_stats
            
        except Exception as e:
            logger.error(f"获取缓存指标失败: {e}")
            return {}
    
    def _get_application_metrics(self) -> Dict[str, Any]:
        """获取应用指标"""
        try:
            # 获取Django应用指标
            from django.apps import apps
            
            app_count = len(apps.get_app_configs())
            model_count = sum(len(app.get_models()) for app in apps.get_app_configs())
            
            # 获取请求统计（如果有的话）
            request_stats = getattr(self, 'request_stats', {})
            
            return {
                'app_count': app_count,
                'model_count': model_count,
                'django_version': settings.DJANGO_VERSION,
                'python_version': f"{psutil.sys.version_info.major}.{psutil.sys.version_info.minor}.{psutil.sys.version_info.micro}" if psutil else "Unknown",
                'request_stats': request_stats
            }
            
        except Exception as e:
            logger.error(f"获取应用指标失败: {e}")
            return {}
    
    def _store_metrics(self, metrics: Dict[str, Any]):
        """存储性能指标"""
        try:
            self.metrics_history.append(metrics)
            
            # 同时存储到缓存中（用于实时查看）
            cache.set('performance_metrics_latest', metrics, 300)
            
        except Exception as e:
            logger.error(f"存储性能指标失败: {e}")
    
    def _check_alerts(self, metrics: Dict[str, Any]):
        """检查告警"""
        try:
            alerts = []
            
            # 检查CPU使用率
            cpu_percent = metrics.get('system', {}).get('cpu_percent', 0)
            if cpu_percent > self.alert_thresholds['cpu_usage']:
                alert_key = f"cpu_high_{timezone.now().date()}"
                if alert_key not in self.alerts_sent:
                    alerts.append({
                        'type': 'cpu_high',
                        'message': f'CPU使用率过高: {cpu_percent:.1f}%',
                        'value': cpu_percent,
                        'threshold': self.alert_thresholds['cpu_usage']
                    })
                    self.alerts_sent.add(alert_key)
            
            # 检查内存使用率
            memory_percent = metrics.get('system', {}).get('memory_percent', 0)
            if memory_percent > self.alert_thresholds['memory_usage']:
                alert_key = f"memory_high_{timezone.now().date()}"
                if alert_key not in self.alerts_sent:
                    alerts.append({
                        'type': 'memory_high',
                        'message': f'内存使用率过高: {memory_percent:.1f}%',
                        'value': memory_percent,
                        'threshold': self.alert_thresholds['memory_usage']
                    })
                    self.alerts_sent.add(alert_key)
            
            # 检查磁盘使用率
            disk_percent = metrics.get('system', {}).get('disk_percent', 0)
            if disk_percent > self.alert_thresholds['disk_usage']:
                alert_key = f"disk_high_{timezone.now().date()}"
                if alert_key not in self.alerts_sent:
                    alerts.append({
                        'type': 'disk_high',
                        'message': f'磁盘使用率过高: {disk_percent:.1f}%',
                        'value': disk_percent,
                        'threshold': self.alert_thresholds['disk_usage']
                    })
                    self.alerts_sent.add(alert_key)
            
            # 发送告警
            for alert in alerts:
                self._send_alert(alert)
                
        except Exception as e:
            logger.error(f"检查告警失败: {e}")
    
    def _send_alert(self, alert: Dict[str, Any]):
        """发送告警"""
        try:
            # 这里可以集成邮件、短信、钉钉等告警方式
            logger.warning(f"性能告警: {alert['type']} - {alert['message']}")
            
            # 存储告警记录
            alert_record = {
                'timestamp': timezone.now().isoformat(),
                'alert': alert
            }
            
            # 存储到缓存
            alerts_key = 'performance_alerts'
            alerts = cache.get(alerts_key, [])
            alerts.append(alert_record)
            
            # 只保留最近100条告警
            if len(alerts) > 100:
                alerts = alerts[-100:]
            
            cache.set(alerts_key, alerts, 3600)  # 1小时过期
            
        except Exception as e:
            logger.error(f"发送告警失败: {e}")
    
    def get_latest_metrics(self) -> Optional[Dict[str, Any]]:
        """获取最新性能指标"""
        return cache.get('performance_metrics_latest')
    
    def get_metrics_history(self, hours: int = 24) -> List[Dict[str, Any]]:
        """获取历史性能指标"""
        try:
            cutoff_time = timezone.now() - timezone.timedelta(hours=hours)
            
            # 从历史记录中过滤
            history = []
            for metrics in self.metrics_history:
                if timezone.datetime.fromisoformat(metrics['timestamp']) >= cutoff_time:
                    history.append(metrics)
            
            return history
            
        except Exception as e:
            logger.error(f"获取历史性能指标失败: {e}")
            return []
    
    def get_performance_summary(self, hours: int = 24) -> Dict[str, Any]:
        """获取性能摘要"""
        try:
            history = self.get_metrics_history(hours)
            if not history:
                return {
                    'period_hours': hours,
                    'data_points': 0,
                    'summary': 'No data available'
                }
            
            # 计算平均值
            cpu_values = [m.get('system', {}).get('cpu_percent', 0) for m in history]
            memory_values = [m.get('system', {}).get('memory_percent', 0) for m in history]
            disk_values = [m.get('system', {}).get('disk_percent', 0) for m in history]
            
            avg_cpu = sum(cpu_values) / len(cpu_values) if cpu_values else 0
            avg_memory = sum(memory_values) / len(memory_values) if memory_values else 0
            avg_disk = sum(disk_values) / len(disk_values) if disk_values else 0
            
            max_cpu = max(cpu_values) if cpu_values else 0
            max_memory = max(memory_values) if memory_values else 0
            max_disk = max(disk_values) if disk_values else 0
            
            return {
                'period_hours': hours,
                'data_points': len(history),
                'averages': {
                    'cpu_percent': avg_cpu,
                    'memory_percent': avg_memory,
                    'disk_percent': avg_disk
                },
                'maximums': {
                    'cpu_percent': max_cpu,
                    'memory_percent': max_memory,
                    'disk_percent': max_disk
                },
                'alerts_count': len(self.alerts_sent),
                'monitoring_status': 'active' if self.is_monitoring else 'inactive'
            }
            
        except Exception as e:
            logger.error(f"获取性能摘要失败: {e}")
            return {}
    
    def set_alert_threshold(self, alert_type: str, threshold: float):
        """设置告警阈值"""
        if alert_type in self.alert_thresholds:
            self.alert_thresholds[alert_type] = threshold
            logger.info(f"告警阈值已更新: {alert_type} = {threshold}")
        else:
            logger.warning(f"未知的告警类型: {alert_type}")
    
    def clear_alerts(self):
        """清除告警记录"""
        self.alerts_sent.clear()
        cache.delete('performance_alerts')
        logger.info("告警记录已清除")


class DatabasePerformanceMonitor:
    """数据库性能监控器"""
    
    def __init__(self):
        self.query_log = deque(maxlen=1000)
        self.slow_query_threshold = 1.0  # 慢查询阈值（秒）
    
    def log_query(self, sql: str, params: tuple, execution_time: float):
        """记录查询日志"""
        try:
            query_log = {
                'timestamp': timezone.now().isoformat(),
                'sql': sql,
                'params': params,
                'execution_time': execution_time,
                'is_slow': execution_time > self.slow_query_threshold
            }
            
            self.query_log.append(query_log)
            
            # 记录慢查询
            if query_log['is_slow']:
                logger.warning(f"慢查询检测: {execution_time:.3f}s - {sql}")
                
        except Exception as e:
            logger.error(f"记录查询日志失败: {e}")
    
    def get_slow_queries(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取慢查询列表"""
        try:
            slow_queries = [
                query for query in self.query_log 
                if query['is_slow']
            ]
            
            # 按执行时间排序
            slow_queries.sort(key=lambda x: x['execution_time'], reverse=True)
            
            return slow_queries[:limit]
            
        except Exception as e:
            logger.error(f"获取慢查询列表失败: {e}")
            return []
    
    def get_query_stats(self) -> Dict[str, Any]:
        """获取查询统计"""
        try:
            if not self.query_log:
                return {
                    'total_queries': 0,
                    'slow_queries': 0,
                    'avg_execution_time': 0,
                    'max_execution_time': 0
                }
            
            total_queries = len(self.query_log)
            slow_queries = sum(1 for q in self.query_log if q['is_slow'])
            execution_times = [q['execution_time'] for q in self.query_log]
            
            return {
                'total_queries': total_queries,
                'slow_queries': slow_queries,
                'slow_query_rate': (slow_queries / total_queries * 100) if total_queries > 0 else 0,
                'avg_execution_time': sum(execution_times) / len(execution_times),
                'max_execution_time': max(execution_times),
                'min_execution_time': min(execution_times)
            }
            
        except Exception as e:
            logger.error(f"获取查询统计失败: {e}")
            return {}


# 全局监控器实例
performance_monitor = PerformanceMonitor()
db_performance_monitor = DatabasePerformanceMonitor()
