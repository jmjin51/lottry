"""
支付相关URL路由
"""
from django.urls import path
from . import views
from . import callback_views
from . import withdraw_views
from . import limit_views
from . import report_views
from . import security_views
from . import admin_views
from . import notification_views
from . import admin_panel_views
from . import monitoring_views

app_name = 'payments'

urlpatterns = [
    # 支付方式
    path('payment-methods/', views.PaymentMethodListView.as_view(), name='payment_methods'),
    
    # 充值相关
    path('recharge/create/', views.RechargeCreateView.as_view(), name='recharge_create'),
    path('recharge/statistics/', views.payment_statistics, name='recharge_statistics'),
    
    # 提现相关
    path('withdraw/create/', withdraw_views.WithdrawCreateView.as_view(), name='withdraw_create'),
    path('withdraw/list/', withdraw_views.WithdrawListView.as_view(), name='withdraw_list'),
    path('withdraw/statistics/', withdraw_views.withdraw_statistics, name='withdraw_statistics'),
    
    # 支付相关
    path('payments/', views.PaymentListView.as_view(), name='payment_list'),
    path('payments/<uuid:payment_id>/', views.PaymentDetailView.as_view(), name='payment_detail'),
    path('payments/<uuid:payment_id>/cancel/', views.cancel_payment, name='cancel_payment'),
    
    # 交易记录
    path('transactions/', views.TransactionListView.as_view(), name='transaction_list'),
    
    # 支付回调
    path('callback/alipay/', callback_views.AlipayCallbackView.as_view(), name='alipay_callback'),
    path('callback/wechat/', callback_views.WechatCallbackView.as_view(), name='wechat_callback'),
    path('callback/<str:payment_type>/', callback_views.PaymentCallbackView.as_view(), name='payment_callback'),
    path('notify/<str:payment_type>/', callback_views.payment_notify, name='payment_notify'),
    
    # 支付限额管理
    path('limits/', limit_views.PaymentLimitListView.as_view(), name='payment_limits'),
    path('limits/create/', limit_views.PaymentLimitCreateView.as_view(), name='create_payment_limit'),
    path('limits/check/', limit_views.check_payment_limit, name='check_payment_limit'),
    path('limits/<uuid:limit_id>/update/', limit_views.update_payment_limit, name='update_payment_limit'),
    path('limits/statistics/', limit_views.payment_limit_statistics, name='payment_limit_statistics'),
    
    # 财务报表
    path('reports/', report_views.FinancialReportView.as_view(), name='financial_report'),
    path('reports/analytics/', report_views.payment_analytics, name='payment_analytics'),
    path('reports/export/', report_views.export_financial_report, name='export_financial_report'),
    
    # 支付安全
    path('security/check/', security_views.PaymentSecurityView.as_view(), name='payment_security_check'),
    path('security/risk/', security_views.payment_risk_assessment, name='payment_risk_assessment'),
    path('security/report/', security_views.report_suspicious_activity, name='report_suspicious_activity'),
    path('security/settings/', security_views.payment_security_settings, name='payment_security_settings'),
    path('security/settings/update/', security_views.update_payment_security_settings, name='update_payment_security_settings'),
    path('security/logs/', security_views.payment_security_logs, name='payment_security_logs'),
    
    # 管理员功能
    path('admin/payments/', admin_views.AdminPaymentListView.as_view(), name='admin_payment_list'),
    path('admin/payments/<uuid:payment_id>/', admin_views.AdminPaymentDetailView.as_view(), name='admin_payment_detail'),
    path('admin/payments/<uuid:payment_id>/approve/', admin_views.AdminPaymentApproveView.as_view(), name='admin_payment_approve'),
    path('admin/payments/<uuid:payment_id>/reject/', admin_views.AdminPaymentRejectView.as_view(), name='admin_payment_reject'),
    path('admin/statistics/', admin_views.admin_payment_statistics, name='admin_payment_statistics'),
    path('admin/batch-approve/', admin_views.admin_batch_approve, name='admin_batch_approve'),
    
    # 支付通知
    path('notifications/', notification_views.NotificationListView.as_view(), name='notification_list'),
    path('notifications/<uuid:notification_id>/', notification_views.NotificationDetailView.as_view(), name='notification_detail'),
    path('notifications/mark-read/', notification_views.mark_notifications_read, name='mark_notifications_read'),
    path('notifications/mark-all-read/', notification_views.mark_all_notifications_read, name='mark_all_notifications_read'),
    path('notifications/<uuid:notification_id>/delete/', notification_views.delete_notification, name='delete_notification'),
    path('notifications/settings/', notification_views.NotificationSettingsView.as_view(), name='notification_settings'),
    path('notifications/unread-count/', notification_views.get_unread_count, name='unread_count'),
    path('notifications/test/', notification_views.test_notification, name='test_notification'),
    path('notifications/statistics/', notification_views.notification_statistics, name='notification_statistics'),
    
    # 管理员面板
    path('admin-panel/dashboard/', admin_panel_views.AdminDashboardView.as_view(), name='admin_dashboard'),
    path('admin-panel/users/', admin_panel_views.AdminUserManagementView.as_view(), name='admin_user_management'),
    path('admin-panel/logs/', admin_panel_views.AdminLogView.as_view(), name='admin_logs'),
    path('admin-panel/config/', admin_panel_views.SystemConfigView.as_view(), name='admin_system_config'),
    path('admin-panel/announcements/', admin_panel_views.SystemAnnouncementView.as_view(), name='admin_announcements'),
    path('admin-panel/statistics/', admin_panel_views.admin_statistics, name='admin_statistics'),
    
    # 系统监控
    path('monitoring/metrics/', monitoring_views.SystemMetricsView.as_view(), name='system_metrics'),
    path('monitoring/alerts/', monitoring_views.AlertsView.as_view(), name='alerts'),
    path('monitoring/alerts/<uuid:alert_id>/acknowledge/', monitoring_views.acknowledge_alert, name='acknowledge_alert'),
    path('monitoring/alerts/<uuid:alert_id>/resolve/', monitoring_views.resolve_alert, name='resolve_alert'),
    path('monitoring/rules/', monitoring_views.AlertRulesView.as_view(), name='alert_rules'),
    path('monitoring/health/', monitoring_views.SystemHealthView.as_view(), name='system_health'),
    path('monitoring/performance/', monitoring_views.PerformanceLogsView.as_view(), name='performance_logs'),
    path('monitoring/dashboard/', monitoring_views.monitoring_dashboard, name='monitoring_dashboard'),
    path('monitoring/rules/<uuid:rule_id>/test/', monitoring_views.test_alert_rule, name='test_alert_rule'),
]