"""
WebSocket推送监控
"""
import logging
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from django.utils import timezone
from django.db import models

from .pushers import push_manager, PushType, PushPriority
from .services import websocket_push_service, realtime_data_service

logger = logging.getLogger('lottery_django.websocket')


@dataclass
class PushMetrics:
    """推送指标"""
    timestamp: datetime
    total_pushes: int
    successful_pushes: int
    failed_pushes: int
    queue_size: int
    avg_response_time: float
    error_rate: float


class PushMonitor:
    """推送监控器"""
    
    def __init__(self):
        self.metrics_history: List[PushMetrics] = []
        self.max_history_size = 1000
        self.is_monitoring = False
        self.monitor_task = None
        self.alert_thresholds = {
            'error_rate': 0.1,  # 10%错误率告警
            'queue_size': 100,  # 队列大小告警
            'response_time': 5.0,  # 响应时间告警（秒）
            'failed_pushes': 10  # 失败推送数量告警
        }
        self.alerts_sent = set()  # 已发送的告警
    
    async def start_monitoring(self):
        """启动监控"""
        if not self.is_monitoring:
            self.is_monitoring = True
            self.monitor_task = asyncio.create_task(self._monitoring_loop())
            logger.info("推送监控已启动")
    
    async def stop_monitoring(self):
        """停止监控"""
        if self.is_monitoring:
            self.is_monitoring = False
            if self.monitor_task:
                self.monitor_task.cancel()
            logger.info("推送监控已停止")
    
    async def _monitoring_loop(self):
        """监控循环"""
        while self.is_monitoring:
            try:
                # 收集指标
                metrics = await self._collect_metrics()
                
                # 存储指标
                self._store_metrics(metrics)
                
                # 检查告警
                await self._check_alerts(metrics)
                
                # 等待下次检查
                await asyncio.sleep(30)  # 每30秒检查一次
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"监控循环异常: {e}")
                await asyncio.sleep(60)  # 出错时等待更长时间
    
    async def _collect_metrics(self) -> PushMetrics:
        """收集推送指标"""
        try:
            # 获取推送统计
            stats = push_manager.get_all_stats()
            
            # 计算总指标
            total_pushes = 0
            successful_pushes = 0
            failed_pushes = 0
            queue_size = 0
            
            for pusher_stats in stats['pushers'].values():
                total_pushes += pusher_stats['total_pushes']
                successful_pushes += pusher_stats['successful_pushes']
                failed_pushes += pusher_stats['failed_pushes']
                queue_size += pusher_stats['queue_size']
            
            # 计算错误率
            error_rate = failed_pushes / total_pushes if total_pushes > 0 else 0
            
            # 计算平均响应时间（模拟）
            avg_response_time = 0.5  # 这里应该从实际数据计算
            
            return PushMetrics(
                timestamp=timezone.now(),
                total_pushes=total_pushes,
                successful_pushes=successful_pushes,
                failed_pushes=failed_pushes,
                queue_size=queue_size,
                avg_response_time=avg_response_time,
                error_rate=error_rate
            )
            
        except Exception as e:
            logger.error(f"收集指标失败: {e}")
            return PushMetrics(
                timestamp=timezone.now(),
                total_pushes=0,
                successful_pushes=0,
                failed_pushes=0,
                queue_size=0,
                avg_response_time=0,
                error_rate=0
            )
    
    def _store_metrics(self, metrics: PushMetrics):
        """存储指标"""
        try:
            self.metrics_history.append(metrics)
            
            # 限制历史记录大小
            if len(self.metrics_history) > self.max_history_size:
                self.metrics_history = self.metrics_history[-self.max_history_size:]
                
        except Exception as e:
            logger.error(f"存储指标失败: {e}")
    
    async def _check_alerts(self, metrics: PushMetrics):
        """检查告警"""
        try:
            alerts = []
            
            # 检查错误率
            if metrics.error_rate > self.alert_thresholds['error_rate']:
                alert_key = f"error_rate_{metrics.timestamp.date()}"
                if alert_key not in self.alerts_sent:
                    alerts.append({
                        'type': 'error_rate_high',
                        'message': f'推送错误率过高: {metrics.error_rate:.2%}',
                        'value': metrics.error_rate,
                        'threshold': self.alert_thresholds['error_rate']
                    })
                    self.alerts_sent.add(alert_key)
            
            # 检查队列大小
            if metrics.queue_size > self.alert_thresholds['queue_size']:
                alert_key = f"queue_size_{metrics.timestamp.date()}"
                if alert_key not in self.alerts_sent:
                    alerts.append({
                        'type': 'queue_size_high',
                        'message': f'推送队列积压: {metrics.queue_size}',
                        'value': metrics.queue_size,
                        'threshold': self.alert_thresholds['queue_size']
                    })
                    self.alerts_sent.add(alert_key)
            
            # 检查响应时间
            if metrics.avg_response_time > self.alert_thresholds['response_time']:
                alert_key = f"response_time_{metrics.timestamp.date()}"
                if alert_key not in self.alerts_sent:
                    alerts.append({
                        'type': 'response_time_high',
                        'message': f'推送响应时间过长: {metrics.avg_response_time:.2f}s',
                        'value': metrics.avg_response_time,
                        'threshold': self.alert_thresholds['response_time']
                    })
                    self.alerts_sent.add(alert_key)
            
            # 检查失败推送数量
            if metrics.failed_pushes > self.alert_thresholds['failed_pushes']:
                alert_key = f"failed_pushes_{metrics.timestamp.date()}"
                if alert_key not in self.alerts_sent:
                    alerts.append({
                        'type': 'failed_pushes_high',
                        'message': f'推送失败数量过多: {metrics.failed_pushes}',
                        'value': metrics.failed_pushes,
                        'threshold': self.alert_thresholds['failed_pushes']
                    })
                    self.alerts_sent.add(alert_key)
            
            # 发送告警
            for alert in alerts:
                await self._send_alert(alert)
                
        except Exception as e:
            logger.error(f"检查告警失败: {e}")
    
    async def _send_alert(self, alert: Dict[str, Any]):
        """发送告警"""
        try:
            # 发送系统告警
            await realtime_data_service.send_system_alert(
                title=f"推送监控告警: {alert['type']}",
                content=alert['message'],
                alert_type='warning'
            )
            
            logger.warning(f"推送告警已发送: {alert['type']} - {alert['message']}")
            
        except Exception as e:
            logger.error(f"发送告警失败: {e}")
    
    def get_current_metrics(self) -> Optional[PushMetrics]:
        """获取当前指标"""
        if self.metrics_history:
            return self.metrics_history[-1]
        return None
    
    def get_metrics_history(self, hours: int = 24) -> List[PushMetrics]:
        """获取历史指标"""
        try:
            cutoff_time = timezone.now() - timedelta(hours=hours)
            return [
                metrics for metrics in self.metrics_history
                if metrics.timestamp >= cutoff_time
            ]
        except Exception as e:
            logger.error(f"获取历史指标失败: {e}")
            return []
    
    def get_metrics_summary(self, hours: int = 24) -> Dict[str, Any]:
        """获取指标摘要"""
        try:
            history = self.get_metrics_history(hours)
            if not history:
                return {
                    'total_pushes': 0,
                    'successful_pushes': 0,
                    'failed_pushes': 0,
                    'avg_error_rate': 0,
                    'max_queue_size': 0,
                    'avg_response_time': 0,
                    'period_hours': hours
                }
            
            total_pushes = sum(m.total_pushes for m in history)
            successful_pushes = sum(m.successful_pushes for m in history)
            failed_pushes = sum(m.failed_pushes for m in history)
            avg_error_rate = sum(m.error_rate for m in history) / len(history)
            max_queue_size = max(m.queue_size for m in history)
            avg_response_time = sum(m.avg_response_time for m in history) / len(history)
            
            return {
                'total_pushes': total_pushes,
                'successful_pushes': successful_pushes,
                'failed_pushes': failed_pushes,
                'avg_error_rate': avg_error_rate,
                'max_queue_size': max_queue_size,
                'avg_response_time': avg_response_time,
                'period_hours': hours,
                'data_points': len(history)
            }
            
        except Exception as e:
            logger.error(f"获取指标摘要失败: {e}")
            return {}
    
    def set_alert_threshold(self, alert_type: str, threshold: float):
        """设置告警阈值"""
        if alert_type in self.alert_thresholds:
            self.alert_thresholds[alert_type] = threshold
            logger.info(f"告警阈值已更新: {alert_type} = {threshold}")
        else:
            logger.warning(f"未知的告警类型: {alert_type}")
    
    def clear_alerts(self):
        """清除已发送的告警记录"""
        self.alerts_sent.clear()
        logger.info("告警记录已清除")


