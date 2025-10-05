"""
安全模块管理界面
"""
from django.contrib import admin
from .models import SecurityEvent, SecurityAuditLog, SecurityViolation


@admin.register(SecurityEvent)
class SecurityEventAdmin(admin.ModelAdmin):
    """安全事件管理"""
    list_display = [
        'event_type', 'severity', 'user', 'ip_address', 
        'request_method', 'request_path', 'timestamp'
    ]
    list_filter = [
        'event_type', 'severity', 'timestamp', 'user'
    ]
    search_fields = [
        'user__username', 'ip_address', 'request_path', 'error_message'
    ]
    readonly_fields = ['timestamp']
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('event_type', 'severity', 'user', 'timestamp')
        }),
        ('请求信息', {
            'fields': ('ip_address', 'user_agent', 'request_method', 'request_path')
        }),
        ('详细信息', {
            'fields': ('request_data', 'response_status', 'error_message', 'additional_info')
        }),
        ('会话信息', {
            'fields': ('session_id',)
        }),
    )


@admin.register(SecurityAuditLog)
class SecurityAuditLogAdmin(admin.ModelAdmin):
    """安全审计日志管理"""
    list_display = [
        'action', 'resource_type', 'user', 'ip_address', 'timestamp'
    ]
    list_filter = [
        'action', 'resource_type', 'timestamp', 'user'
    ]
    search_fields = [
        'user__username', 'resource_type', 'resource_id', 'ip_address'
    ]
    readonly_fields = ['timestamp']
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('action', 'resource_type', 'resource_id', 'user', 'timestamp')
        }),
        ('变更信息', {
            'fields': ('old_values', 'new_values')
        }),
        ('请求信息', {
            'fields': ('ip_address', 'user_agent', 'session_id')
        }),
        ('附加信息', {
            'fields': ('additional_info',)
        }),
    )


@admin.register(SecurityViolation)
class SecurityViolationAdmin(admin.ModelAdmin):
    """安全违规管理"""
    list_display = [
        'violation_type', 'severity', 'user', 'ip_address', 
        'is_blocked', 'timestamp'
    ]
    list_filter = [
        'violation_type', 'severity', 'is_blocked', 'timestamp'
    ]
    search_fields = [
        'user__username', 'ip_address', 'request_path', 'description'
    ]
    readonly_fields = ['timestamp']
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('violation_type', 'severity', 'user', 'timestamp')
        }),
        ('请求信息', {
            'fields': ('ip_address', 'user_agent', 'request_method', 'request_path')
        }),
        ('违规详情', {
            'fields': ('violation_data', 'description')
        }),
        ('处理信息', {
            'fields': ('is_blocked', 'block_duration', 'resolved_at', 'resolved_by')
        }),
    )
    
    actions = ['mark_resolved', 'block_ip']
    
    def mark_resolved(self, request, queryset):
        """标记为已解决"""
        from django.utils import timezone
        updated = queryset.update(
            resolved_at=timezone.now(),
            resolved_by=request.user
        )
        self.message_user(request, f'{updated} 个违规记录已标记为已解决')
    mark_resolved.short_description = '标记为已解决'
    
    def block_ip(self, request, queryset):
        """阻止IP"""
        from django.core.cache import cache
        blocked_count = 0
        for violation in queryset:
            cache.set(f'blocked_ip:{violation.ip_address}', True, timeout=violation.block_duration)
            violation.is_blocked = True
            violation.save()
            blocked_count += 1
        self.message_user(request, f'{blocked_count} 个IP已被阻止')
    block_ip.short_description = '阻止IP'