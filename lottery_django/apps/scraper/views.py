from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.shortcuts import render
from django.db.models import Avg, Count, Q
from datetime import datetime, timedelta
from django.utils import timezone

from .models import (
    LotteryMatch, OddsRecord, ScrapingLog, OddsAnalysis, LotteryResult,
    FootballLotteryMatch, FootballOddsRecord, FootballLotteryResult, Rx9Selection
)
from .services import SportteryScraper, MockScraper, Lottery500Scraper, FootballLotteryScraper
from .serializers import (
    LotteryMatchSerializer, 
    OddsRecordSerializer, 
    ScrapingLogSerializer,
    OddsAnalysisSerializer,
    FootballLotteryMatchSerializer,
    FootballOddsRecordSerializer,
    FootballLotteryResultSerializer,
    Rx9SelectionSerializer,
    FootballScrapingControlSerializer,
    FootballStatisticsSerializer,
    FootballMatchOddsHistorySerializer,
    FootballPeriodStatisticsSerializer
)


@method_decorator(login_required, name='dispatch')
class LotteryMatchViewSet(viewsets.ModelViewSet):
    """彩票比赛管理"""
    queryset = LotteryMatch.objects.all()
    serializer_class = LotteryMatchSerializer
    permission_classes = [AllowAny]  # 允许Django session认证
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # 过滤参数
        league = self.request.query_params.get('league')
        status = self.request.query_params.get('status')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if league:
            queryset = queryset.filter(league_name__icontains=league)
        
        if status:
            queryset = queryset.filter(status=status)
        
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
                queryset = queryset.filter(match_date__gte=date_from)
            except ValueError:
                pass
        
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
                queryset = queryset.filter(match_date__lte=date_to)
            except ValueError:
                pass
        
        return queryset.order_by('-match_time')
    
    @action(detail=False, methods=['get'])
    def upcoming_matches(self, request):
        """获取即将开始的比赛"""
        now = timezone.now()
        upcoming = self.get_queryset().filter(
            match_time__gt=now,
            status='upcoming'
        ).order_by('match_time')[:20]
        
        serializer = self.get_serializer(upcoming, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def live_matches(self, request):
        """获取进行中的比赛"""
        now = timezone.now()
        live = self.get_queryset().filter(
            match_time__lte=now,
            status='live'
        ).order_by('-match_time')[:20]
        
        serializer = self.get_serializer(live, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def finished_matches(self, request):
        """获取已结束的比赛"""
        finished = self.get_queryset().filter(
            status='finished'
        ).order_by('-match_time')[:20]
        
        serializer = self.get_serializer(finished, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def odds_history(self, request, pk=None):
        """获取比赛的赔率历史"""
        match = self.get_object()
        odds_records = OddsRecord.objects.filter(match=match).order_by('recorded_at')
        
        serializer = OddsRecordSerializer(odds_records, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def odds_analysis(self, request, pk=None):
        """获取比赛的赔率分析"""
        match = self.get_object()
        analysis = OddsAnalysis.objects.filter(match=match).order_by('-analysis_time')
        
        serializer = OddsAnalysisSerializer(analysis, many=True)
        return Response(serializer.data)


@method_decorator(login_required, name='dispatch')
class OddsRecordViewSet(viewsets.ReadOnlyModelViewSet):
    """赔率记录查看"""
    queryset = OddsRecord.objects.all()
    serializer_class = OddsRecordSerializer
    permission_classes = [AllowAny]  # 允许Django session认证
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # 过滤参数
        match_id = self.request.query_params.get('match_id')
        bet_type = self.request.query_params.get('bet_type')
        source = self.request.query_params.get('source')
        
        if match_id:
            queryset = queryset.filter(match__match_id=match_id)
        
        if bet_type:
            queryset = queryset.filter(bet_type=bet_type)
        
        if source:
            queryset = queryset.filter(source=source)
        
        return queryset.order_by('-recorded_at')
    
    @action(detail=False, methods=['get'])
    def latest_odds(self, request):
        """获取最新赔率"""
        latest = self.get_queryset().order_by('-recorded_at')[:50]
        serializer = self.get_serializer(latest, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def odds_statistics(self, request):
        """获取赔率统计"""
        stats = self.get_queryset().aggregate(
            total_records=Count('id'),
            avg_win_odds=Avg('odds_value', filter=Q(bet_type='win')),
            avg_draw_odds=Avg('odds_value', filter=Q(bet_type='draw')),
            avg_lose_odds=Avg('odds_value', filter=Q(bet_type='lose')),
        )
        
        return Response(stats)


@method_decorator(login_required, name='dispatch')
class ScrapingLogViewSet(viewsets.ReadOnlyModelViewSet):
    """爬取日志查看"""
    queryset = ScrapingLog.objects.all()
    serializer_class = ScrapingLogSerializer
    permission_classes = [AllowAny]  # 允许Django session认证
    
    def get_queryset(self):
        return super().get_queryset().order_by('-started_at')
    
    @action(detail=False, methods=['get'])
    def recent_logs(self, request):
        """获取最近的爬取日志"""
        recent = self.get_queryset()[:20]
        serializer = self.get_serializer(recent, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def scraping_statistics(self, request):
        """获取爬取统计"""
        # 最近7天的统计
        week_ago = timezone.now() - timedelta(days=7)
        recent_logs = self.get_queryset().filter(started_at__gte=week_ago)
        
        stats = recent_logs.aggregate(
            total_scraping=Count('id'),
            successful_scraping=Count('id', filter=Q(status='success')),
            failed_scraping=Count('id', filter=Q(status='failed')),
            total_matches=Count('matches_found'),
            total_odds=Count('odds_records_created'),
        )
        
        return Response(stats)


@method_decorator(login_required, name='dispatch')
class ScrapingControlViewSet(viewsets.ViewSet):
    """爬虫控制"""
    permission_classes = [AllowAny]  # 允许Django session认证
    
    @action(detail=False, methods=['post'])
    def start_scraping(self, request):
        """开始爬取"""
        try:
            scraper_type = request.data.get('scraper_type', 'real')
            
            if scraper_type == 'mock':
                scraper = MockScraper()
            else:
                scraper = SportteryScraper()
            
            result = scraper.scrape_odds_data()
            
            return Response({
                'success': result['success'],
                'message': '爬取完成' if result['success'] else '爬取失败',
                'data': result
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'爬取失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['post'])
    def start_500com_scraping(self, request):
        """启动500.com彩票数据爬取"""
        try:
            scraper = Lottery500Scraper()
            
            # 检查是否指定了特定彩票类型
            lottery_type = request.data.get('lottery_type')
            
            if lottery_type:
                # 爬取单个彩票类型
                result = scraper.scrape_single_lottery(lottery_type)
            else:
                # 爬取所有彩票类型
                result = scraper.scrape_all_lottery_data()
            
            return Response({
                'success': result['success'],
                'message': '500.com彩票数据爬取完成' if result['success'] else '爬取失败',
                'data': result
            }, status=status.HTTP_200_OK if result['success'] else status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'启动爬取失败: {str(e)}',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def lottery_types(self, request):
        """获取支持的彩票类型列表"""
        scraper = Lottery500Scraper()
        lottery_types = []
        
        for lottery_type, config in scraper.lottery_configs.items():
            lottery_types.append({
                'type': lottery_type,
                'name': config['name'],
                'url': config['url']
            })
        
        return Response({
            'success': True,
            'data': lottery_types
        })
    
    @action(detail=False, methods=['get'])
    def analyze_odds(self, request):
        """分析赔率趋势"""
        try:
            match_id = request.data.get('match_id')
            
            scraper = SportteryScraper()
            scraper.analyze_odds_trends(match_id)
            
            return Response({
                'success': True,
                'message': '赔率分析完成'
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'分析失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def scraping_status(self, request):
        """获取爬虫状态"""
        try:
            # 获取最近的爬取记录
            recent_log = ScrapingLog.objects.order_by('-started_at').first()
            
            if recent_log:
                status_info = {
                    'last_scraping': recent_log.started_at,
                    'status': recent_log.status,
                    'matches_found': recent_log.matches_found,
                    'odds_created': recent_log.odds_records_created,
                    'duration': recent_log.duration.total_seconds() if recent_log.duration else None,
                }
            else:
                status_info = {
                    'last_scraping': None,
                    'status': 'never',
                    'matches_found': 0,
                    'odds_created': 0,
                    'duration': None,
                }
            
            return Response(status_info)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'获取状态失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def scraper_management(request):
    """爬虫管理页面"""
    return render(request, 'admin/scraper_management.html')


@method_decorator(login_required, name='dispatch')
class LotteryResultViewSet(viewsets.ReadOnlyModelViewSet):
    """彩票开奖结果管理"""
    queryset = LotteryResult.objects.all()
    permission_classes = [AllowAny]  # 允许Django session认证
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # 过滤参数
        lottery_type = self.request.query_params.get('lottery_type')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if lottery_type:
            queryset = queryset.filter(lottery_type=lottery_type)
        
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
                queryset = queryset.filter(draw_date__gte=date_from)
            except ValueError:
                pass
        
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
                queryset = queryset.filter(draw_date__lte=date_to)
            except ValueError:
                pass
        
        return queryset.order_by('-draw_date')
    
    def list(self, request, *args, **kwargs):
        """获取彩票开奖结果列表"""
        queryset = self.get_queryset()
        
        # 分页
        page = self.paginate_queryset(queryset)
        if page is not None:
            data = []
            for result in page:
                data.append({
                    'id': result.id,
                    'lottery_type': result.lottery_type,
                    'draw_number': result.draw_number,
                    'draw_date': result.draw_date.strftime('%Y-%m-%d'),
                    'result_numbers': result.result_numbers,
                    'first_prize_amount': str(result.first_prize_amount) if result.first_prize_amount else None,
                    'first_prize_count': result.first_prize_count,
                    'source': result.source,
                    'status': result.status,
                    'created_at': result.created_at.strftime('%Y-%m-%d %H:%M:%S')
                })
            
            return self.get_paginated_response(data)
        
        # 如果没有分页
        data = []
        for result in queryset:
            data.append({
                'id': result.id,
                'lottery_type': result.lottery_type,
                'draw_number': result.draw_number,
                'draw_date': result.draw_date.strftime('%Y-%m-%d'),
                'result_numbers': result.result_numbers,
                'first_prize_amount': str(result.first_prize_amount) if result.first_prize_amount else None,
                'first_prize_count': result.first_prize_count,
                'source': result.source,
                'status': result.status,
                'created_at': result.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def latest_results(self, request):
        """获取最新开奖结果"""
        # 获取每种彩票类型的最新结果
        lottery_types = LotteryResult.objects.values_list('lottery_type', flat=True).distinct()
        latest_results = []
        
        for lottery_type in lottery_types:
            latest = LotteryResult.objects.filter(
                lottery_type=lottery_type
            ).order_by('-draw_date').first()
            
            if latest:
                latest_results.append({
                    'id': latest.id,
                    'lottery_type': latest.lottery_type,
                    'draw_number': latest.draw_number,
                    'draw_date': latest.draw_date.strftime('%Y-%m-%d'),
                    'result_numbers': latest.result_numbers,
                    'first_prize_amount': str(latest.first_prize_amount) if latest.first_prize_amount else None,
                    'first_prize_count': latest.first_prize_count,
                    'source': latest.source,
                    'status': latest.status
                })
        
        return Response({
            'success': True,
            'data': latest_results
        })
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """获取彩票统计信息"""
        stats = {}
        
        # 按彩票类型统计
        lottery_types = LotteryResult.objects.values_list('lottery_type', flat=True).distinct()
        
        for lottery_type in lottery_types:
            count = LotteryResult.objects.filter(lottery_type=lottery_type).count()
            latest = LotteryResult.objects.filter(
                lottery_type=lottery_type
            ).order_by('-draw_date').first()
            
            stats[lottery_type] = {
                'total_records': count,
                'latest_draw_date': latest.draw_date.strftime('%Y-%m-%d') if latest else None,
                'latest_draw_number': latest.draw_number if latest else None
            }
        
        # 总体统计
        total_records = LotteryResult.objects.count()
        latest_update = LotteryResult.objects.order_by('-created_at').first()
        
        return Response({
            'success': True,
            'data': {
                'total_records': total_records,
                'lottery_types_count': len(lottery_types),
                'latest_update': latest_update.created_at.strftime('%Y-%m-%d %H:%M:%S') if latest_update else None,
                'by_lottery_type': stats
            }
        })


# ==================== 足彩相关API视图 ====================

@method_decorator(login_required, name='dispatch')
class FootballLotteryMatchViewSet(viewsets.ModelViewSet):
    """足彩比赛管理"""
    queryset = FootballLotteryMatch.objects.all()
    serializer_class = FootballLotteryMatchSerializer
    permission_classes = [AllowAny]  # 允许Django session认证
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # 过滤参数
        expect_period = self.request.query_params.get('expect_period')
        league = self.request.query_params.get('league')
        status = self.request.query_params.get('status')
        is_rx9_selected = self.request.query_params.get('is_rx9_selected')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if expect_period:
            queryset = queryset.filter(expect_period=expect_period)
        
        if league:
            queryset = queryset.filter(league_name__icontains=league)
        
        if status:
            queryset = queryset.filter(status=status)
        
        if is_rx9_selected is not None:
            queryset = queryset.filter(is_rx9_selected=is_rx9_selected.lower() == 'true')
        
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
                queryset = queryset.filter(match_date__gte=date_from)
            except ValueError:
                pass
        
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
                queryset = queryset.filter(match_date__lte=date_to)
            except ValueError:
                pass
        
        return queryset.order_by('-expect_period', 'match_number')
    
    @action(detail=False, methods=['get'])
    def upcoming_matches(self, request):
        """获取即将开始的足彩比赛"""
        now = timezone.now()
        upcoming = self.get_queryset().filter(
            match_time__gt=now,
            status='upcoming'
        ).order_by('match_time')[:20]
        
        serializer = self.get_serializer(upcoming, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def live_matches(self, request):
        """获取进行中的足彩比赛"""
        now = timezone.now()
        live = self.get_queryset().filter(
            match_time__lte=now,
            status='live'
        ).order_by('-match_time')[:20]
        
        serializer = self.get_serializer(live, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def finished_matches(self, request):
        """获取已结束的足彩比赛"""
        finished = self.get_queryset().filter(
            status='finished'
        ).order_by('-match_time')[:20]
        
        serializer = self.get_serializer(finished, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def rx9_selected_matches(self, request):
        """获取任选九选中的比赛"""
        rx9_matches = self.get_queryset().filter(
            is_rx9_selected=True
        ).order_by('-expect_period', 'match_number')
        
        serializer = self.get_serializer(rx9_matches, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def odds_history(self, request, pk=None):
        """获取足彩比赛的赔率历史"""
        match = self.get_object()
        odds_records = FootballOddsRecord.objects.filter(football_match=match).order_by('recorded_at')
        
        serializer = FootballOddsRecordSerializer(odds_records, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def periods(self, request):
        """获取所有期号列表"""
        periods = FootballLotteryMatch.objects.values_list('expect_period', flat=True).distinct().order_by('-expect_period')
        
        return Response({
            'success': True,
            'data': list(periods)
        })


@method_decorator(login_required, name='dispatch')
class FootballOddsRecordViewSet(viewsets.ReadOnlyModelViewSet):
    """足彩赔率记录查看"""
    queryset = FootballOddsRecord.objects.all()
    serializer_class = FootballOddsRecordSerializer
    permission_classes = [AllowAny]  # 允许Django session认证
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # 过滤参数
        expect_period = self.request.query_params.get('expect_period')
        match_number = self.request.query_params.get('match_number')
        football_bet_type = self.request.query_params.get('football_bet_type')
        source = self.request.query_params.get('source')
        
        if expect_period:
            queryset = queryset.filter(expect_period=expect_period)
        
        if match_number:
            queryset = queryset.filter(match_number=match_number)
        
        if football_bet_type:
            queryset = queryset.filter(football_bet_type=football_bet_type)
        
        if source:
            queryset = queryset.filter(source=source)
        
        return queryset.order_by('-recorded_at')
    
    @action(detail=False, methods=['get'])
    def latest_odds(self, request):
        """获取最新足彩赔率"""
        latest = self.get_queryset().order_by('-recorded_at')[:50]
        serializer = self.get_serializer(latest, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def odds_statistics(self, request):
        """获取足彩赔率统计"""
        stats = self.get_queryset().aggregate(
            total_records=Count('id'),
            avg_win_odds=Avg('odds_value', filter=Q(football_bet_type='win')),
            avg_draw_odds=Avg('odds_value', filter=Q(football_bet_type='draw')),
            avg_lose_odds=Avg('odds_value', filter=Q(football_bet_type='lose')),
        )
        
        return Response(stats)


@method_decorator(login_required, name='dispatch')
class FootballLotteryResultViewSet(viewsets.ReadOnlyModelViewSet):
    """足彩开奖结果管理"""
    queryset = FootballLotteryResult.objects.all()
    serializer_class = FootballLotteryResultSerializer
    permission_classes = [AllowAny]  # 允许Django session认证
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # 过滤参数
        expect_period = self.request.query_params.get('expect_period')
        lottery_type = self.request.query_params.get('lottery_type')
        status = self.request.query_params.get('status')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if expect_period:
            queryset = queryset.filter(expect_period=expect_period)
        
        if lottery_type:
            queryset = queryset.filter(lottery_type=lottery_type)
        
        if status:
            queryset = queryset.filter(status=status)
        
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
                queryset = queryset.filter(draw_date__gte=date_from)
            except ValueError:
                pass
        
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
                queryset = queryset.filter(draw_date__lte=date_to)
            except ValueError:
                pass
        
        return queryset.order_by('-expect_period')
    
    @action(detail=False, methods=['get'])
    def latest_results(self, request):
        """获取最新足彩开奖结果"""
        # 获取每种足彩类型的最新结果
        lottery_types = FootballLotteryResult.objects.values_list('lottery_type', flat=True).distinct()
        latest_results = []
        
        for lottery_type in lottery_types:
            latest = FootballLotteryResult.objects.filter(
                lottery_type=lottery_type
            ).order_by('-expect_period').first()
            
            if latest:
                latest_results.append({
                    'id': latest.id,
                    'expect_period': latest.expect_period,
                    'lottery_type': latest.lottery_type,
                    'lottery_type_display': latest.get_lottery_type_display(),
                    'draw_date': latest.draw_date.strftime('%Y-%m-%d'),
                    'match_results': latest.match_results,
                    'first_prize_amount': str(latest.first_prize_amount) if latest.first_prize_amount else None,
                    'first_prize_count': latest.first_prize_count,
                    'status': latest.status,
                    'status_display': latest.get_status_display()
                })
        
        return Response({
            'success': True,
            'data': latest_results
        })
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """获取足彩统计信息"""
        stats = {}
        
        # 按足彩类型统计
        lottery_types = FootballLotteryResult.objects.values_list('lottery_type', flat=True).distinct()
        
        for lottery_type in lottery_types:
            count = FootballLotteryResult.objects.filter(lottery_type=lottery_type).count()
            latest = FootballLotteryResult.objects.filter(
                lottery_type=lottery_type
            ).order_by('-expect_period').first()
            
            stats[lottery_type] = {
                'total_records': count,
                'latest_period': latest.expect_period if latest else None,
                'latest_draw_date': latest.draw_date.strftime('%Y-%m-%d') if latest else None
            }
        
        # 总体统计
        total_records = FootballLotteryResult.objects.count()
        latest_update = FootballLotteryResult.objects.order_by('-created_at').first()
        
        return Response({
            'success': True,
            'data': {
                'total_records': total_records,
                'lottery_types_count': len(lottery_types),
                'latest_update': latest_update.created_at.strftime('%Y-%m-%d %H:%M:%S') if latest_update else None,
                'by_lottery_type': stats
            }
        })


@method_decorator(login_required, name='dispatch')
class Rx9SelectionViewSet(viewsets.ModelViewSet):
    """任选九选中场次管理"""
    queryset = Rx9Selection.objects.all()
    serializer_class = Rx9SelectionSerializer
    permission_classes = [AllowAny]  # 允许Django session认证
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # 过滤参数
        expect_period = self.request.query_params.get('expect_period')
        is_selected = self.request.query_params.get('is_selected')
        
        if expect_period:
            queryset = queryset.filter(football_match__expect_period=expect_period)
        
        if is_selected is not None:
            queryset = queryset.filter(is_selected=is_selected.lower() == 'true')
        
        return queryset.order_by('football_match__expect_period', 'football_match__match_number')
    
    @action(detail=False, methods=['get'])
    def selected_matches(self, request):
        """获取选中的比赛"""
        selected = self.get_queryset().filter(is_selected=True)
        serializer = self.get_serializer(selected, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def period_selections(self, request):
        """获取指定期号的选中情况"""
        expect_period = request.query_params.get('expect_period')
        if not expect_period:
            return Response({
                'success': False,
                'message': '请指定期号'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        selections = self.get_queryset().filter(football_match__expect_period=expect_period)
        serializer = self.get_serializer(selections, many=True)
        return Response(serializer.data)


@method_decorator(login_required, name='dispatch')
class FootballScrapingControlViewSet(viewsets.ViewSet):
    """足彩爬虫控制"""
    permission_classes = [AllowAny]  # 允许Django session认证
    
    @action(detail=False, methods=['post'])
    def start_football_scraping(self, request):
        """启动足彩数据爬取"""
        try:
            serializer = FootballScrapingControlSerializer(data=request.data)
            if not serializer.is_valid():
                return Response({
                    'success': False,
                    'message': '参数验证失败',
                    'errors': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
            
            lottery_type = serializer.validated_data['lottery_type']
            expect_period = serializer.validated_data.get('expect_period')
            
            scraper = FootballLotteryScraper()
            
            if lottery_type == 'sfc':
                result = scraper.scrape_sfc_data(expect_period)
            elif lottery_type == 'rx9':
                result = scraper.scrape_rx9_data(expect_period)
            else:
                result = scraper.scrape_football_lottery_data(lottery_type, expect_period)
            
            return Response({
                'success': result['success'],
                'message': '足彩数据爬取完成' if result['success'] else '爬取失败',
                'data': result
            }, status=status.HTTP_200_OK if result['success'] else status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'启动足彩爬取失败: {str(e)}',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def football_lottery_types(self, request):
        """获取支持的足彩类型列表"""
        football_types = [
            {
                'type': 'sfc',
                'name': '胜负彩',
                'url': 'https://trade.500.com/sfc/'
            },
            {
                'type': 'rx9',
                'name': '任选九',
                'url': 'https://trade.500.com/rx9/'
            }
        ]
        
        return Response({
            'success': True,
            'data': football_types
        })
    
    @action(detail=False, methods=['get'])
    def football_scraping_status(self, request):
        """获取足彩爬虫状态"""
        try:
            # 获取最近的足彩爬取记录
            recent_log = ScrapingLog.objects.filter(
                target_type__in=['football_sfc', 'football_rx9']
            ).order_by('-started_at').first()
            
            if recent_log:
                status_info = {
                    'last_scraping': recent_log.started_at,
                    'status': recent_log.status,
                    'target_type': recent_log.target_type,
                    'matches_found': recent_log.matches_found,
                    'odds_created': recent_log.odds_records_created,
                    'duration': recent_log.duration.total_seconds() if recent_log.duration else None,
                }
            else:
                status_info = {
                    'last_scraping': None,
                    'status': 'never',
                    'target_type': None,
                    'matches_found': 0,
                    'odds_created': 0,
                    'duration': None,
                }
            
            return Response(status_info)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'获取足彩爬虫状态失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@method_decorator(login_required, name='dispatch')
class FootballStatisticsViewSet(viewsets.ViewSet):
    """足彩统计信息"""
    permission_classes = [AllowAny]  # 允许Django session认证
    
    @action(detail=False, methods=['get'])
    def overview(self, request):
        """获取足彩数据概览统计"""
        try:
            # 基础统计
            total_matches = FootballLotteryMatch.objects.count()
            total_odds_records = FootballOddsRecord.objects.count()
            total_results = FootballLotteryResult.objects.count()
            total_rx9_selections = Rx9Selection.objects.count()
            
            # 最新期号
            latest_match = FootballLotteryMatch.objects.order_by('-expect_period').first()
            latest_period = latest_match.expect_period if latest_match else None
            
            # 最新更新时间
            latest_update = FootballLotteryMatch.objects.order_by('-updated_at').first()
            latest_update_time = latest_update.updated_at if latest_update else None
            
            stats = {
                'total_matches': total_matches,
                'total_odds_records': total_odds_records,
                'total_results': total_results,
                'total_rx9_selections': total_rx9_selections,
                'latest_period': latest_period,
                'latest_update': latest_update_time
            }
            
            return Response({
                'success': True,
                'data': stats
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'获取足彩统计信息失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def period_statistics(self, request):
        """获取期号统计信息"""
        try:
            # 按期号统计
            periods = FootballLotteryMatch.objects.values('expect_period').annotate(
                match_count=Count('id'),
                rx9_selected_count=Count('id', filter=Q(is_rx9_selected=True))
            ).order_by('-expect_period')[:10]  # 最近10期
            
            period_stats = []
            for period in periods:
                # 计算平均赔率
                odds_stats = FootballOddsRecord.objects.filter(
                    expect_period=period['expect_period']
                ).aggregate(
                    avg_win_odds=Avg('odds_value', filter=Q(football_bet_type='win')),
                    avg_draw_odds=Avg('odds_value', filter=Q(football_bet_type='draw')),
                    avg_lose_odds=Avg('odds_value', filter=Q(football_bet_type='lose'))
                )
                
                period_stats.append({
                    'expect_period': period['expect_period'],
                    'match_count': period['match_count'],
                    'rx9_selected_count': period['rx9_selected_count'],
                    'avg_win_odds': odds_stats['avg_win_odds'],
                    'avg_draw_odds': odds_stats['avg_draw_odds'],
                    'avg_lose_odds': odds_stats['avg_lose_odds']
                })
            
            return Response({
                'success': True,
                'data': period_stats
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'获取期号统计信息失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def export_data(self, request):
        """导出足彩数据"""
        try:
            export_type = request.query_params.get('type', 'matches')
            expect_period = request.query_params.get('expect_period')
            
            if export_type == 'matches':
                queryset = FootballLotteryMatch.objects.all()
                if expect_period:
                    queryset = queryset.filter(expect_period=expect_period)
                
                data = []
                for match in queryset:
                    data.append({
                        '期号': match.expect_period,
                        '比赛序号': match.match_number,
                        '联赛': match.league_name,
                        '主队': match.home_team,
                        '客队': match.away_team,
                        '比赛时间': match.match_time.strftime('%Y-%m-%d %H:%M:%S') if match.match_time else None,
                        '状态': match.get_status_display(),
                        '任选九选中': '是' if match.is_rx9_selected else '否',
                        '足彩状态': match.get_sfc_status_display(),
                        '足彩结果': match.sfc_result
                    })
            
            elif export_type == 'odds':
                queryset = FootballOddsRecord.objects.all()
                if expect_period:
                    queryset = queryset.filter(expect_period=expect_period)
                
                data = []
                for odds in queryset:
                    data.append({
                        '期号': odds.expect_period,
                        '比赛序号': odds.match_number,
                        '投注类型': odds.get_football_bet_type_display(),
                        '赔率值': odds.odds_value,
                        '赔率变化': odds.odds_change,
                        '数据来源': odds.source,
                        '记录时间': odds.recorded_at.strftime('%Y-%m-%d %H:%M:%S')
                    })
            
            elif export_type == 'results':
                queryset = FootballLotteryResult.objects.all()
                if expect_period:
                    queryset = queryset.filter(expect_period=expect_period)
                
                data = []
                for result in queryset:
                    data.append({
                        '期号': result.expect_period,
                        '彩票类型': result.get_lottery_type_display(),
                        '开奖日期': result.draw_date.strftime('%Y-%m-%d'),
                        '开奖时间': result.draw_time.strftime('%Y-%m-%d %H:%M:%S') if result.draw_time else None,
                        '一等奖金额': str(result.first_prize_amount) if result.first_prize_amount else None,
                        '一等奖注数': result.first_prize_count,
                        '二等奖金额': str(result.second_prize_amount) if result.second_prize_amount else None,
                        '二等奖注数': result.second_prize_count,
                        '销量': str(result.sales_amount) if result.sales_amount else None,
                        '奖池金额': str(result.pool_amount) if result.pool_amount else None,
                        '状态': result.get_status_display()
                    })
            
            else:
                return Response({
                    'success': False,
                    'message': '不支持的导出类型'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            return Response({
                'success': True,
                'data': data,
                'count': len(data)
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'导出数据失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