class ConnectionMonitor:
    """连接监控器"""
    
    def __init__(self):
        self.connection_stats = {
            'total_connections': 0,
            'active_connections': 0,
            'total_users': 0,
            'active_users': 0,
            'connection_history': []
        }
        self.is_monitoring = False
        self.monitor_task = None
    
    async def start_monitoring(self):
        """启动连接监控"""
        if not self.is_monitoring:
            self.is_monitoring = True
            self.monitor_task = asyncio.create_task(self._connection_monitoring_loop())
            logger.info("连接监控已启动")
    
    async def stop_monitoring(self):
        """停止连接监控"""
        if self.is_monitoring:
            self.is_monitoring = False
            if self.monitor_task:
                self.monitor_task.cancel()
            logger.info("连接监控已停止")
    
    async def _connection_monitoring_loop(self):
        """连接监控循环"""
        while self.is_monitoring:
            try:
                # 收集连接统计
                await self._collect_connection_stats()
                
                # 等待下次检查
                await asyncio.sleep(60)  # 每分钟检查一次
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"连接监控循环异常: {e}")
                await asyncio.sleep(60)
    
    async def _collect_connection_stats(self):
        """收集连接统计"""
        try:
            # 这里应该从连接管理器获取实际统计
            # 暂时使用模拟数据
            stats = {
                'timestamp': timezone.now(),
                'total_connections': 100,
                'active_connections': 85,
                'total_users': 50,
                'active_users': 45
            }
            
            # 更新统计
            self.connection_stats.update(stats)
            
            # 添加到历史记录
            self.connection_stats['connection_history'].append(stats)
            
            # 限制历史记录大小
            if len(self.connection_stats['connection_history']) > 1000:
                self.connection_stats['connection_history'] = \
                    self.connection_stats['connection_history'][-1000:]
                
        except Exception as e:
            logger.error(f"收集连接统计失败: {e}")
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """获取连接统计"""
        return self.connection_stats.copy()
    
    def get_connection_summary(self, hours: int = 24) -> Dict[str, Any]:
        """获取连接摘要"""
        try:
            cutoff_time = timezone.now() - timedelta(hours=hours)
            history = [
                stats for stats in self.connection_stats['connection_history']
                if stats['timestamp'] >= cutoff_time
            ]
            
            if not history:
                return {
                    'avg_active_connections': 0,
                    'max_active_connections': 0,
                    'avg_active_users': 0,
                    'max_active_users': 0,
                    'period_hours': hours
                }
            
            avg_active_connections = sum(s['active_connections'] for s in history) / len(history)
            max_active_connections = max(s['active_connections'] for s in history)
            avg_active_users = sum(s['active_users'] for s in history) / len(history)
            max_active_users = max(s['active_users'] for s in history)
            
            return {
                'avg_active_connections': avg_active_connections,
                'max_active_connections': max_active_connections,
                'avg_active_users': avg_active_users,
                'max_active_users': max_active_users,
                'period_hours': hours,
                'data_points': len(history)
            }
            
        except Exception as e:
            logger.error(f"获取连接摘要失败: {e}")
            return {}


class WebSocketMonitoringService:
    """WebSocket监控服务"""
    
    def __init__(self):
        self.push_monitor = PushMonitor()
        self.connection_monitor = ConnectionMonitor()
        self.is_running = False
    
    async def start(self):
        """启动监控服务"""
        if not self.is_running:
            self.is_running = True
            await self.push_monitor.start_monitoring()
            await self.connection_monitor.start_monitoring()
            logger.info("WebSocket监控服务已启动")
    
    async def stop(self):
        """停止监控服务"""
        if self.is_running:
            self.is_running = False
            await self.push_monitor.stop_monitoring()
            await self.connection_monitor.stop_monitoring()
            logger.info("WebSocket监控服务已停止")
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        """获取监控状态"""
        return {
            'is_running': self.is_running,
            'push_monitoring': self.push_monitor.is_monitoring,
            'connection_monitoring': self.connection_monitor.is_monitoring,
            'timestamp': timezone.now().isoformat()
        }
    
    def get_comprehensive_report(self, hours: int = 24) -> Dict[str, Any]:
        """获取综合报告"""
        try:
            push_summary = self.push_monitor.get_metrics_summary(hours)
            connection_summary = self.connection_monitor.get_connection_summary(hours)
            
            return {
                'period_hours': hours,
                'timestamp': timezone.now().isoformat(),
                'push_metrics': push_summary,
                'connection_metrics': connection_summary,
                'monitoring_status': self.get_monitoring_status()
            }
            
        except Exception as e:
            logger.error(f"获取综合报告失败: {e}")
            return {}


# 全局监控服务实例
websocket_monitoring_service = WebSocketMonitoringService()
