"""
JWT认证中间件
"""
from django.utils.deprecation import MiddlewareMixin
from django.http import JsonResponse
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
import logging
import re

logger = logging.getLogger('lottery_django.auth')

def safe_log_message(message):
    """安全地记录日志消息，避免Unicode编码问题"""
    try:
        # 确保消息是字符串
        if not isinstance(message, str):
            message = str(message)
        # 使用UTF-8编码，替换无法编码的字符
        return message.encode('utf-8', errors='replace').decode('utf-8')
    except Exception:
        return "日志记录错误"

User = get_user_model()


class JWTAuthenticationMiddleware(MiddlewareMixin):
    """JWT认证中间件"""
    
    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.async_mode = False  # 设置为同步模式
    
    def process_request(self, request):
        """处理请求认证"""
        # 跳过不需要认证的路径
        skip_paths = [
            '/admin/',
            '/django-admin/',
            '/api/auth/token/',
            '/api/auth/register/',
            '/api/auth/token/verify/',
            '/api/user/login/',
            '/api/user/register/',
            '/api/user/check-in/',
            '/api/user/send-captcha/',
            '/api/user/account-type/',
            '/api/sports/',
            '/api/scraper/',  # 爬虫API使用Django session认证
            '/api/lottery/types/',  # 彩票类型API不需要认证
            '/api/test/',  # 测试API不需要认证
            '/static/',
            '/media/',
        ]
        
        if any(request.path.startswith(path) for path in skip_paths):
            return None
        
        # 只处理API请求
        if not request.path.startswith('/api/'):
            return None
        
        # 获取Authorization头
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth_header:
            logger.debug(safe_log_message(f"请求路径 {request.path} 缺少Authorization头"))
            return JsonResponse({
                'code': 401,
                'message': '缺少认证令牌',
                'data': None
            }, status=401)
        
        if not auth_header.startswith('Bearer '):
            logger.debug(safe_log_message(f"请求路径 {request.path} Authorization头格式错误: {auth_header[:20]}..."))
            return JsonResponse({
                'code': 401,
                'message': '认证令牌格式错误',
                'data': None
            }, status=401)
        
        # 提取Token
        token = auth_header.split(' ')[1]
        
        # 验证Token格式
        if not token:
            logger.warning(safe_log_message(f"请求路径 {request.path} token为空"))
            return JsonResponse({
                'code': 401,
                'message': '认证令牌为空',
                'data': None
            }, status=401)
        
        token_parts = token.split('.')
        if len(token_parts) != 3:
            logger.warning(safe_log_message(f"请求路径 {request.path} JWT token段数错误: {len(token_parts)}段, token: {token[:20]}..."))
            return JsonResponse({
                'code': 401,
                'message': '认证令牌格式无效',
                'data': None
            }, status=401)
        
        # 检查每个段是否为空
        for i, part in enumerate(token_parts):
            if not part:
                logger.warning(safe_log_message(f"请求路径 {request.path} JWT token第{i+1}段为空"))
                return JsonResponse({
                    'code': 401,
                    'message': '认证令牌格式无效',
                    'data': None
                }, status=401)
        
        try:
            # 验证Token
            logger.debug(safe_log_message(f"请求路径 {request.path} 开始验证JWT token"))
            access_token = AccessToken(token)
            user_id = access_token['user_id']
            logger.debug(safe_log_message(f"请求路径 {request.path} JWT token验证成功，用户ID: {user_id}"))
            
            # 获取用户
            try:
                logger.debug(safe_log_message(f"请求路径 {request.path} 查找用户ID: {user_id}"))
                user = User.objects.get(id=user_id)
                logger.debug(safe_log_message(f"请求路径 {request.path} 找到用户: {user.username}"))
                
                # 检查用户状态
                if not user.is_active:
                    logger.warning(safe_log_message(f"请求路径 {request.path} 用户 {user.username} 账户已被禁用"))
                    return JsonResponse({
                        'code': 401,
                        'message': '用户账户已被禁用',
                        'data': None
                    }, status=401)
                
                if hasattr(user, 'is_locked') and user.is_locked():
                    logger.warning(safe_log_message(f"请求路径 {request.path} 用户 {user.username} 账户已被锁定"))
                    return JsonResponse({
                        'code': 401,
                        'message': '用户账户已被锁定',
                        'data': None
                    }, status=401)
                
                # 将用户信息添加到请求中
                request.user = user
                request.jwt_token = access_token
                
                logger.debug(safe_log_message(f"请求路径 {request.path} JWT认证成功: {user.username}"))
                
            except User.DoesNotExist:
                logger.warning(safe_log_message(f"请求路径 {request.path} 用户ID {user_id} 不存在"))
                return JsonResponse({
                    'code': 401,
                    'message': '用户不存在',
                    'data': None
                }, status=401)
                
        except (InvalidToken, TokenError) as e:
            logger.warning(safe_log_message(f"请求路径 {request.path} JWT认证失败: {str(e)}"))
            return JsonResponse({
                'code': 401,
                'message': '认证令牌无效',
                'data': None
            }, status=401)
        except Exception as e:
            logger.error(safe_log_message(f"请求路径 {request.path} JWT认证异常: {str(e)}"))
            return JsonResponse({
                'code': 500,
                'message': '认证服务异常',
                'data': None
            }, status=500)
        
        return None


class TokenRefreshMiddleware(MiddlewareMixin):
    """Token刷新中间件"""
    
    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.async_mode = False  # 设置为同步模式
    
    def process_response(self, request, response):
        """处理响应，检查Token是否需要刷新"""
        # 只处理API请求
        if not request.path.startswith('/api/'):
            return response
        
        # 只处理成功响应
        if response.status_code != 200:
            return response
        
        # 检查是否有用户和Token
        if hasattr(request, 'user') and hasattr(request, 'jwt_token'):
            try:
                # 检查Token是否即将过期（剩余时间少于5分钟）
                import time
                exp_time = request.jwt_token['exp']
                current_time = time.time()
                remaining_time = exp_time - current_time
                
                if remaining_time < 300:  # 5分钟
                    # Token即将过期，在响应头中提示客户端刷新
                    response['X-Token-Refresh-Suggested'] = 'true'
                    response['X-Token-Expires-In'] = str(int(remaining_time))
                    
            except Exception as e:
                logger.warning(safe_log_message(f"Token刷新检查异常: {str(e)}"))
        
        return response
