"""
安全中间件
提供额外的安全防护
"""
import re
from django.utils.deprecation import MiddlewareMixin
from django.http import HttpResponseForbidden
from django.conf import settings


class CustomSecurityMiddleware(MiddlewareMixin):
    """安全中间件"""
    
    def __init__(self, get_response):
        super().__init__(get_response)
        self.async_mode = False  # 设置为同步模式
        # 定义危险路径模式
        self.dangerous_patterns = [
            r'\.\./',  # 路径遍历
            r'<script',  # XSS攻击
            r'javascript:',  # JavaScript注入
            r'data:text/html',  # 数据URI攻击
            r'vbscript:',  # VBScript注入
        ]
        
        # 定义危险SQL模式
        self.sql_patterns = [
            r'union\s+select',
            r'drop\s+table',
            r'delete\s+from',
            r'insert\s+into',
            r'update\s+set',
            r'exec\s*\(',
            r'sp_',
        ]
    
    def process_request(self, request):
        """处理请求安全检查"""
        # 检查请求路径
        path = request.path
        for pattern in self.dangerous_patterns:
            if re.search(pattern, path, re.IGNORECASE):
                return HttpResponseForbidden("Forbidden request pattern detected")
        
        # 检查GET参数
        for key, value in request.GET.items():
            if self._is_dangerous_input(value):
                return HttpResponseForbidden("Dangerous input detected in GET parameters")
        
        # 检查POST参数
        if request.method == 'POST':
            for key, value in request.POST.items():
                if self._is_dangerous_input(value):
                    return HttpResponseForbidden("Dangerous input detected in POST parameters")
        
        return None
    
    def _is_dangerous_input(self, value):
        """检查输入是否危险"""
        if not isinstance(value, str):
            return False
        
        # 检查危险模式
        for pattern in self.dangerous_patterns + self.sql_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                return True
        
        return False
    
    def process_response(self, request, response):
        """处理响应安全头"""
        # 添加安全头
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        
        # 生产环境添加更多安全头
        if not settings.DEBUG:
            response['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
            response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
            response['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        return response
