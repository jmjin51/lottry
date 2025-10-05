"""
体育数据过滤器
"""
import django_filters
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
from .models import (
    League, Team, FootballMatch, BasketballMatch,
    Bookmaker, Market, FootballMatchOdds, BasketballMatchOdds
)


class LeagueFilter(django_filters.FilterSet):
    """联赛过滤器"""
    name = django_filters.CharFilter(lookup_expr='icontains')
    country = django_filters.CharFilter(lookup_expr='icontains')
    sport_type = django_filters.ChoiceFilter(choices=[
        ('football', '足球'),
        ('basketball', '篮球'),
    ])
    status = django_filters.ChoiceFilter(choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
    ])
    
    class Meta:
        model = League
        fields = ['name', 'country', 'sport_type', 'status']


class TeamFilter(django_filters.FilterSet):
    """球队过滤器"""
    name = django_filters.CharFilter(lookup_expr='icontains')
    country = django_filters.CharFilter(lookup_expr='icontains')
    sport_type = django_filters.ChoiceFilter(choices=[
        ('football', '足球'),
        ('basketball', '篮球'),
    ])
    status = django_filters.ChoiceFilter(choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
    ])
    
    class Meta:
        model = Team
        fields = ['name', 'country', 'sport_type', 'status']


class FootballMatchFilter(django_filters.FilterSet):
    """足球比赛过滤器"""
    league = django_filters.CharFilter(field_name='league__name', lookup_expr='icontains')
    home_team = django_filters.CharFilter(field_name='home_team__name', lookup_expr='icontains')
    away_team = django_filters.CharFilter(field_name='away_team__name', lookup_expr='icontains')
    league_id = django_filters.CharFilter(field_name='league__league_id')
    home_team_id = django_filters.CharFilter(field_name='home_team__team_id')
    away_team_id = django_filters.CharFilter(field_name='away_team__team_id')
    
    status_id = django_filters.NumberFilter()
    betting_status = django_filters.ChoiceFilter(choices=[
        ('open', '开放投注'),
        ('closed', '关闭投注'),
        ('suspended', '暂停投注'),
    ])
    
    is_live = django_filters.BooleanFilter()
    is_finished = django_filters.BooleanFilter()
    
    start_time_after = django_filters.DateTimeFilter(field_name='start_time', lookup_expr='gte')
    start_time_before = django_filters.DateTimeFilter(field_name='start_time', lookup_expr='lte')
    
    # 自定义过滤器
    date_range = django_filters.ChoiceFilter(
        choices=[
            ('today', '今天'),
            ('tomorrow', '明天'),
            ('week', '本周'),
            ('month', '本月'),
        ],
        method='filter_date_range'
    )
    
    def filter_date_range(self, queryset, name, value):
        """日期范围过滤器"""
        now = timezone.now()
        
        if value == 'today':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1)
        elif value == 'tomorrow':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
            end = start + timedelta(days=1)
        elif value == 'week':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=7)
        elif value == 'month':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=30)
        else:
            return queryset
        
        return queryset.filter(start_time__gte=start, start_time__lt=end)
    
    class Meta:
        model = FootballMatch
        fields = [
            'league', 'home_team', 'away_team', 'league_id', 'home_team_id', 'away_team_id',
            'status_id', 'betting_status', 'is_live', 'is_finished',
            'start_time_after', 'start_time_before', 'date_range'
        ]


