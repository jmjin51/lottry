"""
代理商URL配置
"""
from django.urls import path, include
from . import views, commission_views, invitation_views

app_name = 'agents'

urlpatterns = [
    # 代理商等级管理API
    path('levels/', views.get_level_list, name='level_list'),
    path('levels/<str:level_id>/', views.get_level_detail, name='level_detail'),
    path('levels/statistics/', views.get_level_statistics, name='level_statistics'),
    
    # 代理商等级升级API
    path('agents/<str:agent_id>/upgrade/check/', views.check_upgrade_eligibility, name='check_upgrade_eligibility'),
    path('agents/<str:agent_id>/upgrade/', views.upgrade_agent_level, name='upgrade_agent_level'),
    path('agents/<str:agent_id>/benefits/', views.get_agent_benefits, name='get_agent_benefits'),
    path('agents/<str:agent_id>/adjust/', views.adjust_agent_level, name='adjust_agent_level'),
    path('agents/<str:agent_id>/progress/', views.get_agent_level_progress, name='get_agent_level_progress'),
    
    # 代理商管理API
    path('agents/', views.get_agent_list, name='agent_list'),
    path('agents/create/', views.create_agent, name='create_agent'),
    path('agents/<str:agent_id>/', views.get_agent_info, name='agent_detail'),
    path('agents/<str:agent_id>/update/', views.update_agent_info, name='update_agent_info'),
    path('agents/<str:agent_id>/approve/', views.approve_agent, name='approve_agent'),
    path('agents/<str:agent_id>/reject/', views.reject_agent, name='reject_agent'),
    path('agents/<str:agent_id>/suspend/', views.suspend_agent, name='suspend_agent'),
    path('agents/<str:agent_id>/disable/', views.disable_agent, name='disable_agent'),
    path('agents/statistics/', views.get_agent_statistics, name='agent_statistics'),
    path('agents/<str:agent_id>/statistics/', views.get_agent_statistics, name='agent_statistics_detail'),
    
    # 佣金计算API
    path('agents/<str:agent_id>/commission/deposit/', commission_views.calculate_deposit_commission, name='calculate_deposit_commission'),
    path('agents/<str:agent_id>/commission/bet/', commission_views.calculate_bet_commission, name='calculate_bet_commission'),
    path('agents/<str:agent_id>/commission/win/', commission_views.calculate_win_commission, name='calculate_win_commission'),
    path('agents/<str:agent_id>/commission/team/', commission_views.calculate_team_commission, name='calculate_team_commission'),
    path('agents/<str:agent_id>/commission/invitation/', commission_views.calculate_invitation_commission, name='calculate_invitation_commission'),
    path('agents/<str:agent_id>/commission/special/', commission_views.calculate_special_commission, name='calculate_special_commission'),
    path('agents/<str:agent_id>/commission/batch/', commission_views.calculate_batch_commission, name='calculate_batch_commission'),
    
    # 佣金结算API
    path('agents/<str:agent_id>/commission/create/', commission_views.create_commission_record, name='create_commission_record'),
    path('commissions/<str:commission_id>/settle/', commission_views.settle_commission, name='settle_commission'),
    path('commissions/batch-settle/', commission_views.batch_settle_commissions, name='batch_settle_commissions'),
    path('commissions/auto-settle/', commission_views.auto_settle_commissions, name='auto_settle_commissions'),
    
    # 佣金查询API
    path('commissions/', commission_views.get_commission_list, name='commission_list'),
    path('commissions/<str:commission_id>/', commission_views.get_commission_detail, name='commission_detail'),
    path('commissions/statistics/', commission_views.get_commission_statistics, name='commission_statistics'),
    path('agents/<str:agent_id>/commission/summary/', commission_views.get_agent_commission_summary, name='agent_commission_summary'),
    
    # 佣金调整API
    path('commissions/<str:commission_id>/adjust/', commission_views.adjust_commission, name='adjust_commission'),
    path('commissions/<str:commission_id>/cancel/', commission_views.cancel_commission, name='cancel_commission'),
    
    # 邀请码管理API
    path('agents/<str:agent_id>/invitation/generate/', invitation_views.generate_invitation_code, name='generate_invitation_code'),
    path('invitations/validate/', invitation_views.validate_invitation_code, name='validate_invitation_code'),
    
    # 邀请关系管理API
    path('agents/<str:agent_id>/invitation/create/', invitation_views.create_invitation, name='create_invitation'),
    path('invitations/accept/', invitation_views.accept_invitation, name='accept_invitation'),
    path('invitations/<str:invitation_code>/', invitation_views.get_invitation_info, name='get_invitation_info'),
    path('agents/<str:agent_id>/invitations/', invitation_views.get_agent_invitations, name='get_agent_invitations'),
    path('invitations/<str:invitation_id>/cancel/', invitation_views.cancel_invitation, name='cancel_invitation'),
    
    # 邀请统计API
    path('invitations/statistics/', invitation_views.get_invitation_statistics, name='get_invitation_statistics'),
    path('agents/<str:agent_id>/invitation/summary/', invitation_views.get_agent_invitation_summary, name='get_agent_invitation_summary'),
    
    # 邀请奖励API
    path('agents/<str:agent_id>/invitation/reward/calculate/', invitation_views.calculate_invitation_reward, name='calculate_invitation_reward'),
    path('invitations/<str:invitation_id>/reward/', invitation_views.give_invitation_reward, name='give_invitation_reward'),
    path('invitations/rewards/statistics/', invitation_views.get_reward_statistics, name='get_reward_statistics'),
    
    # 团队奖励API
    path('agents/<str:agent_id>/team/reward/calculate/', invitation_views.calculate_team_performance_reward, name='calculate_team_performance_reward'),
]
