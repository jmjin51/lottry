"""
数据分析URL配置
"""
from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    # 数据分析仪表板
    path('dashboard/', views.AnalyticsDashboardView.as_view(), name='analytics_dashboard'),
    
    # 用户行为跟踪
    path('behavior/track/', views.track_user_behavior, name='track_behavior'),
    path('user/<int:user_id>/', views.get_user_analytics, name='user_analytics'),
    
    # 系统指标
    path('metrics/system/', views.get_system_metrics, name='system_metrics'),
    path('metrics/business/', views.get_business_metrics, name='business_metrics'),
    
    # 告警管理
    path('alerts/', views.get_alerts, name='alerts'),
]
