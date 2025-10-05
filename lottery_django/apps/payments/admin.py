"""
支付管理界面
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import (
    PaymentMethod, Payment, PaymentRecord, Transaction, 
    PaymentLimit, PaymentConfig
)


@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = [
        'payment_method_id', 'name', 'payment_type', 'status', 
        'min_amount', 'max_amount', 'commission_rate', 'is_default', 'sort_order'
    ]
    list_filter = ['payment_type', 'status', 'is_default']
    search_fields = ['name', 'name_en', 'description']
    ordering = ['sort_order', 'name']
    readonly_fields = ['payment_method_id', 'create_time', 'update_time']
    fieldsets = (
        ('基本信息', {
            'fields': ('payment_method_id', 'name', 'name_en', 'payment_type', 'description', 'icon')
        }),
        ('支付配置', {
            'fields': ('min_amount', 'max_amount', 'commission_rate', 'fixed_commission')
        }),
        ('状态信息', {
            'fields': ('status', 'is_default', 'sort_order')
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'payment_id', 'user', 'payment_method', 'amount', 'commission', 
        'actual_amount', 'status', 'purpose', 'payment_time', 'create_time'
    ]
    list_filter = ['status', 'purpose', 'payment_method', 'create_time']
    search_fields = ['payment_id', 'user__username', 'third_party_id', 'third_party_order_id']
    ordering = ['-create_time']
    readonly_fields = ['payment_id', 'create_time', 'update_time']
    fieldsets = (
        ('基本信息', {
            'fields': ('payment_id', 'user', 'payment_method')
        }),
        ('支付信息', {
            'fields': ('amount', 'commission', 'actual_amount', 'status', 'purpose')
        }),
        ('第三方支付信息', {
            'fields': ('third_party_id', 'third_party_order_id', 'third_party_transaction_id')
        }),
        ('支付时间', {
            'fields': ('payment_time', 'success_time', 'failure_time', 'cancel_time')
        }),
        ('备注信息', {
            'fields': ('remark', 'failure_reason')
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'payment_method')


@admin.register(PaymentRecord)
class PaymentRecordAdmin(admin.ModelAdmin):
    list_display = [
        'record_id', 'payment', 'user', 'record_type', 'old_status', 
        'new_status', 'amount', 'balance', 'create_time'
    ]
    list_filter = ['record_type', 'create_time']
    search_fields = ['record_id', 'payment__payment_id', 'user__username']
    ordering = ['-create_time']
    readonly_fields = ['record_id', 'create_time']
    fieldsets = (
        ('基本信息', {
            'fields': ('record_id', 'payment', 'user')
        }),
        ('记录信息', {
            'fields': ('record_type', 'old_status', 'new_status')
        }),
        ('金额信息', {
            'fields': ('amount', 'balance')
        }),
        ('备注信息', {
            'fields': ('remark', 'ip_address', 'user_agent')
        }),
        ('时间信息', {
            'fields': ('create_time',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('payment', 'user')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = [
        'transaction_id', 'user', 'transaction_type', 'amount', 
        'balance_before', 'balance_after', 'status', 'create_time'
    ]
    list_filter = ['transaction_type', 'status', 'create_time']
    search_fields = ['transaction_id', 'user__username', 'related_id']
    ordering = ['-create_time']
    readonly_fields = ['transaction_id', 'create_time', 'update_time']
    fieldsets = (
        ('基本信息', {
            'fields': ('transaction_id', 'user', 'payment')
        }),
        ('交易信息', {
            'fields': ('transaction_type', 'amount', 'balance_before', 'balance_after', 'status')
        }),
        ('关联信息', {
            'fields': ('related_id', 'related_type')
        }),
        ('备注信息', {
            'fields': ('remark', 'failure_reason')
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time', 'success_time', 'failure_time')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'payment')


@admin.register(PaymentLimit)
class PaymentLimitAdmin(admin.ModelAdmin):
    list_display = [
        'limit_id', 'user', 'payment_method', 'limit_type', 
        'limit_value', 'current_value', 'status', 'period_start', 'period_end'
    ]
    list_filter = ['limit_type', 'status', 'payment_method']
    search_fields = ['limit_id', 'user__username']
    ordering = ['-create_time']
    readonly_fields = ['limit_id', 'create_time', 'update_time']
    fieldsets = (
        ('基本信息', {
            'fields': ('limit_id', 'user', 'payment_method')
        }),
        ('限制信息', {
            'fields': ('limit_type', 'limit_value', 'current_value')
        }),
        ('时间信息', {
            'fields': ('period_start', 'period_end')
        }),
        ('状态信息', {
            'fields': ('status',)
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'payment_method')


@admin.register(PaymentConfig)
class PaymentConfigAdmin(admin.ModelAdmin):
    list_display = [
        'config_id', 'payment_method', 'config_key', 'config_type', 
        'is_encrypted', 'create_time'
    ]
    list_filter = ['config_type', 'is_encrypted', 'payment_method']
    search_fields = ['config_key', 'payment_method__name']
    ordering = ['payment_method', 'config_key']
    readonly_fields = ['config_id', 'create_time', 'update_time']
    fieldsets = (
        ('基本信息', {
            'fields': ('config_id', 'payment_method', 'config_key')
        }),
        ('配置信息', {
            'fields': ('config_value', 'config_type', 'is_encrypted')
        }),
        ('描述信息', {
            'fields': ('description',)
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('payment_method')


# 自定义Admin站点配置
admin.site.site_header = '支付管理系统'
admin.site.site_title = '支付管理'
admin.site.index_title = '管理后台'
