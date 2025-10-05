"""
短信管理URL配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    SMSConfigViewSet, SMSTemplateVariableViewSet, SMSTemplateViewSet,
    SMSSendRecordViewSet, SMSBlacklistViewSet, SMSSendView, SMSAnalyticsView
)

# 创建路由器
router = DefaultRouter()
router.register(r'configs', SMSConfigViewSet, basename='sms-config')
router.register(r'variables', SMSTemplateVariableViewSet, basename='sms-variable')
router.register(r'templates', SMSTemplateViewSet, basename='sms-template')
router.register(r'records', SMSSendRecordViewSet, basename='sms-record')
router.register(r'blacklist', SMSBlacklistViewSet, basename='sms-blacklist')
router.register(r'send', SMSSendView, basename='sms-send')
router.register(r'analytics', SMSAnalyticsView, basename='sms-analytics')

urlpatterns = [
    path('', include(router.urls)),
]
