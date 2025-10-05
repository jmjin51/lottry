"""
体育数据序列化器
"""
from rest_framework import serializers
from .models import (
    League, Team, FootballMatch, BasketballMatch,
    Bookmaker, Market, FootballMatchOdds, BasketballMatchOdds
)


class LeagueSerializer(serializers.ModelSerializer):
    """联赛序列化器"""
    
    class Meta:
        model = League
        fields = [
            'id', 'league_id', 'name', 'name_en', 'country',
            'sport_type', 'logo', 'status', 'create_time', 'update_time'
        ]
        read_only_fields = ['id', 'create_time', 'update_time']


class TeamSerializer(serializers.ModelSerializer):
    """球队序列化器"""
    
    class Meta:
        model = Team
        fields = [
            'id', 'team_id', 'name', 'name_en', 'short_name',
            'country', 'sport_type', 'logo', 'founded_year',
            'venue', 'status', 'create_time', 'update_time'
        ]
        read_only_fields = ['id', 'create_time', 'update_time']


class BookmakerSerializer(serializers.ModelSerializer):
    """博彩公司序列化器"""
    
    class Meta:
        model = Bookmaker
        fields = [
            'id', 'bookmaker_id', 'name', 'name_en',
            'logo', 'website', 'status', 'create_time', 'update_time'
        ]
        read_only_fields = ['id', 'create_time', 'update_time']


class MarketSerializer(serializers.ModelSerializer):
    """投注市场序列化器"""
    
    class Meta:
        model = Market
        fields = [
            'id', 'market_id', 'name', 'name_en',
            'sport_type', 'market_type', 'description',
            'status', 'create_time', 'update_time'
        ]
        read_only_fields = ['id', 'create_time', 'update_time']


class FootballMatchSerializer(serializers.ModelSerializer):
    """足球比赛序列化器"""
    league = LeagueSerializer(read_only=True)
    home_team = TeamSerializer(read_only=True)
    away_team = TeamSerializer(read_only=True)
    match_result = serializers.CharField(source='get_match_result', read_only=True)
    is_upcoming = serializers.BooleanField(source='is_upcoming', read_only=True)
    is_in_progress = serializers.BooleanField(source='is_in_progress', read_only=True)
    
    class Meta:
        model = FootballMatch
        fields = [
            'id', 'match_id', 'league', 'home_team', 'away_team',
            'start_time', 'status_id', 'status', 'home_score', 'away_score',
            'half_home_score', 'half_away_score', 'referee', 'venue',
            'season', 'stage', 'round', 'group', 'betting_status',
            'is_live', 'is_finished', 'match_result', 'is_upcoming', 'is_in_progress',
            'create_time', 'update_time'
        ]
        read_only_fields = ['id', 'create_time', 'update_time']


class BasketballMatchSerializer(serializers.ModelSerializer):
    """篮球比赛序列化器"""
    league = LeagueSerializer(read_only=True)
    home_team = TeamSerializer(read_only=True)
    away_team = TeamSerializer(read_only=True)
    match_result = serializers.CharField(source='get_match_result', read_only=True)
    is_upcoming = serializers.BooleanField(source='is_upcoming', read_only=True)
    is_in_progress = serializers.BooleanField(source='is_in_progress', read_only=True)
    
    class Meta:
        model = BasketballMatch
        fields = [
            'id', 'match_id', 'league', 'home_team', 'away_team',
            'start_time', 'status_id', 'status', 'home_score', 'away_score',
            'home_q1_score', 'away_q1_score', 'home_q2_score', 'away_q2_score',
            'home_q3_score', 'away_q3_score', 'home_q4_score', 'away_q4_score',
            'referee', 'venue', 'season', 'stage', 'round', 'group',
            'betting_status', 'is_live', 'is_finished', 'match_result',
            'is_upcoming', 'is_in_progress', 'create_time', 'update_time'
        ]
        read_only_fields = ['id', 'create_time', 'update_time']


class FootballMatchOddsSerializer(serializers.ModelSerializer):
    """足球赔率序列化器"""
    match = FootballMatchSerializer(read_only=True)
    bookmaker = BookmakerSerializer(read_only=True)
    market = MarketSerializer(read_only=True)
    
    class Meta:
        model = FootballMatchOdds
        fields = [
            'id', 'match', 'bookmaker', 'market', 'odds',
            'status', 'create_time', 'update_time'
        ]
        read_only_fields = ['id', 'create_time', 'update_time']


class BasketballMatchOddsSerializer(serializers.ModelSerializer):
    """篮球赔率序列化器"""
    match = BasketballMatchSerializer(read_only=True)
    bookmaker = BookmakerSerializer(read_only=True)
    market = MarketSerializer(read_only=True)
    
    class Meta:
        model = BasketballMatchOdds
        fields = [
            'id', 'match', 'bookmaker', 'market', 'odds',
            'status', 'create_time', 'update_time'
        ]
        read_only_fields = ['id', 'create_time', 'update_time']