class BasketballMatchFilter(django_filters.FilterSet):
    """篮球比赛过滤器"""
    league = django_filters.CharFilter(field_name='league__name', lookup_expr='icontains')
    home_team = django_filters.CharFilter(field_name='home_team__name', lookup_expr='icontains')
    away_team = django_filters.CharFilter(field_name='away_team__name', lookup_expr='icontains')
    league_id = django_filters.CharFilter(field_name='league__league_id')
    home_team_id = django_filters.CharFilter(field_name='home_team__team_id')
    away_team_id = django_filters.CharFilter(field_name='away_team__team_id')
    
    status_id = django_filters.NumberFilter()
    betting_status = django_filters.ChoiceFilter(choices=[
        ('open', '开放投注'),
        ('closed', '关闭投注'),
        ('suspended', '暂停投注'),
    ])
    
    is_live = django_filters.BooleanFilter()
    is_finished = django_filters.BooleanFilter()
    
    start_time_after = django_filters.DateTimeFilter(field_name='start_time', lookup_expr='gte')
    start_time_before = django_filters.DateTimeFilter(field_name='start_time', lookup_expr='lte')
    
    # 自定义过滤器
    date_range = django_filters.ChoiceFilter(
        choices=[
            ('today', '今天'),
            ('tomorrow', '明天'),
            ('week', '本周'),
            ('month', '本月'),
        ],
        method='filter_date_range'
    )
    
    def filter_date_range(self, queryset, name, value):
        """日期范围过滤器"""
        now = timezone.now()
        
        if value == 'today':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1)
        elif value == 'tomorrow':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
            end = start + timedelta(days=1)
        elif value == 'week':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=7)
        elif value == 'month':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=30)
        else:
            return queryset
        
        return queryset.filter(start_time__gte=start, start_time__lt=end)
    
    class Meta:
        model = BasketballMatch
        fields = [
            'league', 'home_team', 'away_team', 'league_id', 'home_team_id', 'away_team_id',
            'status_id', 'betting_status', 'is_live', 'is_finished',
            'start_time_after', 'start_time_before', 'date_range'
        ]


class FootballMatchOddsFilter(django_filters.FilterSet):
    """足球赔率过滤器"""
    match_id = django_filters.CharFilter(field_name='match__match_id')
    bookmaker = django_filters.CharFilter(field_name='bookmaker__name', lookup_expr='icontains')
    market = django_filters.CharFilter(field_name='market__name', lookup_expr='icontains')
    bookmaker_id = django_filters.CharFilter(field_name='bookmaker__bookmaker_id')
    market_id = django_filters.CharFilter(field_name='market__market_id')
    
    status = django_filters.ChoiceFilter(choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('suspended', '暂停'),
    ])
    
    class Meta:
        model = FootballMatchOdds
        fields = ['match_id', 'bookmaker', 'market', 'bookmaker_id', 'market_id', 'status']


class BasketballMatchOddsFilter(django_filters.FilterSet):
    """篮球赔率过滤器"""
    match_id = django_filters.CharFilter(field_name='match__match_id')
    bookmaker = django_filters.CharFilter(field_name='bookmaker__name', lookup_expr='icontains')
    market = django_filters.CharFilter(field_name='market__name', lookup_expr='icontains')
    bookmaker_id = django_filters.CharFilter(field_name='bookmaker__bookmaker_id')
    market_id = django_filters.CharFilter(field_name='market__market_id')
    
    status = django_filters.ChoiceFilter(choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('suspended', '暂停'),
    ])
    
    class Meta:
        model = BasketballMatchOdds
        fields = ['match_id', 'bookmaker', 'market', 'bookmaker_id', 'market_id', 'status']


class MatchSearchFilter(django_filters.FilterSet):
    """比赛搜索过滤器"""
    query = django_filters.CharFilter(method='filter_query')
    sport_type = django_filters.ChoiceFilter(choices=[
        ('football', '足球'),
        ('basketball', '篮球'),
    ])
    league_id = django_filters.CharFilter()
    team_id = django_filters.CharFilter()
    status_id = django_filters.NumberFilter()
    start_date = django_filters.DateFilter(field_name='start_time', lookup_expr='date__gte')
    end_date = django_filters.DateFilter(field_name='start_time', lookup_expr='date__lte')
    is_live = django_filters.BooleanFilter()
    betting_status = django_filters.ChoiceFilter(choices=[
        ('open', '开放投注'),
        ('closed', '关闭投注'),
        ('suspended', '暂停投注'),
    ])
    
    def filter_query(self, queryset, name, value):
        """搜索查询过滤器"""
        if not value:
            return queryset
        
        return queryset.filter(
            Q(league__name__icontains=value) |
            Q(home_team__name__icontains=value) |
            Q(away_team__name__icontains=value) |
            Q(match_id__icontains=value)
        )
    
    class Meta:
        model = FootballMatch  # 基础模型，实际使用时需要根据sport_type选择
        fields = [
            'query', 'sport_type', 'league_id', 'team_id', 'status_id',
            'start_date', 'end_date', 'is_live', 'betting_status'
        ]


