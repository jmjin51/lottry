"""
会员管理URL配置
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    MemberGroupViewSet, MemberRuleViewSet, MemberViewSet,
    MemberBalanceViewSet, MemberPointsViewSet, MemberLogViewSet,
    MemberWithdrawViewSet, MemberDashboardView, MemberStatisticsView
)

router = DefaultRouter()
router.register(r'groups', MemberGroupViewSet)
router.register(r'rules', MemberRuleViewSet)
router.register(r'members', MemberViewSet)
router.register(r'balances', MemberBalanceViewSet)
router.register(r'points', MemberPointsViewSet)
router.register(r'logs', MemberLogViewSet)
router.register(r'withdraws', MemberWithdrawViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard/', MemberDashboardView.as_view({'get': 'list'}), name='member-dashboard'),
    path('statistics/', MemberStatisticsView.as_view({'get': 'list'}), name='member-statistics'),
]
