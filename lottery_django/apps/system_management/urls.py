"""
系统管理URL配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    PaymentChannelViewSet, SystemGameplayViewSet, ComplaintFeedbackViewSet,
    DomainConfigViewSet, LayoutManagementViewSet
)

router = DefaultRouter()
router.register(r'payment-channels', PaymentChannelViewSet, basename='payment-channel')
router.register(r'gameplays', SystemGameplayViewSet, basename='gameplay')
router.register(r'complaints', ComplaintFeedbackViewSet, basename='complaint')
router.register(r'domains', DomainConfigViewSet, basename='domain')
router.register(r'layouts', LayoutManagementViewSet, basename='layout')

urlpatterns = [
    path('', include(router.urls)),
]
