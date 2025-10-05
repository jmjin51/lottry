"""
错误监控模块
提供错误监控和异常处理功能
"""
import logging
import traceback
import json
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from datetime import datetime, timedelta
from django.db import models
import threading
from collections import defaultdict, deque
from .models import ErrorLog

logger = logging.getLogger('lottery_django.monitoring')


# ErrorLog模型已移动到models.py中


class ErrorMonitor:
    """错误监控器"""
    
    def __init__(self):
        self.error_counts = defaultdict(int)
        self.error_patterns = defaultdict(int)
        self.recent_errors = deque(maxlen=1000)  # 最近1000个错误
        self._lock = threading.Lock()
        
        # 错误阈值配置
        self.thresholds = {
            'critical_per_hour': 10,
            'high_per_hour': 50,
            'medium_per_hour': 100,
            'same_error_per_hour': 20,
            'same_user_per_hour': 30,
            'same_ip_per_hour': 50
        }
    
    def log_error(self, error_type, severity, error_message, error_traceback=None,
                  request_path=None, request_method=None, user_id=None, ip_address=None,
                  user_agent=None, request_data=None, response_status=None, additional_info=None):
        """记录错误"""
        try:
            with self._lock:
                # 创建错误日志记录
                error_log = ErrorLog.objects.create(
                    error_type=error_type,
                    severity=severity,
                    error_message=error_message,
                    error_traceback=error_traceback or '',
                    request_path=request_path or '',
                    request_method=request_method or '',
                    user_id=user_id,
                    ip_address=ip_address,
                    user_agent=user_agent or '',
                    request_data=request_data,
                    response_status=response_status,
                    additional_info=additional_info
                )
                
                # 更新错误计数
                self.error_counts[severity] += 1
                
                # 记录错误模式
                error_pattern = self._extract_error_pattern(error_message)
                self.error_patterns[error_pattern] += 1
                
                # 添加到最近错误列表
                self.recent_errors.append({
                    'id': error_log.id,
                    'error_type': error_type,
                    'severity': severity,
                    'error_message': error_message,
                    'timestamp': error_log.timestamp.isoformat(),
                    'user_id': user_id,
                    'ip_address': ip_address
                })
                
                # 检查是否需要告警
                self._check_alerts(error_log)
                
                logger.error(f"错误已记录: {error_type} - {severity} - {error_message}")
                return error_log
                
        except Exception as e:
            logger.error(f"记录错误失败: {e}")
            return None
    
    def _extract_error_pattern(self, error_message):
        """提取错误模式"""
        # 简单的错误模式提取，可以根据需要扩展
        if 'DatabaseError' in error_message:
            return 'DatabaseError'
        elif 'ValidationError' in error_message:
            return 'ValidationError'
        elif 'PermissionDenied' in error_message:
            return 'PermissionDenied'
        elif 'TimeoutError' in error_message:
            return 'TimeoutError'
        elif 'ConnectionError' in error_message:
            return 'ConnectionError'
        else:
            # 返回错误消息的前50个字符作为模式
            return error_message[:50]
    
    def _check_alerts(self, error_log):
        """检查告警条件"""
        try:
            current_time = timezone.now()
            hour_ago = current_time - timedelta(hours=1)
            
            # 检查严重错误数量
            critical_count = ErrorLog.objects.filter(
                severity='critical',
                timestamp__gte=hour_ago
            ).count()
            
            if critical_count >= self.thresholds['critical_per_hour']:
                self._send_alert('critical_errors', {
                    'count': critical_count,
                    'threshold': self.thresholds['critical_per_hour'],
                    'message': f'严重错误数量超过阈值: {critical_count}/{self.thresholds["critical_per_hour"]}'
                })
            
            # 检查相同错误模式
            error_pattern = self._extract_error_pattern(error_log.error_message)
            pattern_count = ErrorLog.objects.filter(
                error_message__icontains=error_pattern,
                timestamp__gte=hour_ago
            ).count()
            
            if pattern_count >= self.thresholds['same_error_per_hour']:
                self._send_alert('repeated_errors', {
                    'pattern': error_pattern,
                    'count': pattern_count,
                    'threshold': self.thresholds['same_error_per_hour'],
                    'message': f'相同错误模式重复出现: {error_pattern} ({pattern_count}次)'
                })
            
            # 检查同一用户错误
            if error_log.user_id:
                user_error_count = ErrorLog.objects.filter(
                    user_id=error_log.user_id,
                    timestamp__gte=hour_ago
                ).count()
                
                if user_error_count >= self.thresholds['same_user_per_hour']:
                    self._send_alert('user_errors', {
                        'user_id': error_log.user_id,
                        'count': user_error_count,
                        'threshold': self.thresholds['same_user_per_hour'],
                        'message': f'用户错误数量过多: 用户{error_log.user_id} ({user_error_count}次)'
                    })
            
            # 检查同一IP错误
            if error_log.ip_address:
                ip_error_count = ErrorLog.objects.filter(
                    ip_address=error_log.ip_address,
                    timestamp__gte=hour_ago
                ).count()
                
                if ip_error_count >= self.thresholds['same_ip_per_hour']:
                    self._send_alert('ip_errors', {
                        'ip_address': error_log.ip_address,
                        'count': ip_error_count,
                        'threshold': self.thresholds['same_ip_per_hour'],
                        'message': f'IP错误数量过多: {error_log.ip_address} ({ip_error_count}次)'
                    })
                    
        except Exception as e:
            logger.error(f"检查告警条件失败: {e}")
    
    def _send_alert(self, alert_type, alert_data):
        """发送告警"""
        try:
            alert = {
                'type': alert_type,
                'data': alert_data,
                'timestamp': timezone.now().isoformat(),
                'severity': 'high'
            }
            
            # 存储到缓存
            cache.set(f'error_alert_{alert_type}', alert, timeout=3600)
            
            # 记录到日志
            logger.warning(f"错误告警: {alert_type} - {alert_data['message']}")
            
            # 这里可以集成邮件、短信、钉钉等告警方式
            # self._send_notification(alert)
            
        except Exception as e:
            logger.error(f"发送告警失败: {e}")
    
    def get_error_statistics(self, hours=24):
        """获取错误统计"""
        try:
            end_time = timezone.now()
            start_time = end_time - timedelta(hours=hours)
            
            # 按严重程度统计
            severity_stats = {}
            for severity, _ in ErrorLog.SEVERITY_LEVELS:
                count = ErrorLog.objects.filter(
                    severity=severity,
                    timestamp__gte=start_time
                ).count()
                severity_stats[severity] = count
            
            # 按错误类型统计
            type_stats = {}
            for error_type, _ in ErrorLog.ERROR_TYPES:
                count = ErrorLog.objects.filter(
                    error_type=error_type,
                    timestamp__gte=start_time
                ).count()
                type_stats[error_type] = count
            
            # 按小时统计
            hourly_stats = []
            for i in range(hours):
                hour_start = start_time + timedelta(hours=i)
                hour_end = hour_start + timedelta(hours=1)
                
                count = ErrorLog.objects.filter(
                    timestamp__gte=hour_start,
                    timestamp__lt=hour_end
                ).count()
                
                hourly_stats.append({
                    'hour': hour_start.strftime('%H:00'),
                    'count': count
                })
            
            # 最近错误
            recent_errors = ErrorLog.objects.filter(
                timestamp__gte=start_time
            ).order_by('-timestamp')[:20]
            
            recent_errors_data = []
            for error in recent_errors:
                recent_errors_data.append({
                    'id': error.id,
                    'error_type': error.error_type,
                    'severity': error.severity,
                    'error_message': error.error_message[:100],
                    'timestamp': error.timestamp.isoformat(),
                    'user_id': error.user_id,
                    'ip_address': error.ip_address,
                    'resolved': error.resolved
                })
            
            return {
                'period_hours': hours,
                'total_errors': sum(severity_stats.values()),
                'severity_stats': severity_stats,
                'type_stats': type_stats,
                'hourly_stats': hourly_stats,
                'recent_errors': recent_errors_data,
                'timestamp': timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取错误统计失败: {e}")
            return None
    
    def get_error_trends(self, days=7):
        """获取错误趋势"""
        try:
            end_time = timezone.now()
            start_time = end_time - timedelta(days=days)
            
            trends = []
            for i in range(days):
                day_start = start_time + timedelta(days=i)
                day_end = day_start + timedelta(days=1)
                
                # 按严重程度统计
                day_stats = {}
                for severity, _ in ErrorLog.SEVERITY_LEVELS:
                    count = ErrorLog.objects.filter(
                        severity=severity,
                        timestamp__gte=day_start,
                        timestamp__lt=day_end
                    ).count()
                    day_stats[severity] = count
                
                trends.append({
                    'date': day_start.strftime('%Y-%m-%d'),
                    'stats': day_stats,
                    'total': sum(day_stats.values())
                })
            
            return {
                'period_days': days,
                'trends': trends,
                'timestamp': timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取错误趋势失败: {e}")
            return None
    
    def resolve_error(self, error_id, resolved_by=None):
        """解决错误"""
        try:
            error_log = ErrorLog.objects.get(id=error_id)
            error_log.resolved = True
            error_log.resolved_at = timezone.now()
            if resolved_by:
                error_log.resolved_by = resolved_by
            error_log.save()
            
            logger.info(f"错误已解决: {error_id}")
            return True
            
        except ErrorLog.DoesNotExist:
            logger.error(f"错误记录不存在: {error_id}")
            return False
        except Exception as e:
            logger.error(f"解决错误失败: {e}")
            return False
    
    def get_active_alerts(self):
        """获取活跃告警"""
        try:
            alerts = []
            alert_types = ['critical_errors', 'repeated_errors', 'user_errors', 'ip_errors']
            
            for alert_type in alert_types:
                alert = cache.get(f'error_alert_{alert_type}')
                if alert:
                    alerts.append(alert)
            
            return alerts
            
        except Exception as e:
            logger.error(f"获取活跃告警失败: {e}")
            return []


class ErrorHandlerMiddleware:
    """错误处理中间件"""
    
    def __init__(self, get_response=None):
        self.get_response = get_response
        self.async_mode = False
        self.error_monitor = ErrorMonitor()
    
    def __call__(self, request):
        response = self.get_response(request)
        return response
    
    def process_exception(self, request, exception):
        """处理异常"""
        try:
            # 获取异常信息
            error_message = str(exception)
            error_traceback = traceback.format_exc()
            
            # 确定错误类型和严重程度
            error_type, severity = self._classify_error(exception)
            
            # 获取请求信息
            request_data = self._get_request_data(request)
            
            # 记录错误
            self.error_monitor.log_error(
                error_type=error_type,
                severity=severity,
                error_message=error_message,
                error_traceback=error_traceback,
                request_path=request.path,
                request_method=request.method,
                user_id=request.user.id if hasattr(request, 'user') and request.user.is_authenticated else None,
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT'),
                request_data=request_data,
                response_status=500,
                additional_info={
                    'exception_type': type(exception).__name__,
                    'module': exception.__class__.__module__
                }
            )
            
            # 返回错误响应
            if request.path.startswith('/api/'):
                from django.http import JsonResponse
                return JsonResponse({
                    'code': 500,
                    'message': '服务器内部错误',
                    'data': None,
                    'error_id': None  # 可以返回错误ID用于追踪
                }, status=500)
            else:
                # 对于非API请求，让Django处理
                return None
                
        except Exception as e:
            logger.error(f"错误处理中间件异常: {e}")
            return None
    
    def _classify_error(self, exception):
        """分类错误"""
        error_type = 'exception'
        severity = 'medium'
        
        if isinstance(exception, (ValueError, TypeError)):
            error_type = 'validation_error'
            severity = 'low'
        elif isinstance(exception, PermissionError):
            error_type = 'permission_error'
            severity = 'medium'
        elif isinstance(exception, (ConnectionError, TimeoutError)):
            error_type = 'network_error'
            severity = 'high'
        elif isinstance(exception, Exception):
            # 检查是否是数据库相关错误
            if 'database' in str(exception).lower() or 'sql' in str(exception).lower():
                error_type = 'database_error'
                severity = 'high'
            else:
                error_type = 'system_error'
                severity = 'medium'
        
        return error_type, severity
    
    def _get_request_data(self, request):
        """获取请求数据"""
        try:
            data = {
                'method': request.method,
                'path': request.path,
                'query_params': dict(request.GET),
            }
            
            if request.method in ['POST', 'PUT', 'PATCH']:
                # 过滤敏感信息
                sensitive_fields = ['password', 'token', 'secret', 'key']
                if hasattr(request, 'data'):
                    filtered_data = {
                        k: v for k, v in request.data.items()
                        if not any(sensitive in k.lower() for sensitive in sensitive_fields)
                    }
                    data['post_data'] = filtered_data
                elif hasattr(request, 'POST'):
                    filtered_data = {
                        k: v for k, v in request.POST.items()
                        if not any(sensitive in k.lower() for sensitive in sensitive_fields)
                    }
                    data['post_data'] = filtered_data
            
            return data
            
        except Exception as e:
            logger.error(f"获取请求数据失败: {e}")
            return {}


# 全局错误监控实例
error_monitor = ErrorMonitor()


def log_error(error_type, severity, error_message, **kwargs):
    """记录错误"""
    return error_monitor.log_error(
        error_type=error_type,
        severity=severity,
        error_message=error_message,
        **kwargs
    )


def get_error_statistics(hours=24):
    """获取错误统计"""
    return error_monitor.get_error_statistics(hours)


def get_error_trends(days=7):
    """获取错误趋势"""
    return error_monitor.get_error_trends(days)
