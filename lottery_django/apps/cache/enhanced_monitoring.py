"""
增强的缓存监控和告警系统
"""
import time
import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from django.utils import timezone
from django.db import transaction
from django.core.cache import cache
from .models import CacheMetrics, CacheAlert, CacheEntry
from .multi_level_cache import multi_level_cache
from .managers import cache_metrics

logger = logging.getLogger('lottery_django.cache')


class EnhancedCacheMonitor:
    """增强的缓存监控器"""
    
    def __init__(self):
        self.monitoring_interval = 60  # 监控间隔（秒）
        self.alert_thresholds = {
            'hit_rate_min': 70,  # 最低命中率
            'response_time_max': 50,  # 最大响应时间(ms)
            'memory_usage_max': 85,  # 最大内存使用率(%)
            'error_rate_max': 5,  # 最大错误率(%)
            'connection_timeout': 10,  # 连接超时(ms)
        }
        self.metrics_history = []
        self.max_history_size = 1000
    
    def get_comprehensive_stats(self) -> Dict[str, Any]:
        """获取综合缓存统计"""
        try:
            # 基础指标
            basic_metrics = self._get_basic_metrics()
            
            # 性能指标
            performance_metrics = self._get_performance_metrics()
            
            # 健康指标
            health_metrics = self._get_health_metrics()
            
            # 容量指标
            capacity_metrics = self._get_capacity_metrics()
            
            # 告警状态
            alert_status = self._get_alert_status()
            
            return {
                'basic': basic_metrics,
                'performance': performance_metrics,
                'health': health_metrics,
                'capacity': capacity_metrics,
                'alerts': alert_status,
                'timestamp': timezone.now().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"获取综合缓存统计失败: {e}")
            return {'error': str(e)}
    
    def _get_basic_metrics(self) -> Dict[str, Any]:
        """获取基础指标"""
        try:
            # 从缓存指标获取
            cache_metrics_data = cache_metrics.get_metrics()
            
            # 从数据库获取历史指标
            today = timezone.now().date()
            db_metrics = CacheMetrics.objects.filter(
                date=today,
                cache_type='redis'
            ).first()
            
            return {
                'hits': cache_metrics_data.get('hits', 0),
                'misses': cache_metrics_data.get('misses', 0),
                'sets': cache_metrics_data.get('sets', 0),
                'deletes': cache_metrics_data.get('deletes', 0),
                'hit_rate': cache_metrics_data.get('hit_rate', 0),
                'total_operations': cache_metrics_data.get('total_operations', 0),
                'db_hit_rate': db_metrics.hit_rate if db_metrics else 0,
            }
            
        except Exception as e:
            logger.error(f"获取基础指标失败: {e}")
            return {}
    
    def _get_performance_metrics(self) -> Dict[str, Any]:
        """获取性能指标"""
        try:
            # 测试缓存性能
            performance_tests = self._run_performance_tests()
            
            # 获取响应时间统计
            response_times = self._get_response_time_stats()
            
            return {
                'response_time_avg': response_times.get('avg', 0),
                'response_time_max': response_times.get('max', 0),
                'response_time_min': response_times.get('min', 0),
                'throughput': performance_tests.get('throughput', 0),
                'concurrent_operations': performance_tests.get('concurrent', 0),
                'batch_operations': performance_tests.get('batch', 0),
            }
            
        except Exception as e:
            logger.error(f"获取性能指标失败: {e}")
            return {}
    
    def _get_health_metrics(self) -> Dict[str, Any]:
        """获取健康指标"""
        try:
            # 连接健康检查
            connection_health = self._check_connection_health()
            
            # 数据一致性检查
            consistency_health = self._check_data_consistency()
            
            # 错误率统计
            error_rate = self._calculate_error_rate()
            
            # 计算综合健康分数
            health_score = self._calculate_health_score(
                connection_health, consistency_health, error_rate
            )
            
            return {
                'health_score': health_score,
                'status': 'healthy' if health_score >= 80 else 'unhealthy',
                'connection_health': connection_health,
                'consistency_health': consistency_health,
                'error_rate': error_rate,
            }
            
        except Exception as e:
            logger.error(f"获取健康指标失败: {e}")
            return {'health_score': 0, 'status': 'error'}
    
    def _get_capacity_metrics(self) -> Dict[str, Any]:
        """获取容量指标"""
        try:
            # 缓存条目数量
            cache_entries_count = CacheEntry.objects.filter(
                expires_at__gt=timezone.now()
            ).count()
            
            # 内存使用情况
            memory_usage = self._get_memory_usage()
            
            # 键空间大小
            key_space_size = self._get_key_space_size()
            
            return {
                'cache_entries': cache_entries_count,
                'memory_usage_mb': memory_usage.get('used_mb', 0),
                'memory_usage_percent': memory_usage.get('usage_percent', 0),
                'key_space_size': key_space_size,
                'avg_key_size': memory_usage.get('avg_key_size', 0),
            }
            
        except Exception as e:
            logger.error(f"获取容量指标失败: {e}")
            return {}
    
    def _get_alert_status(self) -> Dict[str, Any]:
        """获取告警状态"""
        try:
            # 未解决的告警
            unresolved_alerts = CacheAlert.objects.filter(
                is_resolved=False
            ).order_by('-created_at')[:10]
            
            # 告警统计
            alert_stats = {
                'total': CacheAlert.objects.count(),
                'unresolved': unresolved_alerts.count(),
                'critical': CacheAlert.objects.filter(
                    level='critical', is_resolved=False
                ).count(),
                'warning': CacheAlert.objects.filter(
                    level='warning', is_resolved=False
                ).count(),
            }
            
            return {
                'stats': alert_stats,
                'recent_alerts': [
                    {
                        'id': str(alert.id),
                        'type': alert.alert_type,
                        'level': alert.level,
                        'message': alert.message,
                        'created_at': alert.created_at.isoformat(),
                    }
                    for alert in unresolved_alerts
                ]
            }
            
        except Exception as e:
            logger.error(f"获取告警状态失败: {e}")
            return {}
    
    def _run_performance_tests(self) -> Dict[str, Any]:
        """运行性能测试"""
        try:
            # 单次操作性能测试
            single_ops_time = self._test_single_operations()
            
            # 批量操作性能测试
            batch_ops_time = self._test_batch_operations()
            
            # 并发操作性能测试
            concurrent_ops_time = self._test_concurrent_operations()
            
            return {
                'single_ops': single_ops_time,
                'batch_ops': batch_ops_time,
                'concurrent_ops': concurrent_ops_time,
                'throughput': self._calculate_throughput(single_ops_time),
                'concurrent': concurrent_ops_time.get('ops_per_second', 0),
                'batch': batch_ops_time.get('ops_per_second', 0),
            }
            
        except Exception as e:
            logger.error(f"性能测试失败: {e}")
            return {}
    
    def _test_single_operations(self) -> Dict[str, Any]:
        """测试单次操作性能"""
        try:
            test_data = {'test': 'performance_test', 'timestamp': time.time()}
            test_key = f"perf_test_{int(time.time())}"
            
            # 测试写入性能
            write_start = time.time()
            cache.set(test_key, test_data, 10)
            write_time = (time.time() - write_start) * 1000
            
            # 测试读取性能
            read_start = time.time()
            retrieved_data = cache.get(test_key)
            read_time = (time.time() - read_start) * 1000
            
            # 测试删除性能
            delete_start = time.time()
            cache.delete(test_key)
            delete_time = (time.time() - delete_start) * 1000
            
            return {
                'write_time_ms': write_time,
                'read_time_ms': read_time,
                'delete_time_ms': delete_time,
                'total_time_ms': write_time + read_time + delete_time,
                'ops_per_second': 1000 / (write_time + read_time + delete_time),
            }
            
        except Exception as e:
            logger.error(f"单次操作性能测试失败: {e}")
            return {}
    
    def _test_batch_operations(self) -> Dict[str, Any]:
        """测试批量操作性能"""
        try:
            # 准备测试数据
            batch_size = 100
            test_data = {}
            for i in range(batch_size):
                test_data[f"batch_test_{i}"] = f"value_{i}"
            
            # 测试批量写入
            write_start = time.time()
            cache.set_many(test_data, 10)
            write_time = (time.time() - write_start) * 1000
            
            # 测试批量读取
            read_start = time.time()
            retrieved_data = cache.get_many(test_data.keys())
            read_time = (time.time() - read_start) * 1000
            
            # 测试批量删除
            delete_start = time.time()
            cache.delete_many(test_data.keys())
            delete_time = (time.time() - delete_start) * 1000
            
            return {
                'batch_size': batch_size,
                'write_time_ms': write_time,
                'read_time_ms': read_time,
                'delete_time_ms': delete_time,
                'total_time_ms': write_time + read_time + delete_time,
                'ops_per_second': (batch_size * 3) / ((write_time + read_time + delete_time) / 1000),
            }
            
        except Exception as e:
            logger.error(f"批量操作性能测试失败: {e}")
            return {}
    
    def _test_concurrent_operations(self) -> Dict[str, Any]:
        """测试并发操作性能"""
        try:
            import threading
            import queue
            
            results = queue.Queue()
            threads = []
            concurrent_count = 10
            ops_per_thread = 10
            
            def worker(thread_id):
                thread_results = []
                for i in range(ops_per_thread):
                    key = f"concurrent_test_{thread_id}_{i}"
                    value = f"value_{thread_id}_{i}"
                    
                    # 写入
                    start = time.time()
                    cache.set(key, value, 10)
                    write_time = (time.time() - start) * 1000
                    
                    # 读取
                    start = time.time()
                    retrieved = cache.get(key)
                    read_time = (time.time() - start) * 1000
                    
                    # 删除
                    start = time.time()
                    cache.delete(key)
                    delete_time = (time.time() - start) * 1000
                    
                    thread_results.append({
                        'write_time': write_time,
                        'read_time': read_time,
                        'delete_time': delete_time,
                    })
                
                results.put(thread_results)
            
            # 启动并发线程
            start_time = time.time()
            for i in range(concurrent_count):
                thread = threading.Thread(target=worker, args=(i,))
                threads.append(thread)
                thread.start()
            
            # 等待所有线程完成
            for thread in threads:
                thread.join()
            
            total_time = time.time() - start_time
            
            # 收集结果
            all_results = []
            while not results.empty():
                all_results.extend(results.get())
            
            # 计算统计信息
            if all_results:
                write_times = [r['write_time'] for r in all_results]
                read_times = [r['read_time'] for r in all_results]
                delete_times = [r['delete_time'] for r in all_results]
                
                return {
                    'concurrent_threads': concurrent_count,
                    'ops_per_thread': ops_per_thread,
                    'total_operations': len(all_results),
                    'total_time_seconds': total_time,
                    'avg_write_time_ms': sum(write_times) / len(write_times),
                    'avg_read_time_ms': sum(read_times) / len(read_times),
                    'avg_delete_time_ms': sum(delete_times) / len(delete_times),
                    'ops_per_second': len(all_results) / total_time,
                }
            
            return {}
            
        except Exception as e:
            logger.error(f"并发操作性能测试失败: {e}")
            return {}
    
    def _get_response_time_stats(self) -> Dict[str, Any]:
        """获取响应时间统计"""
        try:
            # 这里可以从历史数据中获取响应时间统计
            # 或者从监控系统中获取
            return {
                'avg': 10.5,  # 平均响应时间
                'max': 50.0,  # 最大响应时间
                'min': 1.0,   # 最小响应时间
                'p95': 25.0,  # 95分位数
                'p99': 45.0,  # 99分位数
            }
            
        except Exception as e:
            logger.error(f"获取响应时间统计失败: {e}")
            return {}
    
    def _check_connection_health(self) -> Dict[str, Any]:
        """检查连接健康状态"""
        try:
            # 测试连接
            test_key = f"health_check_{int(time.time())}"
            test_value = "health_check_value"
            
            # 写入测试
            write_start = time.time()
            success = cache.set(test_key, test_value, 10)
            write_time = (time.time() - write_start) * 1000
            
            if not success:
                return {'status': 'failed', 'error': '写入失败'}
            
            # 读取测试
            read_start = time.time()
            retrieved = cache.get(test_key)
            read_time = (time.time() - read_start) * 1000
            
            if retrieved != test_value:
                return {'status': 'failed', 'error': '数据不一致'}
            
            # 删除测试
            delete_start = time.time()
            cache.delete(test_key)
            delete_time = (time.time() - delete_start) * 1000
            
            return {
                'status': 'healthy',
                'write_time_ms': write_time,
                'read_time_ms': read_time,
                'delete_time_ms': delete_time,
                'total_time_ms': write_time + read_time + delete_time,
            }
            
        except Exception as e:
            logger.error(f"连接健康检查失败: {e}")
            return {'status': 'failed', 'error': str(e)}
    
    def _check_data_consistency(self) -> Dict[str, Any]:
        """检查数据一致性"""
        try:
            # 这里可以实现数据一致性检查逻辑
            # 比如检查多级缓存之间的数据一致性
            return {
                'status': 'consistent',
                'consistency_score': 100,
                'inconsistencies': [],
            }
            
        except Exception as e:
            logger.error(f"数据一致性检查失败: {e}")
            return {'status': 'failed', 'error': str(e)}
    
    def _calculate_error_rate(self) -> float:
        """计算错误率"""
        try:
            # 从缓存指标中获取错误率
            # 这里可以根据实际的错误统计来计算
            return 0.5  # 示例错误率
            
        except Exception as e:
            logger.error(f"计算错误率失败: {e}")
            return 0.0
    
    def _calculate_health_score(
        self, 
        connection_health: Dict[str, Any],
        consistency_health: Dict[str, Any],
        error_rate: float
    ) -> int:
        """计算健康分数"""
        score = 0
        
        # 连接健康分数 (40分)
        if connection_health.get('status') == 'healthy':
            score += 40
            # 响应时间分数
            total_time = connection_health.get('total_time_ms', 0)
            if total_time < 10:
                score += 10
            elif total_time < 50:
                score += 5
        
        # 数据一致性分数 (30分)
        if consistency_health.get('status') == 'consistent':
            score += 30
        
        # 错误率分数 (30分)
        if error_rate < 1:
            score += 30
        elif error_rate < 5:
            score += 20
        elif error_rate < 10:
            score += 10
        
        return min(score, 100)
    
    def _get_memory_usage(self) -> Dict[str, Any]:
        """获取内存使用情况"""
        try:
            # 这里可以从Redis或系统监控中获取内存使用情况
            return {
                'used_mb': 128.5,
                'total_mb': 512.0,
                'usage_percent': 25.1,
                'avg_key_size': 1024,
            }
            
        except Exception as e:
            logger.error(f"获取内存使用情况失败: {e}")
            return {}
    
    def _get_key_space_size(self) -> int:
        """获取键空间大小"""
        try:
            # 这里可以从Redis中获取键空间大小
            return 1000  # 示例值
            
        except Exception as e:
            logger.error(f"获取键空间大小失败: {e}")
            return 0
    
    def _calculate_throughput(self, performance_data: Dict[str, Any]) -> float:
        """计算吞吐量"""
        try:
            ops_per_second = performance_data.get('ops_per_second', 0)
            return ops_per_second
            
        except Exception as e:
            logger.error(f"计算吞吐量失败: {e}")
            return 0.0


