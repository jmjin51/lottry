"""
权限管理API视图
"""
from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from django.db import transaction
from .models import PermissionGroup, PermissionRule, UserGroupAccess, UserPermission, PermissionLog
from .serializers import (
    PermissionGroupSerializer, PermissionRuleSerializer,
    UserGroupAccessSerializer, UserPermissionSerializer,
    PermissionLogSerializer
)
from .utils import get_permission_checker, get_user_menu_permissions, clear_user_permission_cache
from .decorators import require_permission, require_superuser
import json

User = get_user_model()


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_permissions(request):
    """获取用户权限信息"""
    user = request.user
    checker = get_permission_checker(user)
    
    # 获取用户权限组
    groups = checker.get_user_groups()
    
    # 获取用户权限规则
    rules = checker.get_user_permissions()
    
    # 获取用户菜单权限
    menus = get_user_menu_permissions(user)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': {
            'groups': groups,
            'rules': rules,
            'menus': menus,
            'is_superuser': user.is_superuser,
            'is_staff': user.is_staff,
        }
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_permission_api(request):
    """检查用户权限API"""
    permission_name = request.GET.get('permission')
    if not permission_name:
        return Response({
            'code': 400,
            'msg': '权限名称不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    user = request.user
    checker = get_permission_checker(user)
    has_permission = checker.has_permission(permission_name)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': {
            'permission': permission_name,
            'has_permission': has_permission,
            'user_id': user.id,
            'username': user.username,
        }
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_menu(request):
    """获取用户菜单"""
    user = request.user
    menus = get_user_menu_permissions(user)
    
    # 构建菜单树
    menu_tree = build_menu_tree(menus)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': menu_tree
    })


def build_menu_tree(menus):
    """构建菜单树"""
    menu_dict = {}
    root_menus = []
    
    # 创建菜单字典
    for menu in menus:
        menu_dict[menu['id']] = {
            'id': menu['id'],
            'name': menu['name'],
            'title': menu['title'],
            'url': menu['url'],
            'icon': menu['icon'],
            'children': []
        }
    
    # 构建树结构
    for menu in menus:
        if menu['parent_id'] is None:
            root_menus.append(menu_dict[menu['id']])
        else:
            parent_id = menu['parent_id']
            if parent_id in menu_dict:
                menu_dict[parent_id]['children'].append(menu_dict[menu['id']])
    
    return root_menus


class PermissionGroupListCreateView(generics.ListCreateAPIView):
    """权限组列表和创建视图"""
    queryset = PermissionGroup.objects.all()
    serializer_class = PermissionGroupSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """过滤查询集"""
        queryset = super().get_queryset()
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset.order_by('sort_order', 'id')
    
    def perform_create(self, serializer):
        """创建权限组"""
        serializer.save()


class PermissionGroupDetailView(generics.RetrieveUpdateDestroyAPIView):
    """权限组详情视图"""
    queryset = PermissionGroup.objects.all()
    serializer_class = PermissionGroupSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_update(self, serializer):
        """更新权限组"""
        instance = serializer.save()
        # 清除相关用户的权限缓存
        user_ids = UserGroupAccess.objects.filter(group=instance).values_list('user_id', flat=True)
        for user_id in user_ids:
            clear_user_permission_cache(user_id)
    
    def perform_destroy(self, instance):
        """删除权限组"""
        # 清除相关用户的权限缓存
        user_ids = UserGroupAccess.objects.filter(group=instance).values_list('user_id', flat=True)
        for user_id in user_ids:
            clear_user_permission_cache(user_id)
        instance.delete()


class PermissionRuleListCreateView(generics.ListCreateAPIView):
    """权限规则列表和创建视图"""
    queryset = PermissionRule.objects.all()
    serializer_class = PermissionRuleSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """过滤查询集"""
        queryset = super().get_queryset()
        status_filter = self.request.query_params.get('status')
        module_filter = self.request.query_params.get('module')
        is_menu = self.request.query_params.get('is_menu')
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if module_filter:
            queryset = queryset.filter(module=module_filter)
        if is_menu is not None:
            queryset = queryset.filter(is_menu=is_menu.lower() == 'true')
        
        return queryset.order_by('level', 'sort_order', 'id')


class PermissionRuleDetailView(generics.RetrieveUpdateDestroyAPIView):
    """权限规则详情视图"""
    queryset = PermissionRule.objects.all()
    serializer_class = PermissionRuleSerializer
    permission_classes = [IsAuthenticated]


