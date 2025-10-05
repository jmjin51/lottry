"""
后台管理系统URL配置
"""
from django.urls import path
from . import views
from . import login_views

app_name = 'custom_admin'

urlpatterns = [
    # 登录相关
    path('login/', login_views.custom_login, name='custom_login'),
    path('logout/', login_views.custom_logout, name='custom_logout'),
    path('login-success/', login_views.login_success, name='login_success'),
    
    # 仪表板
    path('', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/', views.admin_dashboard, name='admin_dashboard_page'),
    path('dashboard/data/', views.dashboard_data, name='dashboard_data'),
    
    # 用户管理页面
    path('users/', views.users_management, name='users_management'),
    
    # 用户管理API
    path('api/users/data/', views.users_data, name='users_data'),
    path('api/users/list/', views.users_list, name='users_list'),
    path('api/users/create/', views.create_user, name='create_user'),
    path('api/users/<int:user_id>/update/', views.update_user, name='update_user'),
    path('api/users/<int:user_id>/status/', views.update_user_status, name='update_user_status'),
    path('api/users/<int:user_id>/delete/', views.delete_user, name='delete_user'),
    
    # 订单管理页面
    path('orders/', views.order_management, name='order_management'),
    
    # 订单管理API
    path('api/orders/data/', views.orders_data, name='orders_data'),
    path('api/orders/list/', views.orders_list, name='orders_list'),
    path('api/orders/<int:order_id>/update/', views.update_order, name='update_order'),
    path('api/orders/<int:order_id>/status/', views.update_order_status, name='update_order_status'),
    path('api/orders/<int:order_id>/delete/', views.delete_order, name='delete_order'),
    
    # 跟单管理页面
    path('follow-orders/', views.follow_orders_management, name='follow_orders_management'),
    
    # 跟单管理API
    path('api/follow-orders/data/', views.follow_orders_data, name='follow_orders_data'),
    path('api/follow-orders/list/', views.follow_orders_list, name='follow_orders_list'),
    path('api/follow-orders/<int:follow_order_id>/status/', views.update_follow_order_status, name='update_follow_order_status'),
    path('api/follow-orders/<int:follow_order_id>/delete/', views.delete_follow_order, name='delete_follow_order'),
    
    # 管理员管理API
    path('api/users/', views.admin_users, name='admin_users'),
    path('users/create/', views.create_admin_user, name='create_admin_user'),
    path('users/<int:admin_user_id>/update/', views.update_admin_user, name='update_admin_user'),
    
    # 操作日志
    path('logs/', views.admin_logs, name='admin_logs'),
    
    # 团购管理页面
    path('group-buying/', views.group_buying_management, name='group_buying_management'),
    
    # 合买管理API
    path('api/group-buying/', views.group_buying_admin, name='group_buying_admin'),
    path('group-buying/<uuid:group_buying_id>/cancel/', views.cancel_group_buying_admin, name='cancel_group_buying_admin'),
    
    # 用户管理
    path('users-management/', views.users_admin, name='users_admin'),
    
    # 投注管理页面
    path('betting/', views.betting_admin, name='betting_admin'),
    
    # 投注方式管理页面
    path('betting-methods/', views.betting_methods_management, name='betting_methods_management'),
    
    # 投注管理API
    path('api/betting/data/', views.betting_data, name='betting_data'),
    path('api/betting/list/', views.betting_list, name='betting_list'),
    path('api/betting/<uuid:bet_id>/status/', views.update_bet_status, name='update_bet_status'),
    
    # 代理管理
    path('agents/', views.agents_admin, name='agents_admin'),
    
    # 聊天管理页面
    path('chat/', views.chat_admin, name='chat_admin'),
    
    # 聊天管理API
    path('api/chat/data/', views.chat_data, name='chat_data'),
    path('api/chat/rooms/', views.chat_rooms_list, name='chat_rooms_list'),
    path('api/chat/messages/', views.chat_messages_list, name='chat_messages_list'),
    path('api/chat/rooms/<int:room_id>/status/', views.update_chat_room_status, name='update_chat_room_status'),
    path('api/chat/messages/<int:message_id>/delete/', views.delete_chat_message, name='delete_chat_message'),
    
    # 系统设置页面
    path('settings/', views.system_settings, name='system_settings'),
    
    # 系统设置API
    path('api/settings/data/', views.system_settings_data, name='system_settings_data'),
    path('api/settings/payment-channels/', views.payment_channels_list, name='payment_channels_list'),
    path('api/settings/gameplays/', views.system_gameplays_list, name='system_gameplays_list'),
    path('api/settings/feedbacks/', views.complaint_feedbacks_list, name='complaint_feedbacks_list'),
    path('api/settings/payment-channels/<uuid:channel_id>/status/', views.update_payment_channel_status, name='update_payment_channel_status'),
    path('api/settings/feedbacks/<uuid:feedback_id>/status/', views.update_feedback_status, name='update_feedback_status'),
    
    # 收款管理页面
    path('payment/', views.store_payment_management, name='store_payment_management'),
    
    # 收款管理API
    path('api/payment/data/', views.store_payment_data, name='store_payment_data'),
    path('api/payment/list/', views.store_payment_list, name='store_payment_list'),
    path('api/payment/create/', views.create_store_payment, name='create_store_payment'),
    path('api/payment/<uuid:payment_id>/status/', views.update_payment_status, name='update_payment_status'),
    path('api/payment/<uuid:payment_id>/delete/', views.delete_store_payment, name='delete_store_payment'),
    
    # 彩票种类管理页面
    path('lottery-types/', views.lottery_types_management, name='lottery_types_management'),
    
    # 彩票种类管理API
    path('api/lottery-types/data/', views.lottery_types_data, name='lottery_types_data'),
    path('api/lottery-types/list/', views.lottery_types_list, name='lottery_types_list'),
    path('api/lottery-types/create/', views.create_lottery_type, name='create_lottery_type'),
    path('api/lottery-types/<uuid:lottery_id>/update/', views.update_lottery_type, name='update_lottery_type'),
    path('api/lottery-types/<uuid:lottery_id>/field/', views.update_lottery_type_field, name='update_lottery_type_field'),
    path('api/lottery-types/<uuid:lottery_id>/status/', views.update_lottery_type_status, name='update_lottery_type_status'),
    path('api/lottery-types/<uuid:lottery_id>/delete/', views.delete_lottery_type, name='delete_lottery_type'),
    
    # 系统配置
    path('configs/', views.system_configs, name='system_configs'),
    path('configs/<int:config_id>/update/', views.update_system_config, name='update_system_config'),
    
    # 通知管理
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    
    # 权限管理
    path('permissions/', views.admin_permissions, name='admin_permissions'),
    
    # 菜单管理
    path('menus/', views.admin_menus, name='admin_menus'),
    
    # 爬虫管理
    path('scraper/', views.scraper_management, name='scraper_management'),
]
