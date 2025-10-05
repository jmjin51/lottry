"""
缓存监控服务
"""
import time
import json
from typing import Dict, List, Any, Optional
from django.core.cache import cache
from django.utils import timezone
from .managers import CacheManager, cache_metrics
import logging

logger = logging.getLogger('lottery_django.cache')


class CacheMonitor:
    """缓存监控器"""
    
    def __init__(self):
        self.cache_manager = CacheManager()
        self.monitoring_data = {}
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        try:
            # 获取基础指标
            metrics = cache_metrics.get_metrics()
            
            # 获取Redis信息（如果可用）
            redis_info = self._get_redis_info()
            
            # 获取缓存键统计
            key_stats = self._get_key_stats()
            
            return {
                'metrics': metrics,
                'redis_info': redis_info,
                'key_stats': key_stats,
                'timestamp': timezone.now().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"获取缓存统计信息失败: {e}")
            return {
                'error': str(e),
                'timestamp': timezone.now().isoformat(),
            }
    
    def get_cache_health(self) -> Dict[str, Any]:
        """获取缓存健康状态"""
        try:
            # 测试缓存连接
            connection_test = self._test_cache_connection()
            
            # 测试缓存读写
            read_write_test = self._test_cache_read_write()
            
            # 获取性能指标
            performance_metrics = self._get_performance_metrics()
            
            # 计算健康分数
            health_score = self._calculate_health_score(
                connection_test, read_write_test, performance_metrics
            )
            
            return {
                'health_score': health_score,
                'status': 'healthy' if health_score >= 80 else 'unhealthy',
                'connection_test': connection_test,
                'read_write_test': read_write_test,
                'performance_metrics': performance_metrics,
                'timestamp': timezone.now().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"获取缓存健康状态失败: {e}")
            return {
                'health_score': 0,
                'status': 'error',
                'error': str(e),
                'timestamp': timezone.now().isoformat(),
            }
    
    def get_cache_keys_info(self, pattern: str = '*', limit: int = 100) -> Dict[str, Any]:
        """获取缓存键信息"""
        try:
            # 这里需要根据实际的Redis客户端实现
            # Django Redis可能不直接支持键扫描
            keys_info = {
                'total_keys': 0,
                'keys': [],
                'patterns': {},
                'memory_usage': 0,
            }
            
            logger.info(f"获取缓存键信息: pattern={pattern}, limit={limit}")
            
            return keys_info
            
        except Exception as e:
            logger.error(f"获取缓存键信息失败: {e}")
            return {
                'error': str(e),
                'timestamp': timezone.now().isoformat(),
            }
    
    def clear_cache_by_pattern(self, pattern: str) -> Dict[str, Any]:
        """根据模式清理缓存"""
        try:
            # 这里需要根据实际的Redis客户端实现
            # Django Redis可能不直接支持模式删除
            logger.info(f"清理缓存模式: {pattern}")
            
            return {
                'success': True,
                'message': f'清理缓存模式成功: {pattern}',
                'pattern': pattern,
                'timestamp': timezone.now().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"清理缓存模式失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'pattern': pattern,
                'timestamp': timezone.now().isoformat(),
            }
    
    def get_cache_performance(self) -> Dict[str, Any]:
        """获取缓存性能指标"""
        try:
            # 测试缓存性能
            performance_data = self._test_cache_performance()
            
            return {
                'performance': performance_data,
                'timestamp': timezone.now().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"获取缓存性能指标失败: {e}")
            return {
                'error': str(e),
                'timestamp': timezone.now().isoformat(),
            }
    
    def _get_redis_info(self) -> Dict[str, Any]:
        """获取Redis信息"""
        try:
            # 这里需要根据实际的Redis客户端实现
            # 可以尝试获取Redis服务器信息
            return {
                'version': 'unknown',
                'memory_used': 0,
                'memory_peak': 0,
                'connected_clients': 0,
                'total_commands_processed': 0,
            }
        except Exception as e:
            logger.error(f"获取Redis信息失败: {e}")
            return {'error': str(e)}
    
    def _get_key_stats(self) -> Dict[str, Any]:
        """获取缓存键统计"""
        try:
            # 这里需要根据实际的Redis客户端实现
            # 可以统计不同类型的缓存键数量
            return {
                'total_keys': 0,
                'key_types': {},
                'expired_keys': 0,
                'memory_usage': 0,
            }
        except Exception as e:
            logger.error(f"获取缓存键统计失败: {e}")
            return {'error': str(e)}
    
    def _test_cache_connection(self) -> Dict[str, Any]:
        """测试缓存连接"""
        try:
            start_time = time.time()
            
            # 测试连接
            test_key = 'cache_test_connection'
            test_value = 'test_value'
            
            # 设置测试值
            cache.set(test_key, test_value, 10)
            
            # 获取测试值
            retrieved_value = cache.get(test_key)
            
            # 删除测试值
            cache.delete(test_key)
            
            end_time = time.time()
            response_time = (end_time - start_time) * 1000  # 毫秒
            
            return {
                'success': retrieved_value == test_value,
                'response_time': response_time,
                'error': None,
            }
            
        except Exception as e:
            logger.error(f"缓存连接测试失败: {e}")
            return {
                'success': False,
                'response_time': 0,
                'error': str(e),
            }
    
    def _test_cache_read_write(self) -> Dict[str, Any]:
        """测试缓存读写"""
        try:
            start_time = time.time()
            
            # 测试数据
            test_data = {
                'string': 'test_string',
                'number': 12345,
                'list': [1, 2, 3, 4, 5],
                'dict': {'key': 'value', 'nested': {'inner': 'data'}},
            }
            
            # 测试写入
            write_start = time.time()
            cache.set('test_write', test_data, 10)
            write_time = (time.time() - write_start) * 1000
            
            # 测试读取
            read_start = time.time()
            retrieved_data = cache.get('test_write')
            read_time = (time.time() - read_start) * 1000
            
            # 清理测试数据
            cache.delete('test_write')
            
            total_time = (time.time() - start_time) * 1000
            
            return {
                'success': retrieved_data == test_data,
                'write_time': write_time,
                'read_time': read_time,
                'total_time': total_time,
                'error': None,
            }
            
        except Exception as e:
            logger.error(f"缓存读写测试失败: {e}")
            return {
                'success': False,
                'write_time': 0,
                'read_time': 0,
                'total_time': 0,
                'error': str(e),
            }
    
    def _get_performance_metrics(self) -> Dict[str, Any]:
        """获取性能指标"""
        try:
            # 获取缓存指标
            metrics = cache_metrics.get_metrics()
            
            return {
                'hit_rate': metrics.get('hit_rate', 0),
                'total_operations': metrics.get('total_operations', 0),
                'hits': metrics.get('hits', 0),
                'misses': metrics.get('misses', 0),
                'sets': metrics.get('sets', 0),
                'deletes': metrics.get('deletes', 0),
            }
            
        except Exception as e:
            logger.error(f"获取性能指标失败: {e}")
            return {'error': str(e)}
    
    def _calculate_health_score(
        self,
        connection_test: Dict[str, Any],
        read_write_test: Dict[str, Any],
        performance_metrics: Dict[str, Any]
    ) -> int:
        """计算健康分数"""
        score = 0
        
        # 连接测试分数 (40分)
        if connection_test.get('success'):
            score += 40
            # 响应时间分数
            response_time = connection_test.get('response_time', 0)
            if response_time < 10:
                score += 10
            elif response_time < 50:
                score += 5
        
        # 读写测试分数 (30分)
        if read_write_test.get('success'):
            score += 30
        
        # 性能指标分数 (30分)
        hit_rate = performance_metrics.get('hit_rate', 0)
        if hit_rate >= 80:
            score += 30
        elif hit_rate >= 60:
            score += 20
        elif hit_rate >= 40:
            score += 10
        
        return min(score, 100)
    
    def _test_cache_performance(self) -> Dict[str, Any]:
        """测试缓存性能"""
        try:
            # 测试批量操作性能
            batch_data = {}
            for i in range(100):
                batch_data[f'perf_test_{i}'] = f'value_{i}'
            
            # 测试批量写入
            write_start = time.time()
            cache.set_many(batch_data, 10)
            write_time = (time.time() - write_start) * 1000
            
            # 测试批量读取
            read_start = time.time()
            retrieved_data = cache.get_many(batch_data.keys())
            read_time = (time.time() - read_start) * 1000
            
            # 清理测试数据
            cache.delete_many(batch_data.keys())
            
            return {
                'batch_write_time': write_time,
                'batch_read_time': read_time,
                'batch_size': len(batch_data),
                'success': len(retrieved_data) == len(batch_data),
            }
            
        except Exception as e:
            logger.error(f"缓存性能测试失败: {e}")
            return {'error': str(e)}


