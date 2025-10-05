"""
监控模块URL配置
"""
from django.urls import path
from . import views

app_name = 'monitoring'

urlpatterns = [
    # 监控仪表板
    path('dashboard/', views.monitoring_dashboard, name='monitoring_dashboard'),
    
    # 系统健康检查
    path('health/', views.system_health, name='system_health'),
    
    # 系统指标
    path('metrics/', views.system_metrics, name='system_metrics'),
    
    # 错误相关
    path('errors/statistics/', views.error_statistics, name='error_statistics'),
    path('errors/trends/', views.error_trends, name='error_trends'),
    path('errors/list/', views.error_list, name='error_list'),
    path('errors/resolve/', views.resolve_error, name='resolve_error'),
    
    # 日志相关
    path('logs/statistics/', views.log_statistics, name='log_statistics'),
    path('logs/search/', views.log_search, name='log_search'),
    path('logs/patterns/', views.log_patterns, name='log_patterns'),
    
    # 告警
    path('alerts/', views.active_alerts, name='active_alerts'),
    
    # 用户日志
    path('user/logs/', views.user_logs, name='user_logs'),
]