class MatchListSerializer(serializers.Serializer):
    """比赛列表序列化器（简化版）"""
    id = serializers.IntegerField()
    match_id = serializers.CharField()
    league_name = serializers.CharField(source='league.name')
    home_team_name = serializers.CharField(source='home_team.name')
    away_team_name = serializers.CharField(source='away_team.name')
    home_team_logo = serializers.CharField(source='home_team.logo')
    away_team_logo = serializers.CharField(source='away_team.logo')
    start_time = serializers.DateTimeField()
    status_id = serializers.IntegerField()
    status = serializers.JSONField()
    home_score = serializers.IntegerField()
    away_score = serializers.IntegerField()
    betting_status = serializers.CharField()
    is_live = serializers.BooleanField()
    is_finished = serializers.BooleanField()


class MatchDetailSerializer(serializers.Serializer):
    """比赛详情序列化器"""
    id = serializers.IntegerField()
    match_id = serializers.CharField()
    league = LeagueSerializer()
    home_team = TeamSerializer()
    away_team = TeamSerializer()
    start_time = serializers.DateTimeField()
    status_id = serializers.IntegerField()
    status = serializers.JSONField()
    home_score = serializers.IntegerField()
    away_score = serializers.IntegerField()
    betting_status = serializers.CharField()
    is_live = serializers.BooleanField()
    is_finished = serializers.BooleanField()
    referee = serializers.JSONField()
    venue = serializers.JSONField()
    season = serializers.JSONField()
    stage = serializers.JSONField()
    round = serializers.JSONField()
    group = serializers.JSONField()


class OddsListSerializer(serializers.Serializer):
    """赔率列表序列化器"""
    id = serializers.IntegerField()
    bookmaker_name = serializers.CharField(source='bookmaker.name')
    bookmaker_logo = serializers.CharField(source='bookmaker.logo')
    market_name = serializers.CharField(source='market.name')
    market_type = serializers.CharField(source='market.market_type')
    odds = serializers.JSONField()
    status = serializers.CharField()
    update_time = serializers.DateTimeField()


class MatchOddsSummarySerializer(serializers.Serializer):
    """比赛赔率汇总序列化器"""
    match_id = serializers.CharField()
    match_info = MatchDetailSerializer()
    odds_summary = serializers.DictField()
    bookmakers = serializers.ListField()
    markets = serializers.ListField()


class LeagueListSerializer(serializers.Serializer):
    """联赛列表序列化器（简化版）"""
    id = serializers.IntegerField()
    league_id = serializers.CharField()
    name = serializers.CharField()
    name_en = serializers.CharField()
    country = serializers.CharField()
    sport_type = serializers.CharField()
    logo = serializers.CharField()
    status = serializers.CharField()


class TeamListSerializer(serializers.Serializer):
    """球队列表序列化器（简化版）"""
    id = serializers.IntegerField()
    team_id = serializers.CharField()
    name = serializers.CharField()
    name_en = serializers.CharField()
    short_name = serializers.CharField()
    country = serializers.CharField()
    sport_type = serializers.CharField()
    logo = serializers.CharField()
    status = serializers.CharField()


class MatchStatisticsSerializer(serializers.Serializer):
    """比赛统计序列化器"""
    match_id = serializers.CharField()
    sport_type = serializers.CharField()
    statistics = serializers.JSONField()
    home_team_stats = serializers.JSONField()
    away_team_stats = serializers.JSONField()
    possession = serializers.DictField()
    shots = serializers.DictField()
    corners = serializers.DictField()
    fouls = serializers.DictField()
    cards = serializers.DictField()


class LiveMatchSerializer(serializers.Serializer):
    """实时比赛序列化器"""
    match_id = serializers.CharField()
    league_name = serializers.CharField()
    home_team_name = serializers.CharField()
    away_team_name = serializers.CharField()
    home_score = serializers.IntegerField()
    away_score = serializers.IntegerField()
    status_id = serializers.IntegerField()
    status = serializers.JSONField()
    is_live = serializers.BooleanField()
    betting_status = serializers.CharField()
    update_time = serializers.DateTimeField()


class UpcomingMatchSerializer(serializers.Serializer):
    """即将开始比赛序列化器"""
    match_id = serializers.CharField()
    league_name = serializers.CharField()
    home_team_name = serializers.CharField()
    away_team_name = serializers.CharField()
    start_time = serializers.DateTimeField()
    status_id = serializers.IntegerField()
    betting_status = serializers.CharField()
    is_upcoming = serializers.BooleanField()


class MatchSearchSerializer(serializers.Serializer):
    """比赛搜索序列化器"""
    query = serializers.CharField(required=False)
    sport_type = serializers.CharField(required=False)
    league_id = serializers.CharField(required=False)
    team_id = serializers.CharField(required=False)
    status_id = serializers.IntegerField(required=False)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    is_live = serializers.BooleanField(required=False)
    betting_status = serializers.CharField(required=False)
    page = serializers.IntegerField(default=1)
    page_size = serializers.IntegerField(default=20)
    ordering = serializers.CharField(required=False)