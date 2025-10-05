"""
安全中间件
"""
import logging
import time
from django.utils.deprecation import MiddlewareMixin
from django.http import HttpResponse, JsonResponse
from django.core.cache import cache
from django.conf import settings
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
import hashlib
import ipaddress

User = get_user_model()
logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(MiddlewareMixin):
    """安全头中间件"""
    
    def process_response(self, request, response):
        """添加安全头"""
        # 防止点击劫持
        response['X-Frame-Options'] = 'DENY'
        
        # 防止MIME类型嗅探
        response['X-Content-Type-Options'] = 'nosniff'
        
        # XSS保护
        response['X-XSS-Protection'] = '1; mode=block'
        
        # 引用策略
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # 内容安全策略
        response['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' data:; "
            "connect-src 'self' ws: wss:; "
            "frame-ancestors 'none';"
        )
        
        # 权限策略
        response['Permissions-Policy'] = (
            "geolocation=(), "
            "microphone=(), "
            "camera=(), "
            "payment=(), "
            "usb=(), "
            "magnetometer=(), "
            "gyroscope=(), "
            "speaker=()"
        )
        
        return response


class RateLimitMiddleware(MiddlewareMixin):
    """速率限制中间件"""
    
    def __init__(self, get_response):
        self.get_response = get_response
        super().__init__(get_response)
    
    def process_request(self, request):
        """处理请求速率限制"""
        # 获取客户端IP
        client_ip = self.get_client_ip(request)
        
        # 检查IP是否在黑名单中
        if self.is_ip_blocked(client_ip):
            return HttpResponse('IP被屏蔽', status=403)
        
        # 检查速率限制
        if self.is_rate_limited(request, client_ip):
            return JsonResponse({
                'code': 0,
                'msg': '请求过于频繁，请稍后再试',
                'data': None
            }, status=429)
        
        return None
    
    def get_client_ip(self, request):
        """获取客户端真实IP"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def is_ip_blocked(self, ip):
        """检查IP是否被屏蔽"""
        # 检查IP黑名单
        blocked_ips = getattr(settings, 'BLOCKED_IPS', [])
        for blocked_ip in blocked_ips:
            if ipaddress.ip_address(ip) in ipaddress.ip_network(blocked_ip, strict=False):
                return True
        return False
    
    def is_rate_limited(self, request, client_ip):
        """检查是否超过速率限制"""
        # 获取路径
        path = request.path
        
        # 不同路径的速率限制
        rate_limits = {
            '/api/auth/token/': (5, 60),  # 5次/分钟
            '/api/payments/': (10, 60),   # 10次/分钟
            '/api/': (30, 60),            # 30次/分钟
            '/ws/': (20, 60),             # 20次/分钟
        }
        
        # 获取限制配置
        limit, window = rate_limits.get(path, (100, 60))  # 默认100次/分钟
        
        # 生成缓存键
        cache_key = f"rate_limit:{client_ip}:{path}"
        
        # 获取当前计数
        current_count = cache.get(cache_key, 0)
        
        if current_count >= limit:
            return True
        
        # 增加计数
        cache.set(cache_key, current_count + 1, window)
        
        return False


class IPWhitelistMiddleware(MiddlewareMixin):
    """IP白名单中间件"""
    
    def process_request(self, request):
        """检查IP白名单"""
        # 获取客户端IP
        client_ip = self.get_client_ip(request)
        
        # 检查是否为管理员路径
        if request.path.startswith('/api/admin-panel/'):
            if not self.is_admin_ip(client_ip):
                return JsonResponse({
                    'code': 0,
                    'msg': '访问被拒绝',
                    'data': None
                }, status=403)
        
        return None
    
    def get_client_ip(self, request):
        """获取客户端真实IP"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def is_admin_ip(self, ip):
        """检查是否为管理员IP"""
        admin_ips = getattr(settings, 'ADMIN_IPS', [])
        for admin_ip in admin_ips:
            if ipaddress.ip_address(ip) in ipaddress.ip_network(admin_ip, strict=False):
                return True
        return False


class SecurityAuditMiddleware(MiddlewareMixin):
    """安全审计中间件"""
    
    def process_request(self, request):
        """记录安全相关请求"""
        # 记录可疑请求
        if self.is_suspicious_request(request):
            self.log_suspicious_activity(request)
        
        return None
    
    def is_suspicious_request(self, request):
        """检查是否为可疑请求"""
        # 检查User-Agent
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        suspicious_agents = ['sqlmap', 'nikto', 'nmap', 'masscan', 'zap']
        if any(agent in user_agent.lower() for agent in suspicious_agents):
            return True
        
        # 检查请求路径
        suspicious_paths = ['/admin/', '/phpmyadmin/', '/wp-admin/', '/.env', '/config']
        if any(path in request.path.lower() for path in suspicious_paths):
            return True
        
        # 检查SQL注入尝试
        query_string = request.META.get('QUERY_STRING', '')
        sql_keywords = ['union', 'select', 'insert', 'update', 'delete', 'drop', 'create', 'alter']
        if any(keyword in query_string.lower() for keyword in sql_keywords):
            return True
        
        return False
    
    def log_suspicious_activity(self, request):
        """记录可疑活动"""
        logger.warning(f"可疑请求: {request.method} {request.path} from {self.get_client_ip(request)}")
        
        # 可以在这里添加更详细的日志记录
        # 例如：记录到安全审计日志文件


class CSRFProtectionMiddleware(MiddlewareMixin):
    """增强CSRF保护中间件"""
    
    def process_request(self, request):
        """增强CSRF检查"""
        # 对于API请求，检查Origin头
        if request.path.startswith('/api/'):
            origin = request.META.get('HTTP_ORIGIN')
            if origin and not self.is_allowed_origin(origin):
                return JsonResponse({
                    'code': 0,
                    'msg': 'CSRF验证失败',
                    'data': None
                }, status=403)
        
        return None
    
    def is_allowed_origin(self, origin):
        """检查是否为允许的源"""
        allowed_origins = getattr(settings, 'ALLOWED_ORIGINS', [])
        return origin in allowed_origins


class SessionSecurityMiddleware(MiddlewareMixin):
    """会话安全中间件"""
    
    def process_request(self, request):
        """检查会话安全"""
        if request.user.is_authenticated:
            # 检查会话是否过期
            if self.is_session_expired(request):
                # 强制登出
                from django.contrib.auth import logout
                logout(request)
                return JsonResponse({
                    'code': 0,
                    'msg': '会话已过期，请重新登录',
                    'data': None
                }, status=401)
            
            # 检查IP变化
            if self.is_ip_changed(request):
                # 记录IP变化
                logger.warning(f"用户 {request.user.username} IP发生变化")
                # 可以选择强制重新登录或发送通知
        
        return None
    
    def is_session_expired(self, request):
        """检查会话是否过期"""
        session_key = request.session.session_key
        if not session_key:
            return True
        
        # 检查会话最后活动时间
        last_activity = request.session.get('last_activity')
        if last_activity:
            time_diff = timezone.now().timestamp() - last_activity
            if time_diff > settings.SESSION_COOKIE_AGE:
                return True
        
        return False
    
    def is_ip_changed(self, request):
        """检查IP是否发生变化"""
        current_ip = self.get_client_ip(request)
        stored_ip = request.session.get('user_ip')
        
        if stored_ip and stored_ip != current_ip:
            return True
        
        # 更新存储的IP
        request.session['user_ip'] = current_ip
        return False
    
    def get_client_ip(self, request):
        """获取客户端真实IP"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class ContentSecurityMiddleware(MiddlewareMixin):
    """内容安全中间件"""
    
    def process_response(self, request, response):
        """添加内容安全检查"""
        # 检查响应内容是否包含敏感信息
        if hasattr(response, 'content'):
            content = response.content.decode('utf-8', errors='ignore')
            
            # 检查是否包含敏感信息
            sensitive_patterns = [
                'password',
                'secret',
                'key',
                'token',
                'api_key',
                'database',
                'connection'
            ]
            
            for pattern in sensitive_patterns:
                if pattern in content.lower():
                    logger.warning(f"响应内容可能包含敏感信息: {pattern}")
        
        return response