"""
体育数据API视图
"""
from rest_framework import status, generics, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Prefetch, Count, Avg
from django.utils import timezone
from datetime import datetime, timedelta
from .models import (
    League, Team, FootballMatch, BasketballMatch,
    Bookmaker, Market, FootballMatchOdds, BasketballMatchOdds,
    MatchStatistics
)
from .serializers import (
    LeagueSerializer, TeamSerializer, BookmakerSerializer, MarketSerializer,
    FootballMatchSerializer, BasketballMatchSerializer,
    FootballMatchOddsSerializer, BasketballMatchOddsSerializer,
    MatchListSerializer, MatchDetailSerializer, OddsListSerializer,
    MatchOddsSummarySerializer, LeagueListSerializer, TeamListSerializer,
    MatchStatisticsSerializer, LiveMatchSerializer, UpcomingMatchSerializer,
    MatchSearchSerializer
)
from .filters import (
    LeagueFilter, TeamFilter, FootballMatchFilter, BasketballMatchFilter,
    FootballMatchOddsFilter, BasketballMatchOddsFilter, MatchSearchFilter,
    LiveMatchFilter, UpcomingMatchFilter, TeamMatchFilter, MatchStatisticsFilter
)
from .utils import SportsDataUtils, CacheManager
from apps.permissions.decorators import require_permission
from apps.cache.decorators import cache_api, cache_match, cache_static
import logging

logger = logging.getLogger('lottery_django.sports')


