"""
安全相关URL路由
"""
from django.urls import path
from . import views

app_name = 'security'

urlpatterns = [
    # 安全仪表板
    path('dashboard/', views.SecurityDashboardView.as_view(), name='security_dashboard'),
    
    # 密码安全
    path('password/validate/', views.PasswordSecurityView.as_view(), name='password_validate'),
    path('password/generate/', views.PasswordSecurityView.as_view(), name='password_generate'),
    
    # 双因素认证
    path('2fa/', views.TwoFactorAuthView.as_view(), name='two_factor_auth'),
    path('2fa/enable/', views.TwoFactorAuthView.as_view(), name='two_factor_enable'),
    path('2fa/verify/', views.TwoFactorAuthView.as_view(), name='two_factor_verify'),
    path('2fa/disable/', views.TwoFactorAuthView.as_view(), name='two_factor_disable'),
    
    # 安全头
    path('headers/', views.security_headers, name='security_headers'),
    
    # 漏洞扫描
    path('vulnerability-scan/', views.vulnerability_scan, name='vulnerability_scan'),
    
    # 数据脱敏
    path('data-masking/', views.data_masking, name='data_masking'),
    
    # 设备管理
    path('devices/', views.DeviceManagementView.as_view(), name='device_management'),
    path('devices/<uuid:device_id>/', views.DeviceDetailView.as_view(), name='device_detail'),
    path('devices/<uuid:device_id>/security/', views.DeviceSecurityView.as_view(), name='device_security'),
    path('devices/fingerprint/verify/', views.device_fingerprint_verify, name='device_fingerprint_verify'),
    path('devices/statistics/', views.device_statistics, name='device_statistics'),
]