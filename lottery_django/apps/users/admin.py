"""
用户管理后台配置
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import (
    User, UserGroup, UserBalance, UserPoints, UserDetail, 
    UserLog, UserWithdraw, UserMoneyLog
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """用户管理"""
    
    list_display = [
        'username', 'nickname', 'email', 'mobile', 'member_id', 'points', 
        'status', 'is_active', 'last_login_at', 'joined_at'
    ]
    list_filter = [
        'status', 'is_staff', 'is_superuser', 
        'gender', 'group', 'level', 'joined_at'
    ]
    search_fields = ['username', 'nickname', 'email', 'mobile', 'member_id']
    ordering = ['-joined_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('username', 'password', 'email', 'mobile', 'nickname')
        }),
        ('个人资料', {
            'fields': ('avatar', 'gender', 'birthday', 'motto')
        }),
        ('会员信息', {
            'fields': ('member_id', 'group', 'level', 'points', 'invite_code')
        }),
        ('业务统计', {
            'fields': ('total_bet_amount', 'total_win_amount', 'total_deposit_amount', 'total_withdraw_amount')
        }),
        ('登录信息', {
            'fields': ('last_login_at', 'last_login_ip', 'login_failure', 'join_ip')
        }),
        ('权限', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')
        }),
        ('状态', {
            'fields': ('status',)
        }),
        ('时间', {
            'fields': ('joined_at', 'updated_at')
        }),
    )
    
    readonly_fields = ['joined_at', 'updated_at', 'member_id']
    
    def get_queryset(self, request):
        """优化查询"""
        return super().get_queryset(request).select_related('group')


@admin.register(UserBalance)
class UserBalanceAdmin(admin.ModelAdmin):
    """用户余额管理"""
    
    list_display = ['user', 'balance_type', 'amount', 'is_frozen', 'created_at']
    list_filter = ['balance_type', 'is_frozen', 'created_at']
    search_fields = ['user__username', 'user__nickname']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']


@admin.register(UserPoints)
class UserPointsAdmin(admin.ModelAdmin):
    """用户积分管理"""
    
    list_display = ['user', 'points', 'point_type', 'balance', 'created_at']
    list_filter = ['point_type', 'created_at']
    search_fields = ['user__username', 'user__nickname', 'description']
    readonly_fields = ['created_at']
    ordering = ['-created_at']


@admin.register(UserDetail)
class UserDetailAdmin(admin.ModelAdmin):
    """用户详情管理"""
    
    list_display = ['user', 'real_name', 'bank_name', 'two_factor_enabled', 'created_at']
    list_filter = ['two_factor_enabled', 'language', 'created_at']
    search_fields = ['user__username', 'user__nickname', 'bank_account', 'real_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(UserLog)
class UserLogAdmin(admin.ModelAdmin):
    """用户日志管理"""
    
    list_display = ['user', 'log_type', 'description', 'ip_address', 'created_at']
    list_filter = ['log_type', 'created_at']
    search_fields = ['user__username', 'user__nickname', 'description', 'ip_address']
    readonly_fields = ['created_at']
    ordering = ['-created_at']


@admin.register(UserWithdraw)
class UserWithdrawAdmin(admin.ModelAdmin):
    """用户提现管理"""
    
    list_display = ['withdraw_id', 'user', 'amount', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['withdraw_id', 'user__username', 'user__nickname', 'bank_account']
    readonly_fields = ['withdraw_id', 'created_at', 'updated_at', 'reviewed_at', 'processed_at']
    ordering = ['-created_at']


@admin.register(UserMoneyLog)
class UserMoneyLogAdmin(admin.ModelAdmin):
    """用户资金流水管理"""
    
    list_display = [
        'user', 'type', 'amount', 'balance', 'order_id', 'create_time'
    ]
    list_filter = ['type', 'create_time']
    search_fields = ['user__username', 'user__nickname', 'order_id', 'remark']
    readonly_fields = ['create_time']
    ordering = ['-create_time']
    
    def get_queryset(self, request):
        """优化查询"""
        return super().get_queryset(request).select_related('user')


@admin.register(UserGroup)
class UserGroupAdmin(admin.ModelAdmin):
    """用户分组管理"""
    
    list_display = ['name', 'level', 'status', 'min_points', 'max_points', 'created_at']
    list_filter = ['level', 'status', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['min_points']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('name', 'level', 'description', 'status')
        }),
        ('积分设置', {
            'fields': ('min_points', 'max_points', 'upgrade_points')
        }),
        ('权益设置', {
            'fields': ('discount_rate', 'bonus_rate', 'withdraw_limit', 'daily_bet_limit')
        }),
        ('特殊权益', {
            'fields': ('free_withdraw_count', 'priority_support', 'exclusive_games')
        }),
    )
