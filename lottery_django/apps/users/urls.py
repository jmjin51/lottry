"""
用户URL配置（整合会员管理功能）
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'users'

# DRF路由器
router = DefaultRouter()
router.register(r'groups', views.UserGroupViewSet)
router.register(r'users', views.UserViewSet)
router.register(r'balances', views.UserBalanceViewSet)
router.register(r'points', views.UserPointsViewSet)
router.register(r'logs', views.UserLogViewSet)
router.register(r'withdraws', views.UserWithdrawViewSet)

urlpatterns = [
    # 用户认证相关
    path('check-in/', views.user_check_in, name='check_in'),
    path('login/', views.user_login, name='login'),
    path('register/', views.user_register, name='register'),
    path('logout/', views.logout, name='logout'),
    
    # 用户信息相关
    path('info/', views.user_info, name='user_info'),
    path('profile/', views.update_profile, name='update_profile'),
    path('change-password/', views.change_password, name='change_password'),
    
    # 验证码相关
    path('send-captcha/', views.send_captcha, name='send_captcha'),
    
    # 系统配置相关
    path('account-type/', views.account_type, name='account_type'),
    
    # 会员管理相关API
    path('', include(router.urls)),
    path('dashboard/', views.UserDashboardView.as_view({'get': 'list'}), name='user-dashboard'),
    path('statistics/', views.UserStatisticsView.as_view({'get': 'list'}), name='user-statistics'),
]
