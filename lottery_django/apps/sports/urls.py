"""
体育数据URL配置
"""
from django.urls import path
from . import views
from . import sync_views
from . import api_docs

app_name = 'sports'

urlpatterns = [
    # 联赛和球队
    path('leagues/', views.LeagueListView.as_view(), name='league_list'),
    path('leagues/by-sport/', views.leagues_by_sport, name='leagues_by_sport'),
    path('leagues/<int:league_id>/teams/', views.teams_by_league, name='teams_by_league'),
    path('teams/', views.TeamListView.as_view(), name='team_list'),
    
    # 足球比赛
    path('football/matches/', views.FootballMatchListView.as_view(), name='football_match_list'),
    path('football/matches/<str:match_id>/', views.FootballMatchDetailView.as_view(), name='football_match_detail'),
    path('football/matches/<str:match_id>/odds/', views.match_odds, {'sport_type': 'football'}, name='football_match_odds'),
    path('football/odds/', views.FootballMatchOddsListView.as_view(), name='football_match_odds_list'),
    
    # 篮球比赛
    path('basketball/matches/', views.BasketballMatchListView.as_view(), name='basketball_match_list'),
    path('basketball/matches/<str:match_id>/', views.BasketballMatchDetailView.as_view(), name='basketball_match_detail'),
    path('basketball/matches/<str:match_id>/odds/', views.match_odds, {'sport_type': 'basketball'}, name='basketball_match_odds'),
    path('basketball/odds/', views.BasketballMatchOddsListView.as_view(), name='basketball_match_odds_list'),
    
    # 通用接口
    path('matches/live/', views.live_matches, name='live_matches'),
    path('matches/upcoming/', views.upcoming_matches, name='upcoming_matches'),
    path('matches/<str:match_id>/odds/', views.match_odds, name='match_odds'),
    path('matches/<str:match_id>/odds-summary/', views.match_odds_summary, name='match_odds_summary'),
    path('matches/<str:match_id>/statistics/', views.match_statistics, name='match_statistics'),
    path('matches/search/', views.match_search, name='match_search'),
    path('matches/count-by-status/', views.match_count_by_status, name='match_count_by_status'),
    
    # 球队相关
    path('teams/<int:team_id>/matches/', views.team_matches, name='team_matches'),
    path('teams/<int:team_id>/statistics/', views.team_statistics, name='team_statistics'),
    
    # 博彩公司和投注市场
    path('bookmakers/', views.bookmakers_list, name='bookmakers_list'),
    path('markets/', views.markets_list, name='markets_list'),
    
    # API文档
    path('docs/', api_docs.api_documentation, name='api_documentation'),
    
    # 数据同步API
    path('sync/football/matches/', sync_views.sync_football_matches, name='sync_football_matches'),
    path('sync/basketball/matches/', sync_views.sync_basketball_matches, name='sync_basketball_matches'),
    path('sync/football/odds/', sync_views.sync_football_odds, name='sync_football_odds'),
    path('sync/basketball/odds/', sync_views.sync_basketball_odds, name='sync_basketball_odds'),
    path('sync/all/', sync_views.sync_all_data, name='sync_all_data'),
    path('sync/status/', sync_views.sync_status, name='sync_status'),
    path('validate/', sync_views.validate_data, name='validate_data'),
]
