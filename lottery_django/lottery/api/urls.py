from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'types', views.LotteryTypeViewSet, basename='lottery-type')
router.register(r'periods', views.LotteryPeriodViewSet, basename='lottery-period')
router.register(r'bets', views.BetViewSet, basename='bet')
router.register(r'winnings', views.WinningRecordViewSet, basename='winning')

urlpatterns = [
    path('', include(router.urls)),
]
