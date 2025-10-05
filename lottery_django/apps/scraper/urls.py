from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# 创建路由器
router = DefaultRouter()
router.register(r'matches', views.LotteryMatchViewSet, basename='lottery-match')
router.register(r'odds-records', views.OddsRecordViewSet, basename='odds-record')
router.register(r'scraping-logs', views.ScrapingLogViewSet, basename='scraping-log')
router.register(r'scraping-control', views.ScrapingControlViewSet, basename='scraping-control')
router.register(r'lottery-results', views.LotteryResultViewSet, basename='lottery-result')

# 足彩相关路由
router.register(r'football-matches', views.FootballLotteryMatchViewSet, basename='football-match')
router.register(r'football-odds-records', views.FootballOddsRecordViewSet, basename='football-odds-record')
router.register(r'football-results', views.FootballLotteryResultViewSet, basename='football-result')
router.register(r'rx9-selections', views.Rx9SelectionViewSet, basename='rx9-selection')
router.register(r'football-scraping-control', views.FootballScrapingControlViewSet, basename='football-scraping-control')
router.register(r'football-statistics', views.FootballStatisticsViewSet, basename='football-statistics')

urlpatterns = [
    # API路由
    path('', include(router.urls)),
    
    # 管理页面
    path('management/', views.scraper_management, name='scraper_management'),
]