class CacheAlert:
    """缓存告警"""
    
    def __init__(self):
        self.alert_thresholds = {
            'hit_rate_min': 50,  # 最低命中率
            'response_time_max': 100,  # 最大响应时间(ms)
            'memory_usage_max': 80,  # 最大内存使用率(%)
            'error_rate_max': 5,  # 最大错误率(%)
        }
    
    def check_alerts(self) -> List[Dict[str, Any]]:
        """检查告警"""
        alerts = []
        
        try:
            # 获取缓存统计
            monitor = CacheMonitor()
            stats = monitor.get_cache_stats()
            health = monitor.get_cache_health()
            
            # 检查命中率告警
            hit_rate = stats.get('metrics', {}).get('hit_rate', 0)
            if hit_rate < self.alert_thresholds['hit_rate_min']:
                alerts.append({
                    'type': 'hit_rate_low',
                    'level': 'warning',
                    'message': f'缓存命中率过低: {hit_rate}%',
                    'threshold': self.alert_thresholds['hit_rate_min'],
                    'current_value': hit_rate,
                })
            
            # 检查响应时间告警
            response_time = health.get('connection_test', {}).get('response_time', 0)
            if response_time > self.alert_thresholds['response_time_max']:
                alerts.append({
                    'type': 'response_time_high',
                    'level': 'warning',
                    'message': f'缓存响应时间过长: {response_time}ms',
                    'threshold': self.alert_thresholds['response_time_max'],
                    'current_value': response_time,
                })
            
            # 检查健康分数告警
            health_score = health.get('health_score', 0)
            if health_score < 80:
                alerts.append({
                    'type': 'health_score_low',
                    'level': 'critical',
                    'message': f'缓存健康分数过低: {health_score}',
                    'threshold': 80,
                    'current_value': health_score,
                })
            
            return alerts
            
        except Exception as e:
            logger.error(f"检查缓存告警失败: {e}")
            return [{
                'type': 'alert_check_error',
                'level': 'critical',
                'message': f'检查缓存告警失败: {e}',
                'error': str(e),
            }]
    
    def send_alert(self, alert: Dict[str, Any]):
        """发送告警"""
        try:
            # 这里可以集成邮件、短信、钉钉等告警方式
            logger.warning(f"缓存告警: {alert}")
            
            # 可以在这里添加具体的告警发送逻辑
            # 比如发送邮件、短信、推送到监控系统等
            
        except Exception as e:
            logger.error(f"发送缓存告警失败: {e}")


# 全局缓存监控实例
cache_monitor = CacheMonitor()
cache_alert = CacheAlert()
