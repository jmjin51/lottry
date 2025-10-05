"""
安全审计模块
提供安全事件记录和审计功能
"""
import time
import json
import logging
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.cache import cache
from django.conf import settings
from .models import SecurityEvent, SecurityAuditLog, SecurityViolation
import hashlib

logger = logging.getLogger('lottery_django.security')


class SecurityAuditor:
    """安全审计器"""
    
    def __init__(self):
        self.logger = logging.getLogger('lottery_django.security.audit')
    
    def log_event(self, event_type, severity='medium', user=None, ip_address=None, 
                  user_agent=None, request_path=None, request_method=None,
                  request_data=None, response_status=None, error_message=None,
                  additional_info=None, session_id=None):
        """记录安全事件"""
        try:
            event = SecurityEvent.objects.create(
                event_type=event_type,
                severity=severity,
                user=user,
                ip_address=ip_address or '127.0.0.1',
                user_agent=user_agent or '',
                request_path=request_path or '',
                request_method=request_method or 'GET',
                request_data=request_data,
                response_status=response_status,
                error_message=error_message or '',
                additional_info=additional_info,
                session_id=session_id or ''
            )
            
            self.logger.info(f"Security event logged: {event_type} - {user or 'Anonymous'} - {ip_address}")
            return event
        except Exception as e:
            self.logger.error(f"Failed to log security event: {e}")
            return None
    
    def log_audit(self, action, resource_type, user=None, resource_id=None,
                  old_values=None, new_values=None, ip_address=None,
                  user_agent=None, session_id=None, additional_info=None):
        """记录审计日志"""
        try:
            audit_log = SecurityAuditLog.objects.create(
                user=user,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id or '',
                old_values=old_values,
                new_values=new_values,
                ip_address=ip_address or '127.0.0.1',
                user_agent=user_agent or '',
                session_id=session_id or '',
                additional_info=additional_info
            )
            
            self.logger.info(f"Audit log created: {action} {resource_type} - {user or 'Anonymous'}")
            return audit_log
        except Exception as e:
            self.logger.error(f"Failed to create audit log: {e}")
            return None
    
    def log_violation(self, violation_type, severity='medium', user=None,
                     ip_address=None, user_agent=None, request_path=None,
                     request_method=None, violation_data=None, description=None):
        """记录安全违规"""
        try:
            violation = SecurityViolation.objects.create(
                violation_type=violation_type,
                severity=severity,
                user=user,
                ip_address=ip_address or '127.0.0.1',
                user_agent=user_agent or '',
                request_path=request_path or '',
                request_method=request_method or 'GET',
                violation_data=violation_data,
                description=description or ''
            )
            
            self.logger.warning(f"Security violation logged: {violation_type} - {ip_address}")
            return violation
        except Exception as e:
            self.logger.error(f"Failed to log security violation: {e}")
            return None
    
    def get_user_activity(self, user, days=30):
        """获取用户活动记录"""
        try:
            from datetime import timedelta
            start_date = timezone.now() - timedelta(days=days)
            
            events = SecurityEvent.objects.filter(
                user=user,
                timestamp__gte=start_date
            ).order_by('-timestamp')
            
            audit_logs = SecurityAuditLog.objects.filter(
                user=user,
                timestamp__gte=start_date
            ).order_by('-timestamp')
            
            return {
                'events': events,
                'audit_logs': audit_logs,
                'total_events': events.count(),
                'total_audit_logs': audit_logs.count()
            }
        except Exception as e:
            self.logger.error(f"Failed to get user activity: {e}")
            return None
    
    def get_ip_activity(self, ip_address, days=7):
        """获取IP活动记录"""
        try:
            from datetime import timedelta
            start_date = timezone.now() - timedelta(days=days)
            
            events = SecurityEvent.objects.filter(
                ip_address=ip_address,
                timestamp__gte=start_date
            ).order_by('-timestamp')
            
            violations = SecurityViolation.objects.filter(
                ip_address=ip_address,
                timestamp__gte=start_date
            ).order_by('-timestamp')
            
            return {
                'events': events,
                'violations': violations,
                'total_events': events.count(),
                'total_violations': violations.count()
            }
        except Exception as e:
            self.logger.error(f"Failed to get IP activity: {e}")
            return None
    
    def get_security_summary(self, days=7):
        """获取安全摘要"""
        try:
            from datetime import timedelta
            start_date = timezone.now() - timedelta(days=days)
            
            # 统计事件
            events = SecurityEvent.objects.filter(timestamp__gte=start_date)
            event_stats = {}
            for event_type, _ in SecurityEvent.EVENT_TYPES:
                count = events.filter(event_type=event_type).count()
                event_stats[event_type] = count
            
            # 统计违规
            violations = SecurityViolation.objects.filter(timestamp__gte=start_date)
            violation_stats = {}
            for violation_type, _ in SecurityViolation.VIOLATION_TYPES:
                count = violations.filter(violation_type=violation_type).count()
                violation_stats[violation_type] = count
            
            # 统计严重程度
            severity_stats = {}
            for severity, _ in SecurityEvent.SEVERITY_LEVELS:
                count = events.filter(severity=severity).count()
                severity_stats[severity] = count
            
            return {
                'period_days': days,
                'total_events': events.count(),
                'total_violations': violations.count(),
                'event_stats': event_stats,
                'violation_stats': violation_stats,
                'severity_stats': severity_stats,
                'top_ips': self._get_top_ips(days),
                'top_users': self._get_top_users(days)
            }
        except Exception as e:
            self.logger.error(f"Failed to get security summary: {e}")
            return None
    
    def _get_top_ips(self, days):
        """获取活跃IP统计"""
        try:
            from datetime import timedelta
            from django.db.models import Count
            start_date = timezone.now() - timedelta(days=days)
            
            return SecurityEvent.objects.filter(
                timestamp__gte=start_date
            ).values('ip_address').annotate(
                count=Count('id')
            ).order_by('-count')[:10]
        except Exception as e:
            self.logger.error(f"Failed to get top IPs: {e}")
            return []
    
    def _get_top_users(self, days):
        """获取活跃用户统计"""
        try:
            from datetime import timedelta
            from django.db.models import Count
            start_date = timezone.now() - timedelta(days=days)
            
            return SecurityEvent.objects.filter(
                timestamp__gte=start_date,
                user__isnull=False
            ).values('user__username').annotate(
                count=Count('id')
            ).order_by('-count')[:10]
        except Exception as e:
            self.logger.error(f"Failed to get top users: {e}")
            return []


