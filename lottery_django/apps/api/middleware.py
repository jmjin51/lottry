"""
API接口兼容性中间件
"""
import json
import logging
from typing import Dict, Any, Optional
from django.http import JsonResponse, HttpRequest, HttpResponse
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings

logger = logging.getLogger('lottery_django.api')


class APICompatibilityMiddleware(MiddlewareMixin):
    """
    API接口兼容性中间件
    """
    
    def __init__(self, get_response=None):
        if get_response is None:
            # 用于测试的模拟get_response
            self.get_response = lambda request: None
        else:
            self.get_response = get_response
        self.async_mode = False  # 设置为同步模式
        self.api_prefixes = ['/api/', '/bettingend/', '/user/', '/payment/', '/agent/', '/sports/', '/lottery/']
        self.response_formats = self._init_response_formats()
    
    def __call__(self, request):
        """处理请求"""
        response = self.process_request(request)
        if response is None:
            response = self.get_response(request)
        response = self.process_response(request, response)
        return response
    
    def _init_response_formats(self) -> Dict[str, Dict[str, Any]]:
        """
        初始化响应格式配置
        """
        return {
            'php_style': {
                'success': {
                    'code': 1,
                    'msg': 'success',
                    'data': None,
                    'time': None
                },
                'error': {
                    'code': 0,
                    'msg': 'error',
                    'data': None,
                    'time': None
                }
            },
            'django_style': {
                'success': {
                    'status': 'success',
                    'message': '操作成功',
                    'data': None
                },
                'error': {
                    'status': 'error',
                    'message': '操作失败',
                    'data': None
                }
            }
        }
    
    def process_request(self, request: HttpRequest) -> Optional[HttpResponse]:
        """
        处理请求
        """
        try:
            # 检查是否为API请求
            if not self._is_api_request(request.path):
                return None
            
            # 记录API请求
            logger.info(f"API请求: {request.method} {request.path}")
            
            # 处理请求头兼容性
            self._process_request_headers(request)
            
            # 处理请求参数兼容性
            self._process_request_params(request)
            
            return None
            
        except Exception as e:
            logger.error(f"API兼容性中间件处理请求异常: {e}")
            return None
    
    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        """
        处理响应
        """
        try:
            # 检查是否为API请求
            if not self._is_api_request(request.path):
                return response
            
            # 处理响应格式兼容性
            if isinstance(response, JsonResponse):
                response = self._process_json_response(request, response)
            
            # 添加CORS头
            response = self._add_cors_headers(response)
            
            # 记录API响应
            logger.info(f"API响应: {request.method} {request.path} - {response.status_code}")
            
            return response
            
        except Exception as e:
            logger.error(f"API兼容性中间件处理响应异常: {e}")
            return response
    
    def _is_api_request(self, path: str) -> bool:
        """
        检查是否为API请求
        """
        return any(path.startswith(prefix) for prefix in self.api_prefixes)
    
    def _process_request_headers(self, request: HttpRequest):
        """
        处理请求头兼容性
        """
        # 设置默认Content-Type
        if not request.content_type:
            request.content_type = 'application/json'
        
        # 处理User-Agent
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        if 'ThinkPHP' in user_agent:
            # 标记为PHP客户端请求
            request.META['HTTP_X_CLIENT_TYPE'] = 'php'
    
    def _process_request_params(self, request: HttpRequest):
        """
        处理请求参数兼容性
        """
        # 处理POST请求参数
        if request.method == 'POST':
            # 如果是JSON格式，解析到request.POST
            if request.content_type == 'application/json':
                try:
                    json_data = json.loads(request.body)
                    # 将JSON数据添加到request.POST
                    if not hasattr(request, '_post'):
                        request._post = {}
                    request._post.update(json_data)
                except json.JSONDecodeError:
                    pass
    
    def _process_json_response(self, request: HttpRequest, response: JsonResponse) -> JsonResponse:
        """
        处理JSON响应格式兼容性
        """
        try:
            # 获取原始响应数据
            response_data = json.loads(response.content)
            
            # 检查是否需要格式转换
            client_type = request.META.get('HTTP_X_CLIENT_TYPE', '')
            if client_type == 'php' or self._is_php_client(request):
                # 转换为PHP风格格式
                converted_data = self._convert_to_php_format(response_data)
            else:
                # 保持Django风格格式
                converted_data = response_data
            
            # 创建新的响应
            new_response = JsonResponse(converted_data, safe=False)
            new_response.status_code = response.status_code
            
            return new_response
            
        except Exception as e:
            logger.error(f"处理JSON响应格式异常: {e}")
            return response
    
    def _is_php_client(self, request: HttpRequest) -> bool:
        """
        检查是否为PHP客户端
        """
        # 检查User-Agent
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        if 'ThinkPHP' in user_agent or 'PHP' in user_agent:
            return True
        
        # 检查请求头
        if request.META.get('HTTP_X_CLIENT_TYPE') == 'php':
            return True
        
        # 检查API路径
        if request.path.startswith('/api/'):
            return True
        
        return False
    
    def _convert_to_php_format(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        转换为PHP风格格式
        """
        php_format = self.response_formats['php_style']
        
        if data.get('status') == 'success':
            template = php_format['success']
            return {
                'code': template['code'],
                'msg': data.get('message', template['msg']),
                'data': data.get('data', template['data']),
                'time': data.get('timestamp', template['time'])
            }
        else:
            template = php_format['error']
            return {
                'code': template['code'],
                'msg': data.get('message', template['msg']),
                'data': data.get('data', template['data']),
                'time': data.get('timestamp', template['time'])
            }
    
    def _add_cors_headers(self, response: HttpResponse) -> HttpResponse:
        """
        添加CORS头
        """
        # 允许的源
        allowed_origins = getattr(settings, 'CORS_ALLOWED_ORIGINS', ['*'])
        if '*' in allowed_origins:
            response['Access-Control-Allow-Origin'] = '*'
        else:
            origin = getattr(self, '_origin', None)
            if origin in allowed_origins:
                response['Access-Control-Allow-Origin'] = origin
        
        # 允许的方法
        response['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
        
        # 允许的头
        response['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, X-Requested-With, X-CSRFToken'
        
        # 允许凭证
        response['Access-Control-Allow-Credentials'] = 'true'
        
        # 预检请求缓存时间
        response['Access-Control-Max-Age'] = '86400'
        
        return response


class APIResponseMiddleware(MiddlewareMixin):
    """
    API响应格式统一中间件
    """
    
    def __init__(self, get_response=None):
        if get_response is None:
            self.get_response = lambda request: None
        else:
            self.get_response = get_response
        self.async_mode = False  # 设置为同步模式
    
    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        """
        处理响应格式统一
        """
        try:
            # 检查是否为API请求
            if not self._is_api_request(request.path):
                return response
            
            # 处理错误响应
            if response.status_code >= 400:
                response = self._handle_error_response(request, response)
            
            return response
            
        except Exception as e:
            logger.error(f"API响应格式统一中间件异常: {e}")
            return response
    
    def _is_api_request(self, path: str) -> bool:
        """
        检查是否为API请求
        """
        return path.startswith('/api/')
    
    def _handle_error_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        """
        处理错误响应
        """
        # 尝试获取原始响应内容
        try:
            # 如果响应已经是JSON格式，保留原始内容
            if hasattr(response, 'content') and response.content:
                original_data = json.loads(response.content.decode('utf-8'))
                
                # 如果原始响应包含详细错误信息，保留它
                if isinstance(original_data, dict):
                    # DRF的ValidationError格式
                    if 'detail' in original_data or 'non_field_errors' in original_data:
                        error_msg = original_data.get('detail') or original_data.get('non_field_errors', ['请求参数错误'])[0]
                        if isinstance(error_msg, list):
                            error_msg = error_msg[0] if error_msg else '请求参数错误'
                        
                        error_response = {
                            'code': 0,
                            'msg': str(error_msg),
                            'data': original_data if response.status_code != 400 else None,
                            'time': None
                        }
                        return JsonResponse(error_response, status=response.status_code)
        except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
            pass
        
        # 默认错误消息
        error_messages = {
            400: '请求参数错误',
            401: '未授权访问',
            403: '禁止访问',
            404: '接口不存在',
            405: '请求方法不允许',
            500: '服务器内部错误',
            502: '网关错误',
            503: '服务不可用',
            504: '网关超时'
        }
        
        error_message = error_messages.get(response.status_code, '未知错误')
        
        error_response = {
            'code': 0,
            'msg': error_message,
            'data': None,
            'time': None
        }
        
        return JsonResponse(error_response, status=response.status_code)


class APIVersionMiddleware(MiddlewareMixin):
    """
    API版本管理中间件
    """
    
    def __init__(self, get_response=None):
        if get_response is None:
            self.get_response = lambda request: None
        else:
            self.get_response = get_response
        self.async_mode = False  # 设置为同步模式
    
    def process_request(self, request: HttpRequest) -> Optional[HttpResponse]:
        """
        处理API版本
        """
        try:
            # 检查是否为API请求
            if not self._is_api_request(request.path):
                return None
            
            # 获取版本信息
            version = self._get_api_version(request)
            
            # 设置版本到请求中
            request.api_version = version
            
            # 检查版本兼容性
            if not self._is_version_supported(version):
                return JsonResponse({
                    'code': 0,
                    'msg': f'不支持的API版本: {version}',
                    'data': None,
                    'time': None
                }, status=400)
            
            return None
            
        except Exception as e:
            logger.error(f"API版本管理中间件异常: {e}")
            return None
    
    def _is_api_request(self, path: str) -> bool:
        """
        检查是否为API请求
        """
        return path.startswith('/api/')
    
    def _get_api_version(self, request: HttpRequest) -> str:
        """
        获取API版本
        """
        # 从URL路径获取版本
        path_parts = request.path.split('/')
        if len(path_parts) > 2 and path_parts[2].startswith('v'):
            return path_parts[2]
        
        # 从请求头获取版本
        version = request.META.get('HTTP_X_API_VERSION', 'v1')
        
        # 从查询参数获取版本
        version = request.GET.get('version', version)
        
        return version
    
    def _is_version_supported(self, version: str) -> bool:
        """
        检查版本是否支持
        """
        supported_versions = ['v1', 'v2']
        return version in supported_versions


class APILoggingMiddleware(MiddlewareMixin):
    """
    API日志记录中间件
    """
    
    def __init__(self, get_response=None):
        if get_response is None:
            self.get_response = lambda request: None
        else:
            self.get_response = get_response
        self.async_mode = False  # 设置为同步模式
    
    def process_request(self, request: HttpRequest) -> Optional[HttpResponse]:
        """
        记录API请求日志
        """
        try:
            # 检查是否为API请求
            if not self._is_api_request(request.path):
                return None
            
            # 记录请求信息
            request_info = {
                'method': request.method,
                'path': request.path,
                'query_params': dict(request.GET),
                'headers': dict(request.META),
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                'remote_addr': request.META.get('REMOTE_ADDR', ''),
            }
            
            logger.info(f"API请求: {request_info}")
            
            return None
            
        except Exception as e:
            logger.error(f"API日志记录中间件异常: {e}")
            return None
    
    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        """
        记录API响应日志
        """
        try:
            # 检查是否为API请求
            if not self._is_api_request(request.path):
                return response
            
            # 记录响应信息
            response_info = {
                'status_code': response.status_code,
                'content_type': response.get('Content-Type', ''),
                'content_length': len(response.content) if hasattr(response, 'content') else 0,
            }
            
            logger.info(f"API响应: {response_info}")
            
            return response
            
        except Exception as e:
            logger.error(f"API日志记录中间件异常: {e}")
            return response
    
    def _is_api_request(self, path: str) -> bool:
        """
        检查是否为API请求
        """
        return path.startswith('/api/')
