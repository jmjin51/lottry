"""
权限验证工具
"""
from django.core.cache import cache
from django.contrib.auth import get_user_model
from django.http import HttpRequest
from typing import List, Dict, Optional
import logging

logger = logging.getLogger('lottery_django.permissions')

User = get_user_model()


class PermissionChecker:
    """权限检查器"""
    
    def __init__(self, user):
        self.user = user
        self._user_groups = None
        self._user_permissions = None
        self._user_rules = None
    
    def get_user_groups(self) -> List[Dict]:
        """获取用户所属的权限组"""
        if self._user_groups is None:
            cache_key = f'user_groups_{self.user.id}'
            self._user_groups = cache.get(cache_key)
            
            if self._user_groups is None:
                from .models import UserGroupAccess
                groups = UserGroupAccess.objects.filter(
                    user=self.user,
                    group__status='active'
                ).select_related('group').values(
                    'group__id',
                    'group__name',
                    'group__rules',
                    'group__is_super_admin'
                )
                self._user_groups = list(groups)
                cache.set(cache_key, self._user_groups, 300)  # 缓存5分钟
        
        return self._user_groups
    
    def get_user_permissions(self) -> List[str]:
        """获取用户的所有权限规则"""
        if self._user_rules is None:
            cache_key = f'user_rules_{self.user.id}'
            self._user_rules = cache.get(cache_key)
            
            if self._user_rules is None:
                groups = self.get_user_groups()
                rules = set()
                
                for group in groups:
                    if group['group__is_super_admin']:
                        rules.add('*')
                        break
                    
                    try:
                        import json
                        group_rules = json.loads(group['group__rules']) if group['group__rules'] else []
                        rules.update(group_rules)
                    except json.JSONDecodeError:
                        logger.warning(f"Invalid rules JSON for group {group['group__name']}")
                
                # 添加用户直接权限
                from .models import UserPermission
                user_permissions = UserPermission.objects.filter(
                    user=self.user,
                    granted=True
                ).values_list('rule__name', flat=True)
                rules.update(user_permissions)
                
                self._user_rules = list(rules)
                cache.set(cache_key, self._user_rules, 300)  # 缓存5分钟
        
        return self._user_rules
    
    def has_permission(self, permission_name: str) -> bool:
        """检查用户是否有指定权限"""
        if not self.user.is_authenticated:
            return False
        
        if self.user.is_superuser:
            return True
        
        rules = self.get_user_permissions()
        return permission_name in rules or '*' in rules
    
    def has_any_permission(self, permission_names: List[str]) -> bool:
        """检查用户是否有任意一个权限"""
        if not self.user.is_authenticated:
            return False
        
        if self.user.is_superuser:
            return True
        
        rules = self.get_user_permissions()
        return any(name in rules for name in permission_names) or '*' in rules
    
    def has_all_permissions(self, permission_names: List[str]) -> bool:
        """检查用户是否有所有权限"""
        if not self.user.is_authenticated:
            return False
        
        if self.user.is_superuser:
            return True
        
        rules = self.get_user_permissions()
        return all(name in rules for name in permission_names) or '*' in rules
    
    def clear_cache(self):
        """清除用户权限缓存"""
        cache.delete(f'user_groups_{self.user.id}')
        cache.delete(f'user_rules_{self.user.id}')
        self._user_groups = None
        self._user_permissions = None
        self._user_rules = None


def get_permission_checker(user) -> PermissionChecker:
    """获取权限检查器实例"""
    return PermissionChecker(user)


def check_permission(user, permission_name: str) -> bool:
    """检查用户权限的快捷函数"""
    checker = get_permission_checker(user)
    return checker.has_permission(permission_name)


def check_permissions(user, permission_names: List[str], require_all: bool = False) -> bool:
    """检查用户多个权限的快捷函数"""
    checker = get_permission_checker(user)
    if require_all:
        return checker.has_all_permissions(permission_names)
    else:
        return checker.has_any_permission(permission_names)


def get_user_menu_permissions(user) -> List[Dict]:
    """获取用户的菜单权限"""
    if not user.is_authenticated:
        return []
    
    if user.is_superuser:
        from .models import PermissionRule
        return list(PermissionRule.objects.filter(
            is_menu=True,
            status='active'
        ).values(
            'id', 'name', 'title', 'url', 'icon', 'parent_id', 'level', 'sort_order'
        ).order_by('level', 'sort_order'))
    
    checker = get_permission_checker(user)
    user_rules = checker.get_user_permissions()
    
    if '*' in user_rules:
        from .models import PermissionRule
        return list(PermissionRule.objects.filter(
            is_menu=True,
            status='active'
        ).values(
            'id', 'name', 'title', 'url', 'icon', 'parent_id', 'level', 'sort_order'
        ).order_by('level', 'sort_order'))
    
    from .models import PermissionRule
    return list(PermissionRule.objects.filter(
        name__in=user_rules,
        is_menu=True,
        status='active'
    ).values(
        'id', 'name', 'title', 'url', 'icon', 'parent_id', 'level', 'sort_order'
    ).order_by('level', 'sort_order'))


def log_permission_check(user, action: str, resource: str, result: str, request: HttpRequest = None):
    """记录权限检查日志"""
    from .models import PermissionLog
    
    ip_address = '127.0.0.1'
    user_agent = ''
    request_data = None
    
    if request:
        ip_address = request.META.get('REMOTE_ADDR', '127.0.0.1')
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        request_data = {
            'method': request.method,
            'path': request.path,
            'query_params': dict(request.GET),
        }
    
    PermissionLog.objects.create(
        user=user,
        action=action,
        resource=resource,
        result=result,
        ip_address=ip_address,
        user_agent=user_agent,
        request_data=request_data
    )


def clear_user_permission_cache(user_id: int):
    """清除用户权限缓存"""
    cache.delete(f'user_groups_{user_id}')
    cache.delete(f'user_rules_{user_id}')


def clear_all_permission_cache():
    """清除所有权限缓存"""
    from django.core.cache import cache
    # 这里可以根据实际情况实现更精确的缓存清理
    cache.clear()
