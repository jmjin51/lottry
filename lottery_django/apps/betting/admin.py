"""
投注管理Django Admin配置
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import (
    BetType, Bet, BetSelection, Order, BetLimit, 
    FollowOrder, FollowRecord
)


@admin.register(BetType)
class BetTypeAdmin(admin.ModelAdmin):
    list_display = [
        'bet_type_id', 'name', 'bet_type', 'sport_type', 
        'min_bet_amount', 'max_bet_amount', 'is_active', 'sort_order'
    ]
    list_filter = ['bet_type', 'sport_type', 'is_active']
    search_fields = ['name', 'name_en', 'bet_type_id']
    ordering = ['sort_order', 'name']
    fieldsets = (
        ('基本信息', {
            'fields': ('bet_type_id', 'name', 'name_en', 'bet_type', 'sport_type', 'description')
        }),
        ('金额设置', {
            'fields': ('min_bet_amount', 'max_bet_amount', 'commission_rate')
        }),
        ('赔率设置', {
            'fields': ('min_odds', 'max_odds')
        }),
        ('选择设置', {
            'fields': ('min_selections', 'max_selections')
        }),
        ('状态设置', {
            'fields': ('is_active', 'sort_order')
        }),
    )




@admin.register(Bet)
class BetAdmin(admin.ModelAdmin):
    list_display = [
        'bet_id', 'user', 'bet_type', 'lottery_type', 'draw_number', 'status',
        'bet_amount', 'odds', 'potential_win', 'actual_win', 'create_time'
    ]
    list_filter = ['status', 'lottery_type', 'bet_type', 'create_time']
    search_fields = ['bet_id', 'user__username', 'user__email', 'draw_number']
    ordering = ['-create_time']
    readonly_fields = ['bet_id', 'create_time', 'update_time', 'draw_time', 'result_time']
    fieldsets = (
        ('基本信息', {
            'fields': ('bet_id', 'user', 'bet_type', 'lottery_type', 'draw_number', 'status')
        }),
        ('投注信息', {
            'fields': ('bet_amount', 'odds', 'potential_win', 'actual_win')
        }),
        ('投注数据', {
            'fields': ('bet_data', 'bet_numbers', 'bet_pattern')
        }),
        ('关联信息', {
            'fields': ('match', 'market', 'bookmaker')
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time', 'draw_time', 'result_time')
        }),
        ('备注信息', {
            'fields': ('remark',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'bet_type')


@admin.register(BetSelection)
class BetSelectionAdmin(admin.ModelAdmin):
    list_display = [
        'selection_id', 'bet', 'bet_type', 'selection_name', 
        'odds', 'is_winner', 'create_time'
    ]
    list_filter = ['bet_type', 'is_winner', 'create_time']
    search_fields = ['selection_id', 'selection_name', 'bet__bet_id']
    ordering = ['-create_time']
    readonly_fields = ['selection_id', 'create_time', 'update_time']
    fieldsets = (
        ('基本信息', {
            'fields': ('selection_id', 'bet', 'bet_type', 'selection_name')
        }),
        ('选择信息', {
            'fields': ('selection_data', 'odds', 'is_winner', 'result_data')
        }),
        ('关联信息', {
            'fields': ('match', 'market', 'bookmaker')
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('bet', 'market', 'bookmaker')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'order_id', 'user', 'order_type', 'order_status',
        'amount', 'fee', 'total_amount', 'create_time'
    ]
    list_filter = ['order_type', 'order_status', 'create_time']
    search_fields = ['order_id', 'user__username', 'payment_reference']
    ordering = ['-create_time']
    readonly_fields = ['order_id', 'create_time', 'update_time', 'complete_time']
    fieldsets = (
        ('基本信息', {
            'fields': ('order_id', 'user', 'order_type', 'order_status')
        }),
        ('金额信息', {
            'fields': ('amount', 'fee', 'total_amount')
        }),
        ('关联信息', {
            'fields': ('bet', 'payment_method', 'payment_reference')
        }),
        ('订单数据', {
            'fields': ('order_data',)
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time', 'complete_time')
        }),
        ('备注信息', {
            'fields': ('notes',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'bet')


@admin.register(BetLimit)
class BetLimitAdmin(admin.ModelAdmin):
    list_display = [
        'limit_id', 'user', 'limit_type', 'lottery_type',
        'max_amount', 'current_amount', 'is_active', 'create_time'
    ]
    list_filter = ['limit_type', 'lottery_type', 'is_active', 'create_time']
    search_fields = ['limit_id', 'user__username']
    ordering = ['-create_time']
    readonly_fields = ['limit_id', 'create_time', 'update_time']
    fieldsets = (
        ('基本信息', {
            'fields': ('limit_id', 'user', 'limit_type', 'lottery_type')
        }),
        ('限制设置', {
            'fields': ('max_amount', 'current_amount', 'reset_time')
        }),
        ('状态信息', {
            'fields': ('is_active',)
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


@admin.register(FollowOrder)
class FollowOrderAdmin(admin.ModelAdmin):
    """跟单管理"""
    list_display = [
        'follow_id', 'follower', 'target_user', 'follow_type', 'status',
        'total_followed', 'total_amount', 'success_count', 'win_amount', 'create_time'
    ]
    list_filter = ['follow_type', 'status', 'auto_follow', 'create_time']
    search_fields = ['follow_id', 'follower__username', 'target_user__username']
    ordering = ['-create_time']
    readonly_fields = ['follow_id', 'create_time', 'update_time', 'last_follow_time', 'end_time']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('follow_id', 'follower', 'target_user', 'status')
        }),
        ('跟单策略', {
            'fields': ('follow_type', 'follow_percentage', 'follow_amount', 'min_follow_amount', 'max_follow_amount')
        }),
        ('跟单设置', {
            'fields': ('max_follow_bets', 'follow_hours', 'auto_follow')
        }),
        ('统计信息', {
            'fields': ('total_followed', 'total_amount', 'success_count', 'win_amount')
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time', 'last_follow_time', 'end_time')
        }),
        ('备注信息', {
            'fields': ('remark',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('follower', 'target_user')


@admin.register(FollowRecord)
class FollowRecordAdmin(admin.ModelAdmin):
    """跟单记录管理"""
    list_display = [
        'record_id', 'follow_order', 'original_bet', 'follow_bet',
        'follow_amount', 'original_amount', 'follow_ratio', 'status', 'is_winner', 'win_amount'
    ]
    list_filter = ['status', 'is_winner', 'create_time']
    search_fields = ['record_id', 'follow_order__follow_id', 'original_bet__bet_id', 'follow_bet__bet_id']
    ordering = ['-create_time']
    readonly_fields = ['record_id', 'create_time', 'update_time']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('record_id', 'follow_order', 'original_bet', 'follow_bet')
        }),
        ('跟单信息', {
            'fields': ('follow_amount', 'original_amount', 'follow_ratio')
        }),
        ('状态信息', {
            'fields': ('status', 'is_winner', 'win_amount')
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('follow_order', 'original_bet', 'follow_bet')


# 自定义Admin站点配置
admin.site.site_header = '彩票投注系统管理'
admin.site.site_title = '彩票投注系统'
admin.site.index_title = '管理后台'