class EnhancedCacheAlert:
    """增强的缓存告警系统"""
    
    def __init__(self):
        self.alert_rules = {
            'hit_rate_low': self._check_hit_rate_alert,
            'response_time_high': self._check_response_time_alert,
            'memory_usage_high': self._check_memory_usage_alert,
            'error_rate_high': self._check_error_rate_alert,
            'connection_failed': self._check_connection_alert,
            'health_score_low': self._check_health_score_alert,
        }
        self.alert_cooldown = 300  # 告警冷却时间（秒）
        self.last_alerts = {}
    
    def check_all_alerts(self) -> List[Dict[str, Any]]:
        """检查所有告警规则"""
        alerts = []
        
        try:
            # 获取当前监控数据
            monitor = EnhancedCacheMonitor()
            stats = monitor.get_comprehensive_stats()
            
            # 检查各种告警规则
            for rule_name, rule_func in self.alert_rules.items():
                try:
                    alert = rule_func(stats)
                    if alert:
                        alerts.append(alert)
                except Exception as e:
                    logger.error(f"检查告警规则失败 {rule_name}: {e}")
            
            # 保存告警到数据库
            for alert in alerts:
                self._save_alert(alert)
            
            return alerts
            
        except Exception as e:
            logger.error(f"检查告警失败: {e}")
            return []
    
    def _check_hit_rate_alert(self, stats: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """检查命中率告警"""
        try:
            hit_rate = stats.get('basic', {}).get('hit_rate', 0)
            threshold = 70  # 最低命中率阈值
            
            if hit_rate < threshold:
                return {
                    'alert_type': 'hit_rate_low',
                    'level': 'warning' if hit_rate >= 50 else 'critical',
                    'message': f'缓存命中率过低: {hit_rate}%',
                    'threshold': threshold,
                    'current_value': hit_rate,
                    'recommendation': '检查缓存策略，增加缓存预热，优化缓存键设计',
                }
            
            return None
            
        except Exception as e:
            logger.error(f"检查命中率告警失败: {e}")
            return None
    
    def _check_response_time_alert(self, stats: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """检查响应时间告警"""
        try:
            response_time = stats.get('performance', {}).get('response_time_avg', 0)
            threshold = 50  # 最大响应时间阈值(ms)
            
            if response_time > threshold:
                return {
                    'alert_type': 'response_time_high',
                    'level': 'warning' if response_time < 100 else 'critical',
                    'message': f'缓存响应时间过长: {response_time}ms',
                    'threshold': threshold,
                    'current_value': response_time,
                    'recommendation': '检查网络连接，优化缓存配置，考虑使用本地缓存',
                }
            
            return None
            
        except Exception as e:
            logger.error(f"检查响应时间告警失败: {e}")
            return None
    
    def _check_memory_usage_alert(self, stats: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """检查内存使用率告警"""
        try:
            memory_usage = stats.get('capacity', {}).get('memory_usage_percent', 0)
            threshold = 85  # 最大内存使用率阈值(%)
            
            if memory_usage > threshold:
                return {
                    'alert_type': 'memory_usage_high',
                    'level': 'warning' if memory_usage < 95 else 'critical',
                    'message': f'缓存内存使用率过高: {memory_usage}%',
                    'threshold': threshold,
                    'current_value': memory_usage,
                    'recommendation': '清理过期缓存，增加内存容量，优化缓存策略',
                }
            
            return None
            
        except Exception as e:
            logger.error(f"检查内存使用率告警失败: {e}")
            return None
    
    def _check_error_rate_alert(self, stats: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """检查错误率告警"""
        try:
            error_rate = stats.get('health', {}).get('error_rate', 0)
            threshold = 5  # 最大错误率阈值(%)
            
            if error_rate > threshold:
                return {
                    'alert_type': 'error_rate_high',
                    'level': 'warning' if error_rate < 10 else 'critical',
                    'message': f'缓存错误率过高: {error_rate}%',
                    'threshold': threshold,
                    'current_value': error_rate,
                    'recommendation': '检查缓存服务状态，检查网络连接，查看错误日志',
                }
            
            return None
            
        except Exception as e:
            logger.error(f"检查错误率告警失败: {e}")
            return None
    
    def _check_connection_alert(self, stats: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """检查连接告警"""
        try:
            connection_health = stats.get('health', {}).get('connection_health', {})
            status = connection_health.get('status', 'unknown')
            
            if status == 'failed':
                return {
                    'alert_type': 'connection_failed',
                    'level': 'critical',
                    'message': '缓存连接失败',
                    'threshold': 'connected',
                    'current_value': status,
                    'recommendation': '检查Redis服务状态，检查网络连接，检查配置',
                }
            
            return None
            
        except Exception as e:
            logger.error(f"检查连接告警失败: {e}")
            return None
    
    def _check_health_score_alert(self, stats: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """检查健康分数告警"""
        try:
            health_score = stats.get('health', {}).get('health_score', 0)
            threshold = 80  # 最低健康分数阈值
            
            if health_score < threshold:
                return {
                    'alert_type': 'health_score_low',
                    'level': 'warning' if health_score >= 60 else 'critical',
                    'message': f'缓存健康分数过低: {health_score}',
                    'threshold': threshold,
                    'current_value': health_score,
                    'recommendation': '检查所有缓存指标，优化缓存配置，检查系统资源',
                }
            
            return None
            
        except Exception as e:
            logger.error(f"检查健康分数告警失败: {e}")
            return None
    
    def _save_alert(self, alert_data: Dict[str, Any]):
        """保存告警到数据库"""
        try:
            # 检查是否在冷却期内
            alert_key = f"{alert_data['alert_type']}_{alert_data['current_value']}"
            now = time.time()
            
            if alert_key in self.last_alerts:
                if now - self.last_alerts[alert_key] < self.alert_cooldown:
                    return  # 在冷却期内，不重复发送告警
            
            # 保存告警
            CacheAlert.objects.create(
                alert_type=alert_data['alert_type'],
                level=alert_data['level'],
                message=alert_data['message'],
                threshold=alert_data['threshold'],
                current_value=alert_data['current_value'],
            )
            
            # 记录发送时间
            self.last_alerts[alert_key] = now
            
            # 发送告警通知
            self._send_alert_notification(alert_data)
            
        except Exception as e:
            logger.error(f"保存告警失败: {e}")
    
    def _send_alert_notification(self, alert_data: Dict[str, Any]):
        """发送告警通知"""
        try:
            # 这里可以集成邮件、短信、钉钉等告警方式
            logger.warning(f"缓存告警: {alert_data}")
            
            # 可以在这里添加具体的告警发送逻辑
            # 比如发送邮件、短信、推送到监控系统等
            
        except Exception as e:
            logger.error(f"发送告警通知失败: {e}")


# 全局实例
enhanced_cache_monitor = EnhancedCacheMonitor()
enhanced_cache_alert = EnhancedCacheAlert()