class LiveMatchFilter(django_filters.FilterSet):
    """实时比赛过滤器"""
    league = django_filters.CharFilter(field_name='league__name', lookup_expr='icontains')
    home_team = django_filters.CharFilter(field_name='home_team__name', lookup_expr='icontains')
    away_team = django_filters.CharFilter(field_name='away_team__name', lookup_expr='icontains')
    league_id = django_filters.CharFilter(field_name='league__league_id')
    
    class Meta:
        model = FootballMatch  # 基础模型，实际使用时需要根据sport_type选择
        fields = ['league', 'home_team', 'away_team', 'league_id']


class UpcomingMatchFilter(django_filters.FilterSet):
    """即将开始比赛过滤器"""
    league = django_filters.CharFilter(field_name='league__name', lookup_expr='icontains')
    home_team = django_filters.CharFilter(field_name='home_team__name', lookup_expr='icontains')
    away_team = django_filters.CharFilter(field_name='away_team__name', lookup_expr='icontains')
    league_id = django_filters.CharFilter(field_name='league__league_id')
    
    hours_ahead = django_filters.NumberFilter(method='filter_hours_ahead')
    
    def filter_hours_ahead(self, queryset, name, value):
        """未来几小时内的比赛"""
        if not value:
            return queryset
        
        now = timezone.now()
        future_time = now + timedelta(hours=value)
        
        return queryset.filter(
            start_time__gte=now,
            start_time__lte=future_time
        )
    
    class Meta:
        model = FootballMatch  # 基础模型，实际使用时需要根据sport_type选择
        fields = ['league', 'home_team', 'away_team', 'league_id', 'hours_ahead']


class TeamMatchFilter(django_filters.FilterSet):
    """球队比赛过滤器"""
    team_id = django_filters.CharFilter()
    opponent_team = django_filters.CharFilter(field_name='away_team__name', lookup_expr='icontains')
    league_id = django_filters.CharFilter(field_name='league__league_id')
    
    match_type = django_filters.ChoiceFilter(
        choices=[
            ('home', '主场'),
            ('away', '客场'),
            ('all', '全部'),
        ],
        method='filter_match_type'
    )
    
    def filter_match_type(self, queryset, name, value):
        """比赛类型过滤器"""
        if value == 'home':
            return queryset.filter(home_team_id=self.data.get('team_id'))
        elif value == 'away':
            return queryset.filter(away_team_id=self.data.get('team_id'))
        else:
            return queryset.filter(
                Q(home_team_id=self.data.get('team_id')) |
                Q(away_team_id=self.data.get('team_id'))
            )
    
    class Meta:
        model = FootballMatch  # 基础模型，实际使用时需要根据sport_type选择
        fields = ['team_id', 'opponent_team', 'league_id', 'match_type']


class MatchStatisticsFilter(django_filters.FilterSet):
    """比赛统计过滤器"""
    match_id = django_filters.CharFilter()
    sport_type = django_filters.ChoiceFilter(choices=[
        ('football', '足球'),
        ('basketball', '篮球'),
    ])
    
    class Meta:
        model = FootballMatch  # 基础模型，实际使用时需要根据sport_type选择
        fields = ['match_id', 'sport_type']
