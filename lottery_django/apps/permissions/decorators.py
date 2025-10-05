"""
权限装饰器
"""
from functools import wraps
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
# available_attrs is deprecated in Django 5.2+
try:
    from django.utils.decorators import available_attrs
except ImportError:
    from functools import WRAPPER_ASSIGNMENTS as available_attrs
from .utils import check_permission, check_permissions, log_permission_check
import logging

logger = logging.getLogger('lottery_django.permissions')


def require_permission(permission_name: str, require_all: bool = False):
    """
    权限装饰器
    
    Args:
        permission_name: 权限名称，可以是字符串或字符串列表
        require_all: 当permission_name是列表时，是否要求拥有所有权限
    """
    def decorator(view_func):
        @wraps(view_func, assigned=available_attrs)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            user = request.user
            
            # 检查权限
            if isinstance(permission_name, str):
                has_perm = check_permission(user, permission_name)
                perm_names = [permission_name]
            else:
                has_perm = check_permissions(user, permission_name, require_all)
                perm_names = permission_name
            
            if has_perm:
                # 记录权限检查日志
                log_permission_check(
                    user,
                    action='access',
                    resource=request.path,
                    result='allow',
                    request=request
                )
                return view_func(request, *args, **kwargs)
            else:
                # 记录权限检查日志
                log_permission_check(
                    user,
                    action='access',
                    resource=request.path,
                    result='deny',
                    request=request
                )
                
                logger.warning(f"User {user.username} denied access to {request.path}, required permissions: {perm_names}")
                
                return JsonResponse({
                    'code': 403,
                    'msg': '权限不足',
                    'data': None
                }, status=403)
        
        return _wrapped_view
    return decorator


def require_any_permission(*permission_names):
    """
    要求拥有任意一个权限的装饰器
    
    Args:
        *permission_names: 权限名称列表
    """
    return require_permission(list(permission_names), require_all=False)


def require_all_permissions(*permission_names):
    """
    要求拥有所有权限的装饰器
    
    Args:
        *permission_names: 权限名称列表
    """
    return require_permission(list(permission_names), require_all=True)


def require_superuser(view_func):
    """
    要求超级用户权限的装饰器
    """
    @wraps(view_func, assigned=available_attrs)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        user = request.user
        
        if user.is_superuser:
            log_permission_check(
                user,
                action='superuser_access',
                resource=request.path,
                result='allow',
                request=request
            )
            return view_func(request, *args, **kwargs)
        else:
            log_permission_check(
                user,
                action='superuser_access',
                resource=request.path,
                result='deny',
                request=request
            )
            
            logger.warning(f"User {user.username} denied superuser access to {request.path}")
            
            return JsonResponse({
                'code': 403,
                'msg': '需要超级用户权限',
                'data': None
            }, status=403)
    
    return _wrapped_view


def require_staff(view_func):
    """
    要求员工权限的装饰器
    """
    @wraps(view_func, assigned=available_attrs)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        user = request.user
        
        if user.is_staff or user.is_superuser:
            log_permission_check(
                user,
                action='staff_access',
                resource=request.path,
                result='allow',
                request=request
            )
            return view_func(request, *args, **kwargs)
        else:
            log_permission_check(
                user,
                action='staff_access',
                resource=request.path,
                result='deny',
                request=request
            )
            
            logger.warning(f"User {user.username} denied staff access to {request.path}")
            
            return JsonResponse({
                'code': 403,
                'msg': '需要员工权限',
                'data': None
            }, status=403)
    
    return _wrapped_view


def permission_required(permission_name: str, require_all: bool = False):
    """
    类视图权限装饰器
    
    Args:
        permission_name: 权限名称
        require_all: 是否要求拥有所有权限
    """
    def decorator(cls):
        original_dispatch = cls.dispatch
        
        @wraps(original_dispatch)
        def dispatch(self, request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse({
                    'code': 401,
                    'msg': '请先登录',
                    'data': None
                }, status=401)
            
            user = request.user
            
            # 检查权限
            if isinstance(permission_name, str):
                has_perm = check_permission(user, permission_name)
                perm_names = [permission_name]
            else:
                has_perm = check_permissions(user, permission_name, require_all)
                perm_names = permission_name
            
            if has_perm:
                # 记录权限检查日志
                log_permission_check(
                    user,
                    action='class_view_access',
                    resource=request.path,
                    result='allow',
                    request=request
                )
                return original_dispatch(self, request, *args, **kwargs)
            else:
                # 记录权限检查日志
                log_permission_check(
                    user,
                    action='class_view_access',
                    resource=request.path,
                    result='deny',
                    request=request
                )
                
                logger.warning(f"User {user.username} denied access to {request.path}, required permissions: {perm_names}")
                
                return JsonResponse({
                    'code': 403,
                    'msg': '权限不足',
                    'data': None
                }, status=403)
        
        cls.dispatch = dispatch
        return cls
    
    return decorator


def api_permission_required(permission_name: str, require_all: bool = False):
    """
    API视图权限装饰器，返回统一的API响应格式
    
    Args:
        permission_name: 权限名称
        require_all: 是否要求拥有所有权限
    """
    def decorator(view_func):
        @wraps(view_func, assigned=available_attrs)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            user = request.user
            
            # 检查权限
            if isinstance(permission_name, str):
                has_perm = check_permission(user, permission_name)
                perm_names = [permission_name]
            else:
                has_perm = check_permissions(user, permission_name, require_all)
                perm_names = permission_name
            
            if has_perm:
                # 记录权限检查日志
                log_permission_check(
                    user,
                    action='api_access',
                    resource=request.path,
                    result='allow',
                    request=request
                )
                return view_func(request, *args, **kwargs)
            else:
                # 记录权限检查日志
                log_permission_check(
                    user,
                    action='api_access',
                    resource=request.path,
                    result='deny',
                    request=request
                )
                
                logger.warning(f"User {user.username} denied API access to {request.path}, required permissions: {perm_names}")
                
                return JsonResponse({
                    'code': 403,
                    'msg': '权限不足',
                    'data': None
                }, status=403)
        
        return _wrapped_view
    return decorator
