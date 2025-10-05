"""
权限管理URL配置
"""
from django.urls import path
from . import views

app_name = 'permissions'

urlpatterns = [
    # 用户权限相关
    path('user-permissions/', views.user_permissions, name='user_permissions'),
    path('check-permission/', views.check_permission_api, name='check_permission'),
    path('user-menu/', views.user_menu, name='user_menu'),
    
    # 权限组管理
    path('groups/', views.PermissionGroupListCreateView.as_view(), name='group_list_create'),
    path('groups/<int:pk>/', views.PermissionGroupDetailView.as_view(), name='group_detail'),
    
    # 权限规则管理
    path('rules/', views.PermissionRuleListCreateView.as_view(), name='rule_list_create'),
    path('rules/<int:pk>/', views.PermissionRuleDetailView.as_view(), name='rule_detail'),
    
    # 用户组关系管理
    path('user-groups/', views.UserGroupAccessListCreateView.as_view(), name='user_group_list_create'),
    path('user-groups/<int:pk>/', views.UserGroupAccessDetailView.as_view(), name='user_group_detail'),
    
    # 用户权限管理
    path('user-permissions/', views.UserPermissionListCreateView.as_view(), name='user_permission_list_create'),
    path('user-permissions/<int:pk>/', views.UserPermissionListCreateView.as_view(), name='user_permission_detail'),
    
    # 权限日志
    path('logs/', views.PermissionLogListView.as_view(), name='permission_log_list'),
    
    # 批量操作
    path('assign-user-groups/', views.assign_user_groups, name='assign_user_groups'),
    path('assign-group-permissions/', views.assign_group_permissions, name='assign_group_permissions'),
]
