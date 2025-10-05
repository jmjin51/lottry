"""
代理商管理员配置
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe

from .models import (
    AgentLevel, Agent, Invitation, Commission, 
    AgentDepositRecord, AgentWithdrawRecord
)


@admin.register(AgentLevel)
class AgentLevelAdmin(admin.ModelAdmin):
    """代理商等级管理"""
    list_display = [
        'name', 'level_type', 'level_order', 'status',
        'min_deposit', 'min_team_deposit', 'min_team_count',
        'deposit_commission_rate', 'bet_commission_rate', 'win_commission_rate',
        'max_withdraw_amount', 'withdraw_fee_rate', 'daily_withdraw_limit',
        'create_time'
    ]
    list_filter = ['level_type', 'status', 'create_time']
    search_fields = ['name', 'description']
    ordering = ['level_order']
    readonly_fields = ['level_id', 'create_time', 'update_time']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('name', 'level_type', 'level_order', 'status', 'description')
        }),
        ('等级条件', {
            'fields': ('min_deposit', 'min_team_deposit', 'min_team_count', 'min_monthly_deposit')
        }),
        ('佣金比例', {
            'fields': ('deposit_commission_rate', 'bet_commission_rate', 'win_commission_rate')
        }),
        ('提现限制', {
            'fields': ('max_withdraw_amount', 'withdraw_fee_rate', 'daily_withdraw_limit')
        }),
        ('等级特权', {
            'fields': ('benefits',)
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    """代理商管理"""
    list_display = [
        'agent_name', 'agent_code', 'agent_type', 'status',
        'agent_level', 'parent_agent', 'contact_person', 'contact_phone',
        'total_deposit', 'total_withdraw', 'total_bet', 'total_win', 'total_commission',
        'team_count', 'team_total_deposit', 'create_time'
    ]
    list_filter = ['agent_type', 'status', 'agent_level', 'create_time']
    search_fields = ['agent_name', 'agent_code', 'invite_code', 'contact_person', 'contact_phone']
    ordering = ['-create_time']
    readonly_fields = ['agent_id', 'create_time', 'update_time', 'last_active_time']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('user', 'agent_name', 'agent_code', 'agent_type', 'status')
        }),
        ('等级信息', {
            'fields': ('agent_level',)
        }),
        ('联系信息', {
            'fields': ('contact_person', 'contact_phone', 'contact_email', 'contact_address')
        }),
        ('邀请关系', {
            'fields': ('parent_agent', 'invite_code')
        }),
        ('代理商统计', {
            'fields': ('total_deposit', 'total_withdraw', 'total_bet', 'total_win', 'total_commission')
        }),
        ('团队统计', {
            'fields': ('team_count', 'team_total_deposit', 'team_total_bet', 'team_total_win')
        }),
        ('代理商配置', {
            'fields': ('commission_rate', 'max_withdraw_amount', 'daily_withdraw_limit')
        }),
        ('审核信息', {
            'fields': ('auditor', 'audit_comment', 'audit_time')
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time', 'last_active_time'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        """优化查询"""
        return super().get_queryset(request).select_related(
            'user', 'agent_level', 'parent_agent', 'auditor'
        )


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    """邀请关系管理"""
    list_display = [
        'invitation_id', 'inviter', 'invitee', 'invitation_type', 'status',
        'invitation_code', 'inviter_reward', 'invitee_reward',
        'create_time', 'accept_time', 'expire_time'
    ]
    list_filter = ['invitation_type', 'status', 'create_time']
    search_fields = ['invitation_code', 'inviter__agent_name', 'invitee__username']
    ordering = ['-create_time']
    readonly_fields = ['invitation_id', 'create_time', 'update_time']
    
    fieldsets = (
        ('邀请信息', {
            'fields': ('inviter', 'invitee', 'invitation_type', 'invitation_code', 'status')
        }),
        ('邀请奖励', {
            'fields': ('inviter_reward', 'invitee_reward')
        }),
        ('备注信息', {
            'fields': ('remark',)
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time', 'accept_time', 'expire_time')
        }),
    )
    
    def get_queryset(self, request):
        """优化查询"""
        return super().get_queryset(request).select_related('inviter', 'invitee')


@admin.register(Commission)
class CommissionAdmin(admin.ModelAdmin):
    """佣金记录管理"""
    list_display = [
        'commission_id', 'agent', 'commission_type', 'amount', 'rate', 'base_amount',
        'status', 'related_user', 'create_time', 'settle_time'
    ]
    list_filter = ['commission_type', 'status', 'create_time']
    search_fields = ['agent__agent_name', 'related_user__username', 'remark']
    ordering = ['-create_time']
    readonly_fields = ['commission_id', 'create_time', 'update_time']
    
    fieldsets = (
        ('佣金信息', {
            'fields': ('agent', 'commission_type', 'amount', 'rate', 'base_amount', 'status')
        }),
        ('关联信息', {
            'fields': ('related_id', 'related_type', 'related_user')
        }),
        ('结算信息', {
            'fields': ('settle_time', 'settle_remark')
        }),
        ('备注信息', {
            'fields': ('remark',)
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time')
        }),
    )
    
    def get_queryset(self, request):
        """优化查询"""
        return super().get_queryset(request).select_related('agent', 'related_user')


@admin.register(AgentDepositRecord)
class AgentDepositRecordAdmin(admin.ModelAdmin):
    """代理商充值记录管理"""
    list_display = [
        'record_id', 'agent', 'amount', 'status', 'related_id', 'related_type',
        'create_time', 'success_time'
    ]
    list_filter = ['status', 'create_time']
    search_fields = ['agent__agent_name', 'related_id', 'remark']
    ordering = ['-create_time']
    readonly_fields = ['record_id', 'create_time', 'update_time']
    
    fieldsets = (
        ('充值信息', {
            'fields': ('agent', 'amount', 'status')
        }),
        ('关联信息', {
            'fields': ('related_id', 'related_type')
        }),
        ('备注信息', {
            'fields': ('remark',)
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time', 'success_time')
        }),
    )
    
    def get_queryset(self, request):
        """优化查询"""
        return super().get_queryset(request).select_related('agent')


@admin.register(AgentWithdrawRecord)
class AgentWithdrawRecordAdmin(admin.ModelAdmin):
    """代理商提现记录管理"""
    list_display = [
        'record_id', 'agent', 'amount', 'status', 'related_id', 'related_type',
        'create_time', 'success_time'
    ]
    list_filter = ['status', 'create_time']
    search_fields = ['agent__agent_name', 'related_id', 'remark']
    ordering = ['-create_time']
    readonly_fields = ['record_id', 'create_time', 'update_time']
    
    fieldsets = (
        ('提现信息', {
            'fields': ('agent', 'amount', 'status')
        }),
        ('关联信息', {
            'fields': ('related_id', 'related_type')
        }),
        ('备注信息', {
            'fields': ('remark',)
        }),
        ('时间信息', {
            'fields': ('create_time', 'update_time', 'success_time')
        }),
    )
    
    def get_queryset(self, request):
        """优化查询"""
        return super().get_queryset(request).select_related('agent')


# 自定义管理站点配置
admin.site.site_header = '彩票投注系统管理'
admin.site.site_title = '彩票投注系统'
admin.site.index_title = '代理商管理'