class SecurityMonitor:
    """安全监控器"""
    
    def __init__(self):
        self.auditor = SecurityAuditor()
        self.logger = logging.getLogger('lottery_django.security.monitor')
    
    def monitor_login_attempts(self, user, ip_address, success=True):
        """监控登录尝试"""
        try:
            if success:
                self.auditor.log_event(
                    event_type='login_success',
                    severity='low',
                    user=user,
                    ip_address=ip_address
                )
            else:
                self.auditor.log_event(
                    event_type='login_failed',
                    severity='medium',
                    user=user,
                    ip_address=ip_address
                )
                
                # 检查是否达到失败次数阈值
                self._check_failed_login_threshold(user, ip_address)
        except Exception as e:
            self.logger.error(f"Failed to monitor login attempts: {e}")
    
    def monitor_data_access(self, user, resource_type, resource_id, action='read'):
        """监控数据访问"""
        try:
            self.auditor.log_audit(
                action=action,
                resource_type=resource_type,
                user=user,
                resource_id=resource_id
            )
        except Exception as e:
            self.logger.error(f"Failed to monitor data access: {e}")
    
    def monitor_permission_denied(self, user, resource_type, ip_address):
        """监控权限拒绝"""
        try:
            self.auditor.log_event(
                event_type='permission_denied',
                severity='medium',
                user=user,
                ip_address=ip_address,
                additional_info={'resource_type': resource_type}
            )
        except Exception as e:
            self.logger.error(f"Failed to monitor permission denied: {e}")
    
    def monitor_suspicious_activity(self, ip_address, activity_type, details):
        """监控可疑活动"""
        try:
            self.auditor.log_event(
                event_type='suspicious_activity',
                severity='high',
                ip_address=ip_address,
                additional_info={
                    'activity_type': activity_type,
                    'details': details
                }
            )
        except Exception as e:
            self.logger.error(f"Failed to monitor suspicious activity: {e}")
    
    def _check_failed_login_threshold(self, user, ip_address):
        """检查登录失败阈值"""
        try:
            from datetime import timedelta
            threshold_time = timezone.now() - timedelta(minutes=15)
            
            failed_attempts = SecurityEvent.objects.filter(
                event_type='login_failed',
                ip_address=ip_address,
                timestamp__gte=threshold_time
            ).count()
            
            if failed_attempts >= 5:  # 15分钟内5次失败
                self.auditor.log_violation(
                    violation_type='brute_force',
                    severity='high',
                    ip_address=ip_address,
                    description=f'Brute force attack detected: {failed_attempts} failed attempts in 15 minutes'
                )
        except Exception as e:
            self.logger.error(f"Failed to check failed login threshold: {e}")


# 全局安全审计实例
security_auditor = SecurityAuditor()
security_monitor = SecurityMonitor()


def log_security_event(event_type, severity='medium', user=None, ip_address=None, **kwargs):
    """记录安全事件"""
    return security_auditor.log_event(
        event_type=event_type,
        severity=severity,
        user=user,
        ip_address=ip_address,
        **kwargs
    )


def log_security_audit(action, resource_type, user=None, **kwargs):
    """记录安全审计"""
    return security_auditor.log_audit(
        action=action,
        resource_type=resource_type,
        user=user,
        **kwargs
    )


def log_security_violation(violation_type, severity='medium', **kwargs):
    """记录安全违规"""
    return security_auditor.log_violation(
        violation_type=violation_type,
        severity=severity,
        **kwargs
    )
