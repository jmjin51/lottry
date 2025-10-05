"""
API响应中间件
统一API响应格式
"""
import json
import time
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin
from rest_framework.response import Response


class APIResponseMiddleware(MiddlewareMixin):
    """API响应中间件"""
    
    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.async_mode = False  # 设置为同步模式
    
    def process_response(self, request, response):
        """处理API响应格式"""
        # 只处理API请求
        if not request.path.startswith('/api/'):
            return response
        
        # 如果是Django REST Framework的Response，直接返回
        if isinstance(response, Response):
            return response
        
        # 如果是JsonResponse，检查格式
        if isinstance(response, JsonResponse):
            try:
                data = json.loads(response.content.decode('utf-8'))
                
                # 检查是否已经是标准格式
                if isinstance(data, dict) and 'code' in data:
                    return response
                
                # 转换为标准格式
                standard_data = {
                    'code': 200 if response.status_code < 400 else response.status_code,
                    'message': 'success' if response.status_code < 400 else 'error',
                    'data': data,
                    'timestamp': int(time.time())
                }
                
                return JsonResponse(standard_data, status=response.status_code)
                
            except (json.JSONDecodeError, UnicodeDecodeError):
                pass
        
        return response
    
    def process_exception(self, request, exception):
        """处理API异常"""
        if request.path.startswith('/api/'):
            import time
            error_data = {
                'code': 500,
                'message': 'Internal server error',
                'data': None,
                'timestamp': int(time.time())
            }
            
            # 开发环境显示详细错误信息
            from django.conf import settings
            if settings.DEBUG:
                error_data['message'] = str(exception)
                error_data['debug'] = True
            
            return JsonResponse(error_data, status=500)
        
        return None
