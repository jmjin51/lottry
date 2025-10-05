"""
请求日志中间件
记录所有HTTP请求的详细信息
"""
import time
import logging
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings

logger = logging.getLogger('lottery_django.request')


class RequestLoggingMiddleware(MiddlewareMixin):
    """请求日志中间件"""
    
    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.async_mode = False  # 设置为同步模式
    
    def process_request(self, request):
        """处理请求开始"""
        request.start_time = time.time()
        
        # 记录请求信息
        logger.info(
            f"Request started: {request.method} {request.path} "
            f"from {request.META.get('REMOTE_ADDR', 'unknown')} "
            f"User-Agent: {request.META.get('HTTP_USER_AGENT', 'unknown')}"
        )
        
        # 记录请求参数（敏感信息除外）
        if request.method in ['POST', 'PUT', 'PATCH']:
            sensitive_fields = ['password', 'token', 'secret', 'key']
            data = {}
            if hasattr(request, 'data'):
                data = request.data
            elif hasattr(request, 'POST'):
                data = request.POST.dict()
            
            filtered_data = {
                k: v for k, v in data.items() 
                if not any(sensitive in k.lower() for sensitive in sensitive_fields)
            }
            
            if filtered_data:
                logger.debug(f"Request data: {filtered_data}")
    
    def process_response(self, request, response):
        """处理响应结束"""
        if hasattr(request, 'start_time'):
            duration = time.time() - request.start_time
            
            logger.info(
                f"Request completed: {request.method} {request.path} "
                f"Status: {response.status_code} "
                f"Duration: {duration:.3f}s"
            )
            
            # 记录慢请求
            if duration > 1.0:  # 超过1秒的请求
                logger.warning(
                    f"Slow request detected: {request.method} {request.path} "
                    f"Duration: {duration:.3f}s"
                )
        
        return response
    
    def process_exception(self, request, exception):
        """处理异常"""
        logger.error(
            f"Request exception: {request.method} {request.path} "
            f"Exception: {str(exception)}",
            exc_info=True
        )
        return None