class UserGroupAccessListCreateView(generics.ListCreateAPIView):
    """用户组关系列表和创建视图"""
    queryset = UserGroupAccess.objects.all()
    serializer_class = UserGroupAccessSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """过滤查询集"""
        queryset = super().get_queryset()
        user_id = self.request.query_params.get('user_id')
        group_id = self.request.query_params.get('group_id')
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if group_id:
            queryset = queryset.filter(group_id=group_id)
        
        return queryset.select_related('user', 'group')
    
    def perform_create(self, serializer):
        """创建用户组关系"""
        instance = serializer.save()
        # 清除用户权限缓存
        clear_user_permission_cache(instance.user_id)
    
    def perform_destroy(self, instance):
        """删除用户组关系"""
        user_id = instance.user_id
        instance.delete()
        # 清除用户权限缓存
        clear_user_permission_cache(user_id)


class UserGroupAccessDetailView(generics.RetrieveUpdateDestroyAPIView):
    """用户组关系详情视图"""
    queryset = UserGroupAccess.objects.all()
    serializer_class = UserGroupAccessSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_update(self, serializer):
        """更新用户组关系"""
        instance = serializer.save()
        # 清除用户权限缓存
        clear_user_permission_cache(instance.user_id)
    
    def perform_destroy(self, instance):
        """删除用户组关系"""
        user_id = instance.user_id
        instance.delete()
        # 清除用户权限缓存
        clear_user_permission_cache(user_id)


class UserPermissionListCreateView(generics.ListCreateAPIView):
    """用户权限列表和创建视图"""
    queryset = UserPermission.objects.all()
    serializer_class = UserPermissionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """过滤查询集"""
        queryset = super().get_queryset()
        user_id = self.request.query_params.get('user_id')
        rule_id = self.request.query_params.get('rule_id')
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if rule_id:
            queryset = queryset.filter(rule_id=rule_id)
        
        return queryset.select_related('user', 'rule')
    
    def perform_create(self, serializer):
        """创建用户权限"""
        instance = serializer.save()
        # 清除用户权限缓存
        clear_user_permission_cache(instance.user_id)
    
    def perform_destroy(self, instance):
        """删除用户权限"""
        user_id = instance.user_id
        instance.delete()
        # 清除用户权限缓存
        clear_user_permission_cache(user_id)


class PermissionLogListView(generics.ListAPIView):
    """权限日志列表视图"""
    queryset = PermissionLog.objects.all()
    serializer_class = PermissionLogSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """过滤查询集"""
        queryset = super().get_queryset()
        user_id = self.request.query_params.get('user_id')
        action = self.request.query_params.get('action')
        result = self.request.query_params.get('result')
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if action:
            queryset = queryset.filter(action=action)
        if result:
            queryset = queryset.filter(result=result)
        
        return queryset.select_related('user').order_by('-create_time')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def assign_user_groups(request):
    """批量分配用户组"""
    user_id = request.data.get('user_id')
    group_ids = request.data.get('group_ids', [])
    
    if not user_id:
        return Response({
            'code': 400,
            'msg': '用户ID不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '用户不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    
    with transaction.atomic():
        # 删除现有关系
        UserGroupAccess.objects.filter(user=user).delete()
        
        # 创建新关系
        for group_id in group_ids:
            try:
                group = PermissionGroup.objects.get(id=group_id, status='active')
                UserGroupAccess.objects.create(user=user, group=group)
            except PermissionGroup.DoesNotExist:
                continue
    
    # 清除用户权限缓存
    clear_user_permission_cache(user_id)
    
    return Response({
        'code': 200,
        'msg': '用户组分配成功',
        'data': None
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def assign_group_permissions(request):
    """批量分配权限组权限"""
    group_id = request.data.get('group_id')
    rule_names = request.data.get('rule_names', [])
    
    if not group_id:
        return Response({
            'code': 400,
            'msg': '权限组ID不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        group = PermissionGroup.objects.get(id=group_id)
    except PermissionGroup.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '权限组不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    
    # 更新权限组规则
    group.set_rules_list(rule_names)
    group.save()
    
    # 清除相关用户的权限缓存
    user_ids = UserGroupAccess.objects.filter(group=group).values_list('user_id', flat=True)
    for user_id in user_ids:
        clear_user_permission_cache(user_id)
    
    return Response({
        'code': 200,
        'msg': '权限组权限分配成功',
        'data': None
    })
