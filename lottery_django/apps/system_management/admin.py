"""
系统管理Django Admin配置
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import (
    PaymentChannel, SystemGameplay, ComplaintFeedback, 
    DomainConfig, LayoutManagement
)


@admin.register(PaymentChannel)
class PaymentChannelAdmin(admin.ModelAdmin):
    """收款渠道配置管理"""
    list_display = [
        'channel_name', 'channel_type', 'channel_code', 'status',
        'fee_rate', 'min_amount', 'max_amount', 'is_default', 'sort_order', 'created_at'
    ]
    list_filter = ['channel_type', 'status', 'is_default', 'created_at']
    search_fields = ['channel_name', 'channel_code', 'description']
    ordering = ['sort_order', 'channel_name']
    readonly_fields = ['channel_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('channel_id', 'channel_name', 'channel_type', 'channel_code', 'status')
        }),
        ('配置信息', {
            'fields': ('config_data', 'api_url', 'callback_url')
        }),
        ('费率设置', {
            'fields': ('fee_rate', 'min_amount', 'max_amount')
        }),
        ('状态设置', {
            'fields': ('is_default', 'sort_order')
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at', 'created_by')
        }),
        ('备注信息', {
            'fields': ('description', 'remark')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')
    
    def save_model(self, request, obj, form, change):
        if not change:  # 新建时设置创建人
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(SystemGameplay)
class SystemGameplayAdmin(admin.ModelAdmin):
    """系统玩法配置管理"""
    list_display = [
        'gameplay_name', 'gameplay_type', 'gameplay_code', 'status',
        'min_bet_amount', 'max_bet_amount', 'is_hot', 'is_recommended', 'sort_order', 'created_at'
    ]
    list_filter = ['gameplay_type', 'status', 'is_hot', 'is_recommended', 'created_at']
    search_fields = ['gameplay_name', 'gameplay_code', 'description']
    ordering = ['sort_order', 'gameplay_name']
    readonly_fields = ['gameplay_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('gameplay_id', 'gameplay_name', 'gameplay_type', 'gameplay_code', 'status')
        }),
        ('配置信息', {
            'fields': ('config_data', 'rules_data', 'odds_data')
        }),
        ('限制设置', {
            'fields': ('min_bet_amount', 'max_bet_amount', 'max_odds', 'min_odds')
        }),
        ('状态设置', {
            'fields': ('is_hot', 'is_recommended', 'sort_order')
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at', 'created_by')
        }),
        ('备注信息', {
            'fields': ('description', 'remark')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')
    
    def save_model(self, request, obj, form, change):
        if not change:  # 新建时设置创建人
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(ComplaintFeedback)
class ComplaintFeedbackAdmin(admin.ModelAdmin):
    """投诉反馈管理"""
    list_display = [
        'title', 'user', 'feedback_type', 'priority', 'status',
        'assigned_to', 'created_at', 'resolved_at'
    ]
    list_filter = ['feedback_type', 'priority', 'status', 'created_at']
    search_fields = ['title', 'content', 'user__username', 'contact_info']
    ordering = ['-created_at']
    readonly_fields = ['feedback_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('feedback_id', 'user', 'feedback_type', 'priority', 'status')
        }),
        ('反馈内容', {
            'fields': ('title', 'content', 'attachments')
        }),
        ('处理信息', {
            'fields': ('assigned_to', 'reply_content', 'resolved_at')
        }),
        ('联系信息', {
            'fields': ('contact_method', 'contact_info')
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'assigned_to')
    
    def save_model(self, request, obj, form, change):
        if obj.status == 'resolved' and not obj.resolved_at:
            obj.resolved_at = timezone.now()
        super().save_model(request, obj, form, change)


@admin.register(DomainConfig)
class DomainConfigAdmin(admin.ModelAdmin):
    """域名配置管理"""
    list_display = [
        'domain_name', 'domain_type', 'status', 'ssl_enabled',
        'is_default', 'sort_order', 'created_at'
    ]
    list_filter = ['domain_type', 'status', 'ssl_enabled', 'is_default', 'created_at']
    search_fields = ['domain_name', 'description']
    ordering = ['sort_order', 'domain_name']
    readonly_fields = ['domain_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('domain_id', 'domain_name', 'domain_type', 'status')
        }),
        ('配置信息', {
            'fields': ('config_data',)
        }),
        ('SSL配置', {
            'fields': ('ssl_enabled', 'ssl_cert', 'ssl_key')
        }),
        ('状态设置', {
            'fields': ('is_default', 'sort_order')
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at', 'created_by')
        }),
        ('备注信息', {
            'fields': ('description', 'remark')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')
    
    def save_model(self, request, obj, form, change):
        if not change:  # 新建时设置创建人
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(LayoutManagement)
class LayoutManagementAdmin(admin.ModelAdmin):
    """布局管理"""
    list_display = [
        'layout_name', 'layout_type', 'layout_code', 'status',
        'is_default', 'is_mobile', 'sort_order', 'created_at'
    ]
    list_filter = ['layout_type', 'status', 'is_default', 'is_mobile', 'created_at']
    search_fields = ['layout_name', 'layout_code', 'description']
    ordering = ['sort_order', 'layout_name']
    readonly_fields = ['layout_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('layout_id', 'layout_name', 'layout_type', 'layout_code', 'status')
        }),
        ('布局配置', {
            'fields': ('layout_data',)
        }),
        ('样式配置', {
            'fields': ('css_data', 'js_data')
        }),
        ('状态设置', {
            'fields': ('is_default', 'is_mobile', 'sort_order')
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at', 'created_by')
        }),
        ('备注信息', {
            'fields': ('description', 'remark')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')
    
    def save_model(self, request, obj, form, change):
        if not change:  # 新建时设置创建人
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


# 自定义Admin站点配置
admin.site.site_header = '系统管理后台'
admin.site.site_title = '系统管理'
admin.site.index_title = '系统管理后台'