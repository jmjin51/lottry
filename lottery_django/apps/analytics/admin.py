"""
数据分析管理后台
"""
from django.contrib import admin
from .models import UserBehavior, SystemMetrics, BusinessMetrics, AlertRule, Alert


@admin.register(UserBehavior)
class UserBehaviorAdmin(admin.ModelAdmin):
    list_display = ['user', 'action_type', 'ip_address', 'timestamp']
    list_filter = ['action_type', 'timestamp']
    search_fields = ['user__username', 'ip_address']
    readonly_fields = ['timestamp']
    date_hierarchy = 'timestamp'


@admin.register(SystemMetrics)
class SystemMetricsAdmin(admin.ModelAdmin):
    list_display = ['metric_type', 'metric_name', 'metric_value', 'metric_unit', 'timestamp']
    list_filter = ['metric_type', 'timestamp']
    search_fields = ['metric_name']
    readonly_fields = ['timestamp']
    date_hierarchy = 'timestamp'


@admin.register(BusinessMetrics)
class BusinessMetricsAdmin(admin.ModelAdmin):
    list_display = ['metric_type', 'metric_name', 'metric_value', 'metric_unit', 'date']
    list_filter = ['metric_type', 'date']
    search_fields = ['metric_name']
    date_hierarchy = 'date'


@admin.register(AlertRule)
class AlertRuleAdmin(admin.ModelAdmin):
    list_display = ['name', 'metric_type', 'condition', 'threshold', 'severity', 'is_active']
    list_filter = ['metric_type', 'severity', 'is_active']
    search_fields = ['name', 'description']


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ['title', 'rule', 'severity', 'status', 'triggered_at']
    list_filter = ['severity', 'status', 'triggered_at']
    search_fields = ['title', 'message']
    readonly_fields = ['triggered_at']
    date_hierarchy = 'triggered_at'