class StandardResultsSetPagination(PageNumberPagination):
    """标准分页器"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class LeagueListView(generics.ListAPIView):
    """联赛列表视图"""
    queryset = League.objects.all()
    serializer_class = LeagueSerializer
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = LeagueFilter
    search_fields = ['name', 'name_en']
    ordering_fields = ['name', 'create_time']
    ordering = ['sport_type', 'name']


class TeamListView(generics.ListAPIView):
    """球队列表视图"""
    queryset = Team.objects.all()
    serializer_class = TeamSerializer
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = TeamFilter
    search_fields = ['name', 'name_en', 'short_name']
    ordering_fields = ['name', 'create_time']
    ordering = ['sport_type', 'name']


class FootballMatchListView(generics.ListAPIView):
    """足球比赛列表视图"""
    queryset = FootballMatch.objects.select_related('league', 'home_team', 'away_team').prefetch_related('odds')
    serializer_class = FootballMatchSerializer
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = FootballMatchFilter
    search_fields = ['home_team__name', 'away_team__name', 'league__name']
    ordering_fields = ['start_time', 'create_time']
    ordering = ['-start_time']


class BasketballMatchListView(generics.ListAPIView):
    """篮球比赛列表视图"""
    queryset = BasketballMatch.objects.select_related('league', 'home_team', 'away_team').prefetch_related('odds')
    serializer_class = BasketballMatchSerializer
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = BasketballMatchFilter
    search_fields = ['home_team__name', 'away_team__name', 'league__name']
    ordering_fields = ['start_time', 'create_time']
    ordering = ['-start_time']


class FootballMatchDetailView(generics.RetrieveAPIView):
    """足球比赛详情视图"""
    queryset = FootballMatch.objects.select_related('league', 'home_team', 'away_team').prefetch_related('odds')
    serializer_class = FootballMatchSerializer
    permission_classes = [AllowAny]
    lookup_field = 'match_id'


class BasketballMatchDetailView(generics.RetrieveAPIView):
    """篮球比赛详情视图"""
    queryset = BasketballMatch.objects.select_related('league', 'home_team', 'away_team').prefetch_related('odds')
    serializer_class = BasketballMatchSerializer
    permission_classes = [AllowAny]
    lookup_field = 'match_id'


class FootballMatchOddsListView(generics.ListAPIView):
    """足球比赛赔率列表视图"""
    queryset = FootballMatchOdds.objects.select_related('match', 'bookmaker', 'market')
    serializer_class = FootballMatchOddsSerializer
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_class = FootballMatchOddsFilter
    ordering_fields = ['odds_update_time', 'create_time']
    ordering = ['-odds_update_time']


class BasketballMatchOddsListView(generics.ListAPIView):
    """篮球比赛赔率列表视图"""
    queryset = BasketballMatchOdds.objects.select_related('match', 'bookmaker', 'market')
    serializer_class = BasketballMatchOddsSerializer
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_class = BasketballMatchOddsFilter
    ordering_fields = ['odds_update_time', 'create_time']
    ordering = ['-odds_update_time']


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_api(timeout=60)
def live_matches(request):
    """获取正在进行的比赛"""
    sport_type = request.GET.get('sport_type', 'football')
    
    if sport_type == 'football':
        matches = FootballMatch.objects.filter(
            is_live=True,
            betting_status='open'
        ).select_related('league', 'home_team', 'away_team')
        serializer = LiveMatchSerializer(matches, many=True)
    elif sport_type == 'basketball':
        matches = BasketballMatch.objects.filter(
            is_live=True,
            betting_status='open'
        ).select_related('league', 'home_team', 'away_team')
        serializer = LiveMatchSerializer(matches, many=True)
    else:
        return Response({
            'code': 400,
            'msg': '不支持的运动类型',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': serializer.data
    })


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_api(timeout=300)
def upcoming_matches(request):
    """获取即将开始的比赛"""
    sport_type = request.GET.get('sport_type', 'football')
    hours = int(request.GET.get('hours', 24))  # 默认24小时内
    
    start_time = timezone.now()
    end_time = start_time + timedelta(hours=hours)
    
    if sport_type == 'football':
        matches = FootballMatch.objects.filter(
            start_time__gte=start_time,
            start_time__lte=end_time,
            betting_status='open'
        ).select_related('league', 'home_team', 'away_team')
        serializer = UpcomingMatchSerializer(matches, many=True)
    elif sport_type == 'basketball':
        matches = BasketballMatch.objects.filter(
            start_time__gte=start_time,
            start_time__lte=end_time,
            betting_status='open'
        ).select_related('league', 'home_team', 'away_team')
        serializer = UpcomingMatchSerializer(matches, many=True)
    else:
        return Response({
            'code': 400,
            'msg': '不支持的运动类型',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': serializer.data
    })


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_match(timeout=60)
def match_odds(request, match_id):
    """获取比赛赔率"""
    sport_type = request.GET.get('sport_type', 'football')
    bookmaker_id = request.GET.get('bookmaker_id')
    market_id = request.GET.get('market_id')
    
    if sport_type == 'football':
        odds_queryset = FootballMatchOdds.objects.filter(match__match_id=match_id)
    elif sport_type == 'basketball':
        odds_queryset = BasketballMatchOdds.objects.filter(match__match_id=match_id)
    else:
        return Response({
            'code': 400,
            'msg': '不支持的运动类型',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # 过滤条件
    if bookmaker_id:
        odds_queryset = odds_queryset.filter(bookmaker_id=bookmaker_id)
    if market_id:
        odds_queryset = odds_queryset.filter(market_id=market_id)
    
    odds_queryset = odds_queryset.select_related('bookmaker', 'market')
    
    serializer = OddsListSerializer(odds_queryset, many=True)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': serializer.data
    })


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_match(timeout=300)
def match_odds_summary(request, match_id):
    """获取比赛赔率汇总"""
    sport_type = request.GET.get('sport_type', 'football')
    
    try:
        if sport_type == 'football':
            match = FootballMatch.objects.select_related('league', 'home_team', 'away_team').get(match_id=match_id)
            odds_queryset = FootballMatchOdds.objects.filter(match=match).select_related('bookmaker', 'market')
        elif sport_type == 'basketball':
            match = BasketballMatch.objects.select_related('league', 'home_team', 'away_team').get(match_id=match_id)
            odds_queryset = BasketballMatchOdds.objects.filter(match=match).select_related('bookmaker', 'market')
        else:
            return Response({
                'code': 400,
                'msg': '不支持的运动类型',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 构建赔率汇总
        odds_summary = {}
        bookmakers = set()
        markets = set()
        
        for odds in odds_queryset:
            bookmaker_name = odds.bookmaker.name
            market_name = odds.market.name
            
            bookmakers.add(bookmaker_name)
            markets.add(market_name)
            
            if bookmaker_name not in odds_summary:
                odds_summary[bookmaker_name] = {}
            
            odds_summary[bookmaker_name][market_name] = odds.odds
        
        # 构建响应数据
        response_data = {
            'match_id': match_id,
            'match_info': MatchDetailSerializer(match).data,
            'odds_summary': odds_summary,
            'bookmakers': list(bookmakers),
            'markets': list(markets)
        }
        
        return Response({
            'code': 200,
            'msg': 'success',
            'data': response_data
        })
        
    except (FootballMatch.DoesNotExist, BasketballMatch.DoesNotExist):
        return Response({
            'code': 404,
            'msg': '比赛不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_match(timeout=300)
def team_matches(request, team_id):
    """获取球队比赛历史"""
    sport_type = request.GET.get('sport_type', 'football')
    limit = int(request.GET.get('limit', 10))
    match_type = request.GET.get('match_type', 'all')  # home, away, all
    
    if sport_type == 'football':
        queryset = FootballMatch.objects.filter(is_finished=True)
    elif sport_type == 'basketball':
        queryset = BasketballMatch.objects.filter(is_finished=True)
    else:
        return Response({
            'code': 400,
            'msg': '不支持的运动类型',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # 根据比赛类型过滤
    if match_type == 'home':
        queryset = queryset.filter(home_team_id=team_id)
    elif match_type == 'away':
        queryset = queryset.filter(away_team_id=team_id)
    else:
        queryset = queryset.filter(Q(home_team_id=team_id) | Q(away_team_id=team_id))
    
    matches = queryset.select_related('league', 'home_team', 'away_team').order_by('-start_time')[:limit]
    
    if sport_type == 'football':
        serializer = FootballMatchSerializer(matches, many=True)
    else:
        serializer = BasketballMatchSerializer(matches, many=True)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': serializer.data
    })


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_match(timeout=600)
def team_statistics(request, team_id):
    """获取球队统计信息"""
    sport_type = request.GET.get('sport_type', 'football')
    
    if sport_type == 'football':
        matches = FootballMatch.objects.filter(
            Q(home_team_id=team_id) | Q(away_team_id=team_id),
            is_finished=True
        ).order_by('-start_time')[:20]  # 最近20场比赛
    elif sport_type == 'basketball':
        matches = BasketballMatch.objects.filter(
            Q(home_team_id=team_id) | Q(away_team_id=team_id),
            is_finished=True
        ).order_by('-start_time')[:20]  # 最近20场比赛
    else:
        return Response({
            'code': 400,
            'msg': '不支持的运动类型',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # 计算统计数据
    stats = SportsDataUtils.calculate_win_rate(matches, team_id)
    form = SportsDataUtils.get_team_form(matches, team_id)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': {
            'team_id': team_id,
            'statistics': stats,
            'form': form,
            'matches_count': len(matches)
        }
    })


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_match(timeout=300)
def match_statistics(request, match_id):
    """获取比赛统计信息"""
    sport_type = request.GET.get('sport_type', 'football')
    stat_type = request.GET.get('stat_type', 'live')
    
    try:
        statistics = MatchStatistics.objects.get(
            match_type=sport_type,
            match_id=match_id,
            stat_type=stat_type
        )
        serializer = MatchStatisticsSerializer(statistics)
        return Response({
            'code': 200,
            'msg': 'success',
            'data': serializer.data
        })
    except MatchStatistics.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '统计信息不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_static(timeout=3600)
def leagues_by_sport(request):
    """按运动类型获取联赛"""
    sport_type = request.GET.get('sport_type', 'football')
    
    leagues = League.objects.filter(
        sport_type=sport_type,
        status='active'
    ).order_by('name')
    
    serializer = LeagueListSerializer(leagues, many=True)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': serializer.data
    })


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_match(timeout=600)
def teams_by_league(request, league_id):
    """获取联赛下的球队"""
    try:
        league = League.objects.get(id=league_id)
        
        # 获取该联赛下的球队（通过比赛记录）
        if league.sport_type == 'football':
            team_ids = FootballMatch.objects.filter(
                league=league
            ).values_list('home_team_id', 'away_team_id').distinct()
        else:
            team_ids = BasketballMatch.objects.filter(
                league=league
            ).values_list('home_team_id', 'away_team_id').distinct()
        
        # 展平team_ids
        flat_team_ids = [tid for sublist in team_ids for tid in sublist]
        
        teams = Team.objects.filter(
            id__in=flat_team_ids,
            sport_type=league.sport_type
        ).order_by('name')
        
        serializer = TeamListSerializer(teams, many=True)
        
        return Response({
            'code': 200,
            'msg': 'success',
            'data': serializer.data
        })
    except League.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '联赛不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_api(timeout=300)
def match_search(request):
    """比赛搜索"""
    query = request.GET.get('query', '')
    sport_type = request.GET.get('sport_type', 'football')
    league_id = request.GET.get('league_id')
    team_id = request.GET.get('team_id')
    status_id = request.GET.get('status_id')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    is_live = request.GET.get('is_live')
    betting_status = request.GET.get('betting_status')
    page = int(request.GET.get('page', 1))
    page_size = int(request.GET.get('page_size', 20))
    ordering = request.GET.get('ordering', '-start_time')
    
    # 构建查询集
    if sport_type == 'football':
        queryset = FootballMatch.objects.select_related('league', 'home_team', 'away_team')
    elif sport_type == 'basketball':
        queryset = BasketballMatch.objects.select_related('league', 'home_team', 'away_team')
    else:
        return Response({
            'code': 400,
            'msg': '不支持的运动类型',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # 应用过滤条件
    if query:
        queryset = queryset.filter(
            Q(league__name__icontains=query) |
            Q(home_team__name__icontains=query) |
            Q(away_team__name__icontains=query) |
            Q(match_id__icontains=query)
        )
    
    if league_id:
        queryset = queryset.filter(league_id=league_id)
    
    if team_id:
        queryset = queryset.filter(Q(home_team_id=team_id) | Q(away_team_id=team_id))
    
    if status_id:
        queryset = queryset.filter(status_id=status_id)
    
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            queryset = queryset.filter(start_time__date__gte=start_date)
        except ValueError:
            pass
    
    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            queryset = queryset.filter(start_time__date__lte=end_date)
        except ValueError:
            pass
    
    if is_live is not None:
        queryset = queryset.filter(is_live=is_live.lower() == 'true')
    
    if betting_status:
        queryset = queryset.filter(betting_status=betting_status)
    
    # 排序
    queryset = queryset.order_by(ordering)
    
    # 分页
    total_count = queryset.count()
    start_index = (page - 1) * page_size
    end_index = start_index + page_size
    matches = queryset[start_index:end_index]
    
    # 序列化
    if sport_type == 'football':
        serializer = FootballMatchSerializer(matches, many=True)
    else:
        serializer = BasketballMatchSerializer(matches, many=True)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': {
            'matches': serializer.data,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_count': total_count,
                'total_pages': (total_count + page_size - 1) // page_size
            }
        }
    })


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_static(timeout=3600)
def bookmakers_list(request):
    """获取博彩公司列表"""
    bookmakers = Bookmaker.objects.filter(status='active').order_by('name')
    serializer = BookmakerSerializer(bookmakers, many=True)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': serializer.data
    })


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_static(timeout=3600)
def markets_list(request):
    """获取投注市场列表"""
    sport_type = request.GET.get('sport_type', 'football')
    
    markets = Market.objects.filter(
        sport_type=sport_type,
        status='active'
    ).order_by('name')
    
    serializer = MarketSerializer(markets, many=True)
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': serializer.data
    })


@api_view(['GET'])
@permission_classes([AllowAny])
@cache_api(timeout=300)
def match_count_by_status(request):
    """获取各状态比赛数量统计"""
    sport_type = request.GET.get('sport_type', 'football')
    
    if sport_type == 'football':
        queryset = FootballMatch.objects.all()
    elif sport_type == 'basketball':
        queryset = BasketballMatch.objects.all()
    else:
        return Response({
            'code': 400,
            'msg': '不支持的运动类型',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # 统计各状态数量
    status_counts = queryset.values('status_id').annotate(count=Count('id')).order_by('status_id')
    
    # 统计投注状态数量
    betting_status_counts = queryset.values('betting_status').annotate(count=Count('id'))
    
    # 统计实时状态数量
    live_count = queryset.filter(is_live=True).count()
    finished_count = queryset.filter(is_finished=True).count()
    upcoming_count = queryset.filter(
        start_time__gt=timezone.now(),
        is_finished=False
    ).count()
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': {
            'status_counts': list(status_counts),
            'betting_status_counts': list(betting_status_counts),
            'live_count': live_count,
            'finished_count': finished_count,
            'upcoming_count': upcoming_count
        }
    })