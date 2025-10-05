"""
投注验证URL配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views, odds_views, betting_views

app_name = 'betting'

urlpatterns = [
    # 投注验证API
    path('validate/bet/', views.validate_bet, name='validate_bet'),
    path('validate/selection/', views.validate_bet_selection, name='validate_bet_selection'),
    path('validate/bet-type/<str:bet_type_id>/', views.validate_bet_type, name='validate_bet_type'),
    path('validate/match-status/', views.validate_match_status, name='validate_match_status'),
    path('validate/odds/', views.validate_odds, name='validate_odds'),
    
    # 投注限制和余额检查
    path('limits/', views.get_bet_limits, name='get_bet_limits'),
    path('balance/', views.check_user_balance, name='check_user_balance'),
    
    # 投注类型和规则
    path('bet-types/', views.get_bet_types, name='get_bet_types'),
    path('bet-rules/', views.get_bet_rules, name='get_bet_rules'),
    
    # 赔率计算API
    path('odds/calculate/', odds_views.calculate_bet_odds, name='calculate_bet_odds'),
    path('odds/potential-win/', odds_views.calculate_potential_win, name='calculate_potential_win'),
    path('odds/commission/', odds_views.calculate_commission, name='calculate_commission'),
    path('odds/summary/', odds_views.calculate_bet_summary, name='calculate_bet_summary'),
    
    # 市场赔率API
    path('odds/market/', odds_views.get_market_odds, name='get_market_odds'),
    path('odds/history/', odds_views.get_odds_history, name='get_odds_history'),
    path('odds/trend/', odds_views.get_odds_trend, name='get_odds_trend'),
    path('odds/live/', odds_views.get_live_odds, name='get_live_odds'),
    
    # 赔率验证和订阅API
    path('odds/validate/', odds_views.validate_odds, name='validate_odds'),
    path('odds/subscribe/', odds_views.subscribe_odds_updates, name='subscribe_odds_updates'),
    path('odds/unsubscribe/', odds_views.unsubscribe_odds_updates, name='unsubscribe_odds_updates'),
    
    # 投注API
    path('create/', betting_views.create_bet, name='create_bet'),
    path('detail/<str:bet_id>/', betting_views.get_bet_detail, name='get_bet_detail'),
    path('list/', betting_views.get_user_bets, name='get_user_bets'),
    path('history/', betting_views.get_bet_history, name='get_bet_history'),
    path('cancel/', betting_views.cancel_bet, name='cancel_bet'),
    path('statistics/', betting_views.get_bet_statistics, name='get_bet_statistics'),
    path('summary/', betting_views.get_bet_summary, name='get_bet_summary'),
    path('types/', betting_views.get_bet_types, name='get_bet_types'),
    path('rules/', betting_views.get_bet_rules, name='get_bet_rules'),
    path('user-limits/', betting_views.get_user_limits, name='get_user_limits'),
    
    # 投注方式管理API
    path('methods/', include([
        path('', views.BettingMethodViewSet.as_view({'get': 'list', 'post': 'create'}), name='betting_method_list'),
        path('<uuid:pk>/', views.BettingMethodViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}), name='betting_method_detail'),
        path('stats/', views.BettingMethodViewSet.as_view({'get': 'stats'}), name='betting_method_stats'),
        path('<uuid:pk>/set-commission-rate/', views.BettingMethodViewSet.as_view({'post': 'set_commission_rate'}), name='betting_method_set_commission_rate'),
        path('calculate-commission/', views.BettingMethodViewSet.as_view({'post': 'calculate_commission'}), name='betting_method_calculate_commission'),
    ])),
    
    # 投注方式配置管理API
    path('method-settings/', include([
        path('', views.BettingMethodSettingViewSet.as_view({'get': 'list', 'post': 'create'}), name='betting_method_setting_list'),
        path('<uuid:pk>/', views.BettingMethodSettingViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}), name='betting_method_setting_detail'),
    ])),
    
    # 投注方式佣金管理API
    path('method-commissions/', include([
        path('', views.BettingMethodCommissionViewSet.as_view({'get': 'list', 'post': 'create'}), name='betting_method_commission_list'),
        path('<uuid:pk>/', views.BettingMethodCommissionViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}), name='betting_method_commission_detail'),
    ])),
    
    # 跟单佣金API
    path('follow-orders/', include([
        path('create-with-commission/', views.create_follow_order_with_commission, name='create_follow_order_with_commission'),
        path('calculate-commission/', views.calculate_follow_commission, name='calculate_follow_commission'),
    ])),
    
    # 投注方式管理页面
    path('betting-methods/', betting_views.betting_methods_management, name='betting_methods_management'),
    
    # 热门投注和推荐投注API
    path('popular/', betting_views.get_popular_bets, name='get_popular_bets'),
    path('recommended/', betting_views.get_recommended_bets, name='get_recommended_bets'),
    
    # 彩票相关API
    path('ssc/results/', betting_views.get_lottery_results, name='get_lottery_results'),
    path('ssc/periods/', betting_views.get_lottery_periods, name='get_lottery_periods'),
    
    # 通用彩票API
    path('lottery/<str:lottery_type>/results/', betting_views.get_lottery_results, name='get_lottery_results_generic'),
    path('lottery/<str:lottery_type>/periods/', betting_views.get_lottery_periods, name='get_lottery_periods_generic'),
    
    # 通知相关API
    path('notifications/unread-count/', betting_views.get_unread_notification_count, name='get_unread_notification_count'),
]
