"""
缓存管理URL配置
"""
from django.urls import path
from . import views
from . import upgrade_views

app_name = 'cache'

urlpatterns = [
    # 基础缓存统计和监控
    path('stats/', views.cache_stats, name='cache_stats'),
    path('health/', views.cache_health, name='cache_health'),
    path('keys/', views.cache_keys_info, name='cache_keys_info'),
    path('performance/', views.cache_performance, name='cache_performance'),
    path('alerts/', views.cache_alerts, name='cache_alerts'),
    
    # 基础缓存操作
    path('clear/', views.cache_clear, name='cache_clear'),
    path('warmup/', views.cache_warmup, name='cache_warmup'),
    path('preload/', views.cache_preload, name='cache_preload'),
    path('reset-metrics/', views.cache_reset_metrics, name='cache_reset_metrics'),
    
    # 基础缓存失效
    path('invalidate/user/', views.cache_invalidate_user, name='cache_invalidate_user'),
    path('invalidate/match/', views.cache_invalidate_match, name='cache_invalidate_match'),
    path('invalidate/league/', views.cache_invalidate_league, name='cache_invalidate_league'),
    path('invalidate/team/', views.cache_invalidate_team, name='cache_invalidate_team'),
    
    # 缓存策略升级API
    path('upgrade/warmup/', upgrade_views.cache_warmup_view, name='cache_upgrade_warmup'),
    path('upgrade/monitor/', upgrade_views.cache_monitor_view, name='cache_upgrade_monitor'),
    path('upgrade/alert/', upgrade_views.cache_alert_view, name='cache_upgrade_alert'),
    path('upgrade/stats/', upgrade_views.cache_stats_view, name='cache_upgrade_stats'),
    path('upgrade/health/', upgrade_views.cache_health_view, name='cache_upgrade_health'),
    path('upgrade/invalidate/', upgrade_views.cache_invalidate_view, name='cache_upgrade_invalidate'),
    path('upgrade/config/', upgrade_views.cache_config_view, name='cache_upgrade_config'),
    path('upgrade/clear/', upgrade_views.cache_clear_view, name='cache_upgrade_clear'),
    path('upgrade/dashboard/', upgrade_views.cache_dashboard_view, name='cache_upgrade_dashboard'),
]
