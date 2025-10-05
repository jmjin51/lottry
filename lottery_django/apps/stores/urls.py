"""
店铺管理URL配置
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    StoreViewSet, StoreStaffViewSet, StorePointsViewSet,
    StoreRedPacketViewSet, StoreTransactionViewSet,
    StoreCollectionViewSet, StoreDashboardView
)

# 创建路由器
router = DefaultRouter()
router.register(r'stores', StoreViewSet, basename='store')
router.register(r'staff', StoreStaffViewSet, basename='store-staff')
router.register(r'points', StorePointsViewSet, basename='store-points')
router.register(r'red-packets', StoreRedPacketViewSet, basename='store-red-packet')
router.register(r'transactions', StoreTransactionViewSet, basename='store-transaction')
router.register(r'collections', StoreCollectionViewSet, basename='store-collection')
router.register(r'dashboard', StoreDashboardView, basename='store-dashboard')

urlpatterns = [
    path('', include(router.urls)),
]
