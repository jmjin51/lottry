"""
监控模块管理界面
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import ErrorLog, LogEntry


@admin.register(ErrorLog)
class ErrorLogAdmin(admin.ModelAdmin):
    """错误日志管理"""
    list_display = [
        'id', 'error_type', 'severity', 'error_message_short', 
        'user_id', 'ip_address', 'timestamp', 'resolved', 'resolved_by'
    ]
    list_filter = [
        'error_type', 'severity', 'resolved', 'timestamp'
    ]
    search_fields = [
        'error_message', 'request_path', 'user_id', 'ip_address'
    ]
    readonly_fields = [
        'timestamp', 'error_traceback', 'request_data', 'additional_info'
    ]
    fieldsets = (
        ('基本信息', {
            'fields': ('error_type', 'severity', 'error_message', 'error_traceback')
        }),
        ('请求信息', {
            'fields': ('request_path', 'request_method', 'user_id', 'ip_address', 'user_agent')
        }),
        ('响应信息', {
            'fields': ('response_status', 'request_data', 'additional_info')
        }),
        ('处理状态', {
            'fields': ('resolved', 'resolved_at', 'resolved_by')
        }),
        ('时间信息', {
            'fields': ('timestamp',)
        }),
    )
    
    def error_message_short(self, obj):
        """错误消息简短显示"""
        return obj.error_message[:50] + '...' if len(obj.error_message) > 50 else obj.error_message
    error_message_short.short_description = '错误消息'
    
    def get_queryset(self, request):
        """优化查询"""
        return super().get_queryset(request).select_related('resolved_by')
    
    actions = ['mark_as_resolved', 'mark_as_unresolved']
    
    def mark_as_resolved(self, request, queryset):
        """标记为已解决"""
        updated = queryset.update(
            resolved=True,
            resolved_at=timezone.now(),
            resolved_by=request.user
        )
        self.message_user(request, f'{updated} 个错误已标记为已解决')
    mark_as_resolved.short_description = '标记为已解决'
    
    def mark_as_unresolved(self, request, queryset):
        """标记为未解决"""
        updated = queryset.update(
            resolved=False,
            resolved_at=None,
            resolved_by=None
        )
        self.message_user(request, f'{updated} 个错误已标记为未解决')
    mark_as_unresolved.short_description = '标记为未解决'


@admin.register(LogEntry)
class LogEntryAdmin(admin.ModelAdmin):
    """日志条目管理"""
    list_display = [
        'id', 'level', 'category', 'message_short', 'module', 
        'user_id', 'ip_address', 'timestamp'
    ]
    list_filter = [
        'level', 'category', 'timestamp', 'module'
    ]
    search_fields = [
        'message', 'module', 'function', 'user_id', 'ip_address'
    ]
    readonly_fields = [
        'timestamp', 'extra_data'
    ]
    fieldsets = (
        ('基本信息', {
            'fields': ('level', 'category', 'message')
        }),
        ('代码信息', {
            'fields': ('module', 'function', 'line_number')
        }),
        ('请求信息', {
            'fields': ('user_id', 'ip_address', 'request_path', 'request_method')
        }),
        ('额外信息', {
            'fields': ('extra_data', 'timestamp')
        }),
    )
    
    def message_short(self, obj):
        """消息简短显示"""
        return obj.message[:50] + '...' if len(obj.message) > 50 else obj.message
    message_short.short_description = '消息'
    
    def get_queryset(self, request):
        """优化查询"""
        return super().get_queryset(request)
    
    def has_add_permission(self, request):
        """禁止手动添加日志"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """禁止修改日志"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """禁止删除日志"""
        return False