"""
合买管理Django Admin配置
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import (
    GroupBuying, GroupBuyingMember, GroupBuyingOrder
)


@admin.register(GroupBuying)
class GroupBuyingAdmin(admin.ModelAdmin):
    """合买管理"""
    list_display = [
        'id', 'creator', 'lottery_type', 'lottery_period', 'status',
        'total_amount', 'current_amount', 'progress_percentage', 'current_members', 'created_at'
    ]
    list_filter = ['status', 'lottery_type', 'created_at']
    search_fields = ['id', 'creator__username', 'lottery_period', 'title']
    ordering = ['-created_at']
    readonly_fields = ['id', 'created_at', 'updated_at', 'closed_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('id', 'creator', 'title', 'description', 'lottery_type', 'lottery_period', 'lottery_date', 'status')
        }),
        ('合买设置', {
            'fields': ('total_amount', 'min_join_amount', 'max_join_amount', 'max_members')
        }),
        ('当前状态', {
            'fields': ('current_amount', 'current_members', 'progress_percentage')
        }),
        ('中奖信息', {
            'fields': ('winning_amount', 'creator_winning', 'members_winning')
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at', 'closed_at')
        }),
        ('其他设置', {
            'fields': ('is_public', 'auto_close', 'close_before_minutes')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('creator')
    
    def progress_percentage(self, obj):
        """显示进度百分比"""
        if obj.total_amount > 0:
            percentage = (obj.current_amount / obj.total_amount) * 100
            color = 'green' if percentage >= 100 else 'orange' if percentage >= 50 else 'red'
            return format_html(
                '<span style="color: {};">{:.1f}%</span>',
                color, percentage
            )
        return '0%'
    progress_percentage.short_description = '进度'


@admin.register(GroupBuyingMember)
class GroupBuyingMemberAdmin(admin.ModelAdmin):
    """合买参与人管理"""
    list_display = [
        'id', 'group_buying', 'user', 'amount',
        'share_ratio', 'status', 'joined_at'
    ]
    list_filter = ['status', 'joined_at']
    search_fields = ['id', 'group_buying__id', 'user__username']
    ordering = ['-joined_at']
    readonly_fields = ['id', 'joined_at', 'confirmed_at', 'cancelled_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('id', 'group_buying', 'user', 'status')
        }),
        ('参与信息', {
            'fields': ('amount', 'share_ratio')
        }),
        ('中奖信息', {
            'fields': ('winning_amount', 'bonus_amount')
        }),
        ('时间信息', {
            'fields': ('joined_at', 'confirmed_at', 'cancelled_at')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('group_buying', 'user')


@admin.register(GroupBuyingOrder)
class GroupBuyingOrderAdmin(admin.ModelAdmin):
    """合买订单管理"""
    list_display = [
        'order_no', 'group_buying', 'member', 'amount', 'status',
        'payment_method', 'payment_time', 'created_at'
    ]
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['order_no', 'group_buying__group_id', 'member__user__username']
    ordering = ['-created_at']
    readonly_fields = ['order_no', 'created_at', 'updated_at', 'payment_time']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('order_no', 'group_buying', 'member', 'status')
        }),
        ('金额信息', {
            'fields': ('amount',)
        }),
        ('支付信息', {
            'fields': ('payment_method', 'payment_time', 'payment_no')
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('group_buying', 'member__user')


# 自定义Admin站点配置
admin.site.site_header = '合买管理系统'
admin.site.site_title = '合买管理'
admin.site.index_title = '合买管理后台'
