"""
权限中间件
"""
from django.utils.deprecation import MiddlewareMixin
from django.http import JsonResponse
from django.contrib.auth import get_user_model
from .utils import check_permission, log_permission_check
import logging

logger = logging.getLogger('lottery_django.permissions')

User = get_user_model()


class PermissionMiddleware(MiddlewareMixin):
    """权限中间件"""
    
    def __init__(self, get_response):
        super().__init__(get_response)
        self.async_mode = False  # 设置为同步模式
        # 不需要权限检查的路径
        self.skip_paths = [
            '/admin/',
            '/api/auth/',
            '/api/user/login/',
            '/api/user/register/',
            '/api/user/check-in/',
            '/api/user/send-captcha/',
            '/api/user/account-type/',
            '/api/sports/',
            '/api/group-buying/',
            '/static/',
            '/media/',
        ]
        
        # 权限映射配置
        self.permission_map = {
            # 用户管理权限
            '/api/user/info/': 'user.view_profile',
            '/api/user/profile/': 'user.edit_profile',
            '/api/user/change-password/': 'user.change_password',
            '/api/user/logout/': 'user.logout',
            
            # 投注相关权限
            '/api/betting/': 'betting.access',
            '/api/betting/place/': 'betting.place',
            '/api/betting/history/': 'betting.history',
            
            # 支付相关权限
            '/api/payment/': 'payment.access',
            '/api/payment/deposit/': 'payment.deposit',
            '/api/payment/withdraw/': 'payment.withdraw',
            
            # 体育数据权限
            '/api/sports/': 'sports.view',
            '/api/sports/live/': 'sports.live',
            
            # 代理商权限
            '/api/agent/': 'agent.access',
            '/api/agent/team/': 'agent.team',
            '/api/agent/commission/': 'agent.commission',
        }
    
    def process_request(self, request):
        """处理请求权限检查"""
        # 跳过不需要权限检查的路径
        if any(request.path.startswith(path) for path in self.skip_paths):
            return None
        
        # 只处理API请求
        if not request.path.startswith('/api/'):
            return None
        
        # 检查用户是否已认证
        if not hasattr(request, 'user') or not request.user.is_authenticated:
            return JsonResponse({
                'code': 401,
                'msg': '请先登录',
                'data': None
            }, status=401)
        
        user = request.user
        
        # 超级用户跳过权限检查
        if user.is_superuser:
            log_permission_check(
                user,
                action='middleware_check',
                resource=request.path,
                result='allow',
                request=request
            )
            return None
        
        # 检查权限
        required_permission = self.get_required_permission(request.path)
        if required_permission:
            has_permission = check_permission(user, required_permission)
            
            if has_permission:
                log_permission_check(
                    user,
                    action='middleware_check',
                    resource=request.path,
                    result='allow',
                    request=request
                )
                return None
            else:
                log_permission_check(
                    user,
                    action='middleware_check',
                    resource=request.path,
                    result='deny',
                    request=request
                )
                
                logger.warning(f"User {user.username} denied access to {request.path}, required permission: {required_permission}")
                
                return JsonResponse({
                    'code': 403,
                    'msg': '权限不足',
                    'data': None
                }, status=403)
        
        # 没有配置权限的路径，默认允许访问
        return None
    
    def get_required_permission(self, path):
        """获取路径所需的权限"""
        # 精确匹配
        if path in self.permission_map:
            return self.permission_map[path]
        
        # 前缀匹配
        for prefix, permission in self.permission_map.items():
            if path.startswith(prefix):
                return permission
        
        return None
    
    def process_response(self, request, response):
        """处理响应"""
        # 可以在这里添加响应头或其他处理
        if hasattr(request, 'user') and request.user.is_authenticated:
            # 添加用户权限信息到响应头（可选）
            if request.path.startswith('/api/'):
                user = request.user
                if not user.is_superuser:
                    from .utils import get_permission_checker
                    checker = get_permission_checker(user)
                    permissions = checker.get_user_permissions()
                    # 可以在这里添加权限信息到响应头
                    # response['X-User-Permissions'] = ','.join(permissions[:10])  # 限制长度
        
        return response


class APIPermissionMiddleware(MiddlewareMixin):
    """API权限中间件（更细粒度的控制）"""
    
    def __init__(self, get_response):
        super().__init__(get_response)
        self.async_mode = False  # 设置为同步模式
        # API权限配置
        self.api_permissions = {
            # 用户相关API
            'GET:/api/user/info/': 'user.view_profile',
            'POST:/api/user/profile/': 'user.edit_profile',
            'POST:/api/user/change-password/': 'user.change_password',
            'POST:/api/user/logout/': 'user.logout',
            
            # 投注相关API
            'GET:/api/betting/games/': 'betting.view_games',
            'POST:/api/betting/place/': 'betting.place_bet',
            'GET:/api/betting/history/': 'betting.view_history',
            'GET:/api/betting/statistics/': 'betting.view_statistics',
            
            # 支付相关API
            'GET:/api/payment/methods/': 'payment.view_methods',
            'POST:/api/payment/deposit/': 'payment.deposit',
            'POST:/api/payment/withdraw/': 'payment.withdraw',
            'GET:/api/payment/history/': 'payment.view_history',
            
            # 体育数据API
            'GET:/api/sports/matches/': 'sports.view_matches',
            'GET:/api/sports/live/': 'sports.view_live',
            'GET:/api/sports/odds/': 'sports.view_odds',
            
            # 代理商API
            'GET:/api/agent/team/': 'agent.view_team',
            'GET:/api/agent/commission/': 'agent.view_commission',
            'POST:/api/agent/invite/': 'agent.invite',
        }
    
    def process_request(self, request):
        """处理API权限检查"""
        # 只处理API请求
        if not request.path.startswith('/api/'):
            return None
        
        # 跳过认证相关API
        if request.path.startswith('/api/auth/') or request.path.startswith('/api/user/login'):
            return None
        
        # 检查用户是否已认证
        if not hasattr(request, 'user') or not request.user.is_authenticated:
            return JsonResponse({
                'code': 401,
                'msg': '请先登录',
                'data': None
            }, status=401)
        
        user = request.user
        
        # 超级用户跳过权限检查
        if user.is_superuser:
            return None
        
        # 构建权限键
        permission_key = f"{request.method}:{request.path}"
        
        # 检查权限
        required_permission = self.api_permissions.get(permission_key)
        if required_permission:
            has_permission = check_permission(user, required_permission)
            
            if not has_permission:
                log_permission_check(
                    user,
                    action='api_permission_check',
                    resource=permission_key,
                    result='deny',
                    request=request
                )
                
                logger.warning(f"User {user.username} denied API access to {permission_key}, required permission: {required_permission}")
                
                return JsonResponse({
                    'code': 403,
                    'msg': '权限不足',
                    'data': None
                }, status=403)
        
        return None
