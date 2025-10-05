"""
短信管理Django Admin配置
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe

from .models import (
    SMSConfig, SMSTemplateVariable, SMSTemplate, 
    SMSSendRecord, SMSBlacklist
)


@admin.register(SMSConfig)
class SMSConfigAdmin(admin.ModelAdmin):
    """短信配置管理"""
    list_display = [
        'config_name', 'config_type', 'provider_name', 
        'status', 'is_default', 'total_sent', 'success_rate', 'created_at'
    ]
    list_filter = ['config_type', 'status', 'is_default', 'created_at']
    search_fields = ['config_name', 'provider_name', 'sign_name']
    readonly_fields = ['config_id', 'total_sent', 'success_count', 'failure_count', 'created_at', 'updated_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('config_id', 'config_name', 'config_type', 'provider_name', 'status', 'is_default')
        }),
        ('配置参数', {
            'fields': ('access_key', 'secret_key', 'region', 'endpoint'),
            'classes': ('collapse',)
        }),
        ('短信参数', {
            'fields': ('sign_name', 'template_code')
        }),
        ('限制参数', {
            'fields': ('daily_limit', 'rate_limit')
        }),
        ('统计信息', {
            'fields': ('total_sent', 'success_count', 'failure_count'),
            'classes': ('collapse',)
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )
    
    def success_rate(self, obj):
        """成功率"""
        if obj.total_sent > 0:
            rate = (obj.success_count / obj.total_sent) * 100
            color = 'green' if rate >= 90 else 'orange' if rate >= 70 else 'red'
            return format_html(
                '<span style="color: {};">{:.1f}%</span>',
                color, rate
            )
        return '-'
    success_rate.short_description = '成功率'
    
    def save_model(self, request, obj, form, change):
        """保存模型"""
        if not change:  # 新建时
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(SMSTemplateVariable)
class SMSTemplateVariableAdmin(admin.ModelAdmin):
    """短信模板变量管理"""
    list_display = [
        'variable_name', 'variable_code', 'variable_type', 
        'is_required', 'is_active', 'created_at'
    ]
    list_filter = ['variable_type', 'is_required', 'is_active', 'created_at']
    search_fields = ['variable_name', 'variable_code', 'description']
    readonly_fields = ['variable_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('variable_id', 'variable_name', 'variable_code', 'variable_type', 'is_active')
        }),
        ('变量配置', {
            'fields': ('default_value', 'description', 'example_value', 'is_required')
        }),
        ('验证规则', {
            'fields': ('min_length', 'max_length', 'regex_pattern'),
            'classes': ('collapse',)
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        """保存模型"""
        if not change:  # 新建时
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(SMSTemplate)
class SMSTemplateAdmin(admin.ModelAdmin):
    """短信模板管理"""
    list_display = [
        'template_name', 'template_code', 'template_type', 
        'status', 'audit_status', 'is_default', 'total_sent', 'created_at'
    ]
    list_filter = ['template_type', 'status', 'audit_status', 'is_default', 'created_at']
    search_fields = ['template_name', 'template_code', 'template_content']
    readonly_fields = [
        'template_id', 'total_sent', 'success_count', 'failure_count', 
        'created_at', 'updated_at', 'audited_at'
    ]
    filter_horizontal = ['template_variables']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('template_id', 'template_name', 'template_code', 'template_type', 'status', 'is_default')
        }),
        ('模板内容', {
            'fields': ('template_content', 'template_variables')
        }),
        ('配置关联', {
            'fields': ('sms_config',)
        }),
        ('审核信息', {
            'fields': ('audit_status', 'audit_comment', 'audited_at', 'audited_by'),
            'classes': ('collapse',)
        }),
        ('统计信息', {
            'fields': ('total_sent', 'success_count', 'failure_count'),
            'classes': ('collapse',)
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        """保存模型"""
        if not change:  # 新建时
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        """优化查询"""
        return super().get_queryset(request).select_related('sms_config', 'audited_by', 'created_by')


@admin.register(SMSSendRecord)
class SMSSendRecordAdmin(admin.ModelAdmin):
    """短信发送记录管理"""
    list_display = [
        'phone_number', 'template_name', 'config_name', 
        'status', 'sent_at', 'created_at'
    ]
    list_filter = ['status', 'template__template_type', 'sms_config__config_type', 'created_at']
    search_fields = ['phone_number', 'template__template_name', 'content']
    readonly_fields = [
        'record_id', 'content', 'variables', 'provider_message_id', 
        'provider_response', 'created_at', 'sent_at', 'completed_at'
    ]
    
    fieldsets = (
        ('发送信息', {
            'fields': ('record_id', 'phone_number', 'template', 'sms_config', 'status')
        }),
        ('内容信息', {
            'fields': ('content', 'variables'),
            'classes': ('collapse',)
        }),
        ('服务商信息', {
            'fields': ('provider_message_id', 'provider_response', 'error_message'),
            'classes': ('collapse',)
        }),
        ('时间信息', {
            'fields': ('created_at', 'sent_at', 'completed_at', 'sent_by'),
            'classes': ('collapse',)
        }),
    )
    
    def template_name(self, obj):
        """模板名称"""
        return obj.template.template_name
    template_name.short_description = '模板名称'
    
    def config_name(self, obj):
        """配置名称"""
        return obj.sms_config.config_name
    config_name.short_description = '配置名称'
    
    def get_queryset(self, request):
        """优化查询"""
        return super().get_queryset(request).select_related('template', 'sms_config', 'sent_by')
    
    def has_add_permission(self, request):
        """禁止添加"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """禁止修改"""
        return False


@admin.register(SMSBlacklist)
class SMSBlacklistAdmin(admin.ModelAdmin):
    """短信黑名单管理"""
    list_display = [
        'blacklist_type', 'blacklist_value', 'reason', 
        'created_at', 'expires_at', 'is_expired'
    ]
    list_filter = ['blacklist_type', 'created_at']
    search_fields = ['blacklist_value', 'reason']
    readonly_fields = ['blacklist_id', 'created_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('blacklist_id', 'blacklist_type', 'blacklist_value', 'reason')
        }),
        ('时间信息', {
            'fields': ('created_at', 'expires_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )
    
    def is_expired(self, obj):
        """是否过期"""
        if obj.expires_at:
            from django.utils import timezone
            is_expired = obj.expires_at < timezone.now()
            color = 'red' if is_expired else 'green'
            text = '已过期' if is_expired else '未过期'
            return format_html('<span style="color: {};">{}</span>', color, text)
        return '永不过期'
    is_expired.short_description = '过期状态'
    
    def save_model(self, request, obj, form, change):
        """保存模型"""
        if not change:  # 新建时
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


# 自定义管理站点
class SMSManagementAdminSite(admin.AdminSite):
    """短信管理自定义管理站点"""
    site_header = '短信管理系统'
    site_title = '短信管理'
    index_title = '短信管理后台'
    
    def get_urls(self):
        """自定义URL"""
        from django.urls import path
        urls = super().get_urls()
        
        # 添加自定义视图
        custom_urls = [
            path('sms-analytics/', self.admin_view(self.sms_analytics_view), name='sms_analytics'),
            path('sms-test/', self.admin_view(self.sms_test_view), name='sms_test'),
        ]
        
        return custom_urls + urls
    
    def sms_analytics_view(self, request):
        """短信分析视图"""
        from django.shortcuts import render
        from .services import SMSAnalyticsService
        
        # 获取统计数据
        stats = SMSAnalyticsService.get_send_statistics(30)
        success_rate = SMSAnalyticsService.get_success_rate(30)
        
        context = {
            'stats': stats,
            'success_rate': success_rate,
            'title': '短信发送统计',
        }
        
        return render(request, 'admin/sms_management/sms_analytics.html', context)
    
    def sms_test_view(self, request):
        """短信测试视图"""
        from django.shortcuts import render
        from .models import SMSConfig, SMSTemplate
        
        configs = SMSConfig.objects.filter(status='active')
        templates = SMSTemplate.objects.filter(status='active')
        
        context = {
            'configs': configs,
            'templates': templates,
            'title': '短信发送测试',
        }
        
        return render(request, 'admin/sms_management/sms_test.html', context)


# 创建自定义管理站点实例
sms_admin_site = SMSManagementAdminSite(name='sms_admin')