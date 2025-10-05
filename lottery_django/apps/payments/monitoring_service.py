"""
系统监控服务
"""
import logging
import time
import psutil
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from django.utils import timezone
from django.db import models, transaction
from django.conf import settings
from django.core.cache import cache
from django.contrib.auth import get_user_model

from .monitoring_models import (
    SystemMetric, AlertRule, Alert, NotificationChannel, 
    AlertNotification, SystemHealth, PerformanceLog
)

User = get_user_model()
logger = logging.getLogger(__name__)


class SystemMonitoringService:
    """系统监控服务"""
    
    def __init__(self):
        self.cache_timeout = 300  # 5分钟缓存
    
    def collect_system_metrics(self) -> Dict[str, Any]:
        """收集系统指标"""
        try:
            metrics = {}
            
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            metrics['cpu'] = {
                'value': cpu_percent,
                'unit': '%',
                'timestamp': timezone.now()
            }
            
            # 内存使用率
            memory = psutil.virtual_memory()
            metrics['memory'] = {
                'value': memory.percent,
                'unit': '%',
                'timestamp': timezone.now()
            }
            
            # 磁盘使用率
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            metrics['disk'] = {
                'value': disk_percent,
                'unit': '%',
                'timestamp': timezone.now()
            }
            
            # 网络流量
            network = psutil.net_io_counters()
            metrics['network'] = {
                'bytes_sent': network.bytes_sent,
                'bytes_recv': network.bytes_recv,
                'packets_sent': network.packets_sent,
                'packets_recv': network.packets_recv,
                'timestamp': timezone.now()
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"收集系统指标失败: {e}")
            return {}
    
    def save_metrics(self, metrics: Dict[str, Any], server_name: str = 'default'):
        """保存指标到数据库"""
        try:
            with transaction.atomic():
                for metric_name, metric_data in metrics.items():
                    if isinstance(metric_data, dict) and 'value' in metric_data:
                        SystemMetric.objects.create(
                            metric_name=metric_name,
                            metric_type=metric_name,
                            value=metric_data['value'],
                            unit=metric_data.get('unit', '%'),
                            server_name=server_name,
                            timestamp=metric_data.get('timestamp', timezone.now())
                        )
                        
        except Exception as e:
            logger.error(f"保存指标失败: {e}")
    
    def check_alert_rules(self) -> List[Alert]:
        """检查告警规则"""
        try:
            new_alerts = []
            active_rules = AlertRule.objects.filter(is_active=True)
            
            for rule in active_rules:
                # 获取最近的指标值
                recent_metrics = SystemMetric.objects.filter(
                    metric_name=rule.metric_name,
                    timestamp__gte=timezone.now() - timedelta(minutes=5)
                ).order_by('-timestamp')
                
                if not recent_metrics.exists():
                    continue
                
                latest_metric = recent_metrics.first()
                
                # 检查是否满足告警条件
                if self._evaluate_condition(
                    latest_metric.value, 
                    rule.condition, 
                    rule.threshold
                ):
                    # 检查是否已有活跃告警
                    existing_alert = Alert.objects.filter(
                        rule=rule,
                        status__in=['firing', 'acknowledged'],
                        started_at__gte=timezone.now() - timedelta(hours=1)
                    ).first()
                    
                    if not existing_alert:
                        # 创建新告警
                        alert = Alert.objects.create(
                            rule=rule,
                            metric_name=rule.metric_name,
                            current_value=latest_metric.value,
                            threshold=rule.threshold,
                            severity=rule.severity,
                            message=f"{rule.name}: {rule.metric_name} {rule.condition} {rule.threshold}",
                            started_at=timezone.now()
                        )
                        new_alerts.append(alert)
                        
                        # 发送通知
                        self._send_alert_notifications(alert)
            
            return new_alerts
            
        except Exception as e:
            logger.error(f"检查告警规则失败: {e}")
            return []
    
    def _evaluate_condition(self, value: float, condition: str, threshold: float) -> bool:
        """评估告警条件"""
        if condition == 'gt':
            return value > threshold
        elif condition == 'gte':
            return value >= threshold
        elif condition == 'lt':
            return value < threshold
        elif condition == 'lte':
            return value <= threshold
        elif condition == 'eq':
            return value == threshold
        elif condition == 'ne':
            return value != threshold
        return False
    
    def _send_alert_notifications(self, alert: Alert):
        """发送告警通知"""
        try:
            active_channels = NotificationChannel.objects.filter(is_active=True)
            
            for channel in active_channels:
                notification = AlertNotification.objects.create(
                    alert=alert,
                    channel=channel,
                    message=self._format_alert_message(alert)
                )
                
                # 异步发送通知
                self._send_notification_async(notification)
                
        except Exception as e:
            logger.error(f"发送告警通知失败: {e}")
    
    def _format_alert_message(self, alert: Alert) -> str:
        """格式化告警消息"""
        return f"""
告警: {alert.rule.name}
指标: {alert.metric_name}
当前值: {alert.current_value}
阈值: {alert.threshold}
严重程度: {alert.severity}
时间: {alert.started_at}
        """.strip()
    
    def _send_notification_async(self, notification: AlertNotification):
        """异步发送通知"""
        try:
            if notification.channel.channel_type == 'email':
                self._send_email_notification(notification)
            elif notification.channel.channel_type == 'webhook':
                self._send_webhook_notification(notification)
            elif notification.channel.channel_type == 'slack':
                self._send_slack_notification(notification)
            # 可以添加更多通知渠道
            
            notification.status = 'sent'
            notification.sent_at = timezone.now()
            notification.save()
            
        except Exception as e:
            logger.error(f"发送通知失败: {e}")
            notification.status = 'failed'
            notification.error_message = str(e)
            notification.save()
    
    def _send_email_notification(self, notification: AlertNotification):
        """发送邮件通知"""
        # TODO: 实现邮件发送逻辑
        logger.info(f"发送邮件通知: {notification.message}")
    
    def _send_webhook_notification(self, notification: AlertNotification):
        """发送Webhook通知"""
        try:
            webhook_url = notification.channel.config.get('url')
            if webhook_url:
                payload = {
                    'alert': {
                        'id': str(notification.alert.id),
                        'rule': notification.alert.rule.name,
                        'message': notification.message,
                        'severity': notification.alert.severity,
                        'timestamp': notification.alert.started_at.isoformat()
                    }
                }
                
                response = requests.post(
                    webhook_url,
                    json=payload,
                    timeout=10
                )
                response.raise_for_status()
                
        except Exception as e:
            logger.error(f"发送Webhook通知失败: {e}")
            raise
    
    def _send_slack_notification(self, notification: AlertNotification):
        """发送Slack通知"""
        try:
            webhook_url = notification.channel.config.get('webhook_url')
            if webhook_url:
                payload = {
                    'text': f"🚨 系统告警: {notification.alert.rule.name}",
                    'attachments': [{
                        'color': self._get_severity_color(notification.alert.severity),
                        'fields': [
                            {'title': '指标', 'value': notification.alert.metric_name, 'short': True},
                            {'title': '当前值', 'value': str(notification.alert.current_value), 'short': True},
                            {'title': '阈值', 'value': str(notification.alert.threshold), 'short': True},
                            {'title': '严重程度', 'value': notification.alert.severity, 'short': True},
                        ]
                    }]
                }
                
                response = requests.post(
                    webhook_url,
                    json=payload,
                    timeout=10
                )
                response.raise_for_status()
                
        except Exception as e:
            logger.error(f"发送Slack通知失败: {e}")
            raise
    
    def _get_severity_color(self, severity: str) -> str:
        """获取严重程度对应的颜色"""
        color_map = {
            'low': 'good',
            'medium': 'warning',
            'high': 'danger',
            'critical': '#ff0000'
        }
        return color_map.get(severity, 'warning')
    
    def get_system_health(self) -> Dict[str, Any]:
        """获取系统健康状态"""
        try:
            health_status = {}
            
            # 检查数据库连接
            try:
                from django.db import connection
                connection.ensure_connection()
                health_status['database'] = 'healthy'
            except Exception:
                health_status['database'] = 'unhealthy'
            
            # 检查Redis连接
            try:
                cache.get('health_check')
                health_status['cache'] = 'healthy'
            except Exception:
                health_status['cache'] = 'unhealthy'
            
            # 检查系统资源
            cpu_percent = psutil.cpu_percent()
            memory_percent = psutil.virtual_memory().percent
            disk_percent = psutil.disk_usage('/').percent
            
            if cpu_percent > 90:
                health_status['cpu'] = 'unhealthy'
            elif cpu_percent > 70:
                health_status['cpu'] = 'degraded'
            else:
                health_status['cpu'] = 'healthy'
            
            if memory_percent > 90:
                health_status['memory'] = 'unhealthy'
            elif memory_percent > 80:
                health_status['memory'] = 'degraded'
            else:
                health_status['memory'] = 'healthy'
            
            if disk_percent > 90:
                health_status['disk'] = 'unhealthy'
            elif disk_percent > 80:
                health_status['disk'] = 'degraded'
            else:
                health_status['disk'] = 'healthy'
            
            return health_status
            
        except Exception as e:
            logger.error(f"获取系统健康状态失败: {e}")
            return {'error': str(e)}
    
    def log_performance(self, request, response, response_time):
        """记录性能日志"""
        try:
            PerformanceLog.objects.create(
                request_id=getattr(request, 'id', ''),
                endpoint=request.path,
                method=request.method,
                response_time=response_time,
                status_code=response.status_code,
                user_id=request.user if hasattr(request, 'user') and request.user.is_authenticated else None,
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                request_size=len(request.body) if hasattr(request, 'body') else 0,
                response_size=len(response.content) if hasattr(response, 'content') else 0
            )
        except Exception as e:
            logger.error(f"记录性能日志失败: {e}")
    
    def _get_client_ip(self, request):
        """获取客户端IP"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def get_metrics_summary(self, hours: int = 24) -> Dict[str, Any]:
        """获取指标摘要"""
        try:
            since = timezone.now() - timedelta(hours=hours)
            
            # 获取各种指标的平均值
            cpu_avg = SystemMetric.objects.filter(
                metric_name='cpu',
                timestamp__gte=since
            ).aggregate(avg=models.Avg('value'))['avg'] or 0
            
            memory_avg = SystemMetric.objects.filter(
                metric_name='memory',
                timestamp__gte=since
            ).aggregate(avg=models.Avg('value'))['avg'] or 0
            
            disk_avg = SystemMetric.objects.filter(
                metric_name='disk',
                timestamp__gte=since
            ).aggregate(avg=models.Avg('value'))['avg'] or 0
            
            # 获取活跃告警数量
            active_alerts = Alert.objects.filter(
                status__in=['firing', 'acknowledged'],
                started_at__gte=since
            ).count()
            
            # 获取性能统计
            performance_stats = PerformanceLog.objects.filter(
                created_at__gte=since
            ).aggregate(
                avg_response_time=models.Avg('response_time'),
                max_response_time=models.Max('response_time'),
                total_requests=models.Count('id')
            )
            
            return {
                'cpu_avg': round(cpu_avg, 2),
                'memory_avg': round(memory_avg, 2),
                'disk_avg': round(disk_avg, 2),
                'active_alerts': active_alerts,
                'avg_response_time': round(performance_stats['avg_response_time'] or 0, 2),
                'max_response_time': round(performance_stats['max_response_time'] or 0, 2),
                'total_requests': performance_stats['total_requests'] or 0
            }
            
        except Exception as e:
            logger.error(f"获取指标摘要失败: {e}")
            return {}


# 全局监控服务实例
monitoring_service = SystemMonitoringService()
