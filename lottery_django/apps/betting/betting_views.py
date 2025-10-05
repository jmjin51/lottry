"""
投注API视图
"""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.utils import timezone
from django.db import transaction, models
from django.core.paginator import Paginator
from decimal import Decimal
from .models import (
    BetType, Bet, BetSelection, Order, BetLimit, 
    FollowOrder, FollowRecord
)
from .serializers import (
    BetTypeSerializer, BetSerializer, OrderSerializer,
    BetLimitSerializer, FollowOrderSerializer, FollowRecordSerializer,
    BetCreateSerializer, BetQuerySerializer, BetCancelSerializer,
    BetStatisticsQuerySerializer, BetSummarySerializer
)
from .services import OddsService
from .validators import BetValidationService
from apps.users.models import User
from apps.sports.models import FootballMatch, BasketballMatch, Market, Bookmaker
import logging
import uuid

logger = logging.getLogger('lottery_django.betting')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_bet(request):
    """创建投注"""
    try:
        serializer = BetCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'code': 400,
                'msg': '参数验证失败',
                'data': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        user = request.user
        
        # 获取投注类型
        bet_type = BetType.objects.get(bet_type_id=data['bet_type_id'])
        
        # 验证投注
        validation_service = BetValidationService()
        validation_result = validation_service.validate_bet(
            user=user,
            bet_type=bet_type,
            bet_amount=data['bet_amount'],
            selections=data['selections']
        )
        
        if not validation_result['valid']:
            return Response({
                'code': 400,
                'msg': '投注验证失败',
                'data': validation_result['errors']
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 计算赔率和奖金
        odds_service = OddsService()
        total_odds = odds_service.calculate_bet_odds(data['selections'], bet_type.bet_type)
        potential_win = odds_service.calculate_potential_win(data['bet_amount'], data['selections'], bet_type.bet_type)
        commission = odds_service.calculate_commission(data['bet_amount'], data['bet_type_id'])
        net_profit = potential_win - data['bet_amount'] - commission
        
        with transaction.atomic():
            # 创建投注
            bet = Bet.objects.create(
                bet_id=str(uuid.uuid4()),
                user=user,
                bet_type=bet_type,
                bet_amount=data['bet_amount'],
                odds=total_odds,
                potential_win=potential_win,
                commission=commission,
                net_profit=net_profit,
                status='pending'
            )
            
            # 创建投注选择
            for selection_data in data['selections']:
                BetSelection.objects.create(
                    selection_id=str(uuid.uuid4()),
                    bet=bet,
                    match_id=selection_data['match_id'],
                    sport_type=selection_data.get('sport_type', 'football'),
                    market_id=selection_data['market_id'],
                    bookmaker_id=selection_data.get('bookmaker_id', ''),
                    selection_type=selection_data.get('selection_type', ''),
                    selection_value=selection_data.get('selection_value', ''),
                    odds=selection_data['odds'],
                    status='pending'
                )
            
            # 扣除用户余额
            user.subtract_money(data['bet_amount'], 'bet_placed', f'投注下单: {bet.bet_id}')
            
            # 记录投注历史
            BetHistory.objects.create(
                history_id=str(uuid.uuid4()),
                user=user,
                bet=bet,
                action='create',
                old_status='',
                new_status='pending',
                amount=data['bet_amount'],
                balance=user.money,
                remark='投注下单'
            )
        
        # 返回投注信息
        bet_serializer = BetSerializer(bet)
        
        return Response({
            'code': 201,
            'msg': '投注创建成功',
            'data': bet_serializer.data
        }, status=status.HTTP_201_CREATED)
    
    except Exception as e:
        logger.error(f"创建投注失败: {e}")
        return Response({
            'code': 500,
            'msg': '创建投注失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_bet_detail(request, bet_id):
    """获取投注详情"""
    try:
        bet = Bet.objects.select_related('user', 'bet_type').prefetch_related('selections').get(bet_id=bet_id)
        
        # 检查权限
        if bet.user != request.user and not request.user.is_staff:
            return Response({
                'code': 403,
                'msg': '无权访问此投注',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = BetSerializer(bet)
        
        return Response({
            'code': 200,
            'msg': '获取投注详情成功',
            'data': serializer.data
        })
    
    except Bet.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '投注不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    
    except Exception as e:
        logger.error(f"获取投注详情失败: {e}")
        return Response({
            'code': 500,
            'msg': '获取投注详情失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_bets(request):
    """获取用户投注列表"""
    try:
        serializer = BetQuerySerializer(data=request.GET)
        if not serializer.is_valid():
            return Response({
                'code': 400,
                'msg': '参数验证失败',
                'data': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        user = request.user
        
        # 构建查询
        queryset = Bet.objects.filter(user=user).select_related('bet_type').prefetch_related('selections')
        
        # 状态筛选
        if data.get('status'):
            queryset = queryset.filter(status=data['status'])
        
        # 投注类型筛选
        if data.get('bet_type_id'):
            queryset = queryset.filter(bet_type__bet_type_id=data['bet_type_id'])
        
        # 时间筛选
        if data.get('start_date'):
            queryset = queryset.filter(create_time__gte=data['start_date'])
        
        if data.get('end_date'):
            queryset = queryset.filter(create_time__lte=data['end_date'])
        
        # 排序
        queryset = queryset.order_by('-create_time')
        
        # 分页
        page = data.get('page', 1)
        page_size = data.get('page_size', 20)
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 序列化
        bet_serializer = BetSerializer(page_obj.object_list, many=True)
        
        return Response({
            'code': 200,
            'msg': '获取投注列表成功',
            'data': {
                'bets': bet_serializer.data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_pages': paginator.num_pages,
                    'total_count': paginator.count,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
    
    except Exception as e:
        logger.error(f"获取用户投注列表失败: {e}")
        return Response({
            'code': 500,
            'msg': '获取投注列表失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_bet_history(request):
    """获取投注历史"""
    try:
        serializer = BetQuerySerializer(data=request.GET)
        if not serializer.is_valid():
            return Response({
                'code': 400,
                'msg': '参数验证失败',
                'data': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        user = request.user
        
        # 构建查询
        queryset = BetHistory.objects.filter(user=user).select_related('bet', 'bet__bet_type')
        
        # 时间筛选
        if data.get('start_date'):
            queryset = queryset.filter(create_time__gte=data['start_date'])
        
        if data.get('end_date'):
            queryset = queryset.filter(create_time__lte=data['end_date'])
        
        # 排序
        queryset = queryset.order_by('-create_time')
        
        # 分页
        page = data.get('page', 1)
        page_size = data.get('page_size', 20)
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 序列化
        history_serializer = BetHistorySerializer(page_obj.object_list, many=True)
        
        return Response({
            'code': 200,
            'msg': '获取投注历史成功',
            'data': {
                'history': history_serializer.data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_pages': paginator.num_pages,
                    'total_count': paginator.count,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
    
    except Exception as e:
        logger.error(f"获取投注历史失败: {e}")
        return Response({
            'code': 500,
            'msg': '获取投注历史失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_bet(request):
    """取消投注"""
    try:
        serializer = BetCancelSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'code': 400,
                'msg': '参数验证失败',
                'data': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        user = request.user
        
        bet = Bet.objects.get(bet_id=data['bet_id'])
        
        # 检查权限
        if bet.user != user:
            return Response({
                'code': 403,
                'msg': '无权取消此投注',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 检查状态
        if bet.status not in ['pending', 'confirmed']:
            return Response({
                'code': 400,
                'msg': '只能取消待处理或已确认的投注',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        with transaction.atomic():
            # 更新投注状态
            old_status = bet.status
            bet.status = 'cancelled'
            bet.save()
            
            # 退还用户余额
            user.add_money(bet.bet_amount, 'bet_cancelled', f'投注取消: {bet.bet_id}')
            
            # 更新投注选择状态
            bet.selections.all().update(status='cancelled')
            
            # 记录投注历史
            BetHistory.objects.create(
                history_id=str(uuid.uuid4()),
                user=user,
                bet=bet,
                action='cancel',
                old_status=old_status,
                new_status='cancelled',
                amount=bet.bet_amount,
                balance=user.money,
                remark=data.get('reason', '用户取消投注')
            )
        
        return Response({
            'code': 200,
            'msg': '投注取消成功',
            'data': {
                'bet_id': bet.bet_id,
                'status': bet.status,
                'refund_amount': float(bet.bet_amount)
            }
        })
    
    except Bet.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '投注不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    
    except Exception as e:
        logger.error(f"取消投注失败: {e}")
        return Response({
            'code': 500,
            'msg': '取消投注失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_bet_statistics(request):
    """获取投注统计"""
    try:
        user = request.user
        
        # 使用Bet 모델로 기본 통계 계산
        from django.db.models import Count, Sum, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 获取最近30天的投注数据
        thirty_days_ago = timezone.now() - timedelta(days=30)
        
        # 基本统计
        total_bets = Bet.objects.filter(user=user).count()
        total_amount = Bet.objects.filter(user=user).aggregate(
            total=Sum('bet_amount')
        )['total'] or 0
        
        recent_bets = Bet.objects.filter(
            user=user,
            create_time__gte=thirty_days_ago
        ).count()
        
        recent_amount = Bet.objects.filter(
            user=user,
            create_time__gte=thirty_days_ago
        ).aggregate(
            total=Sum('bet_amount')
        )['total'] or 0
        
        # 返回简化的统计数据
        statistics_data = {
            'total_bets': total_bets,
            'total_amount': float(total_amount),
            'recent_bets': recent_bets,
            'recent_amount': float(recent_amount),
            'period': '30天',
            'last_updated': timezone.now().isoformat()
        }
        
        return Response({
            'code': 200,
            'msg': '获取投注统计成功',
            'data': statistics_data
        })
    
    except Exception as e:
        logger.error(f"获取投注统计失败: {e}")
        return Response({
            'code': 500,
            'msg': '获取投注统计失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_bet_summary(request):
    """获取投注摘要"""
    try:
        user = request.user
        
        # 计算统计数据
        total_bets = Bet.objects.filter(user=user).count()
        total_amount = Bet.objects.filter(user=user).aggregate(
            total=models.Sum('bet_amount')
        )['total'] or Decimal('0.00')
        
        total_wins = Bet.objects.filter(user=user, status='won').count()
        total_win_amount = Bet.objects.filter(user=user, status='won').aggregate(
            total=models.Sum('potential_win')
        )['total'] or Decimal('0.00')
        
        total_losses = Bet.objects.filter(user=user, status='lost').count()
        total_loss_amount = Bet.objects.filter(user=user, status='lost').aggregate(
            total=models.Sum('bet_amount')
        )['total'] or Decimal('0.00')
        
        pending_bets = Bet.objects.filter(user=user, status__in=['pending', 'confirmed']).count()
        pending_amount = Bet.objects.filter(user=user, status__in=['pending', 'confirmed']).aggregate(
            total=models.Sum('bet_amount')
        )['total'] or Decimal('0.00')
        
        # 计算胜率
        win_rate = Decimal('0.00')
        if total_bets > 0:
            win_rate = (total_wins / total_bets) * 100
        
        # 计算盈亏
        profit_loss = total_win_amount - total_loss_amount
        
        summary_data = {
            'total_bets': total_bets,
            'total_amount': float(total_amount),
            'total_wins': total_wins,
            'total_win_amount': float(total_win_amount),
            'total_losses': total_losses,
            'total_loss_amount': float(total_loss_amount),
            'win_rate': float(win_rate),
            'profit_loss': float(profit_loss),
            'pending_bets': pending_bets,
            'pending_amount': float(pending_amount)
        }
        
        return Response({
            'code': 200,
            'msg': '获取投注摘要成功',
            'data': summary_data
        })
    
    except Exception as e:
        logger.error(f"获取投注摘要失败: {e}")
        return Response({
            'code': 500,
            'msg': '获取投注摘要失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_bet_types(request):
    """获取投注类型列表"""
    try:
        queryset = BetType.objects.filter(is_active=True).order_by('name')
        serializer = BetTypeSerializer(queryset, many=True)
        
        return Response({
            'code': 200,
            'msg': '获取投注类型成功',
            'data': serializer.data
        })
    
    except Exception as e:
        logger.error(f"获取投注类型失败: {e}")
        return Response({
            'code': 500,
            'msg': '获取投注类型失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_bet_rules(request):
    """获取投注规则列表"""
    try:
        queryset = BetRule.objects.filter(status='active').order_by('priority')
        serializer = BetRuleSerializer(queryset, many=True)
        
        return Response({
            'code': 200,
            'msg': '获取投注规则成功',
            'data': serializer.data
        })
    
    except Exception as e:
        logger.error(f"获取投注规则失败: {e}")
        return Response({
            'code': 500,
            'msg': '获取投注规则失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_limits(request):
    """获取用户投注限制"""
    try:
        user = request.user
        
        # 获取用户投注限制
        limits = BetLimit.objects.filter(user=user, status='active').order_by('limit_type')
        serializer = BetLimitSerializer(limits, many=True)
        
        return Response({
            'code': 200,
            'msg': '获取投注限制成功',
            'data': serializer.data
        })
    
    except Exception as e:
        logger.error(f"获取投注限制失败: {e}")
        return Response({
            'code': 500,
            'msg': '获取投注限制失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def betting_methods_management(request):
    """投注方式管理页面"""
    from django.shortcuts import render
    return render(request, 'admin/betting_methods.html')


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_popular_bets(request):
    """获取热门投注"""
    try:
        # 模拟热门投注数据
        popular_bets = [
            {
                'id': 1,
                'lottery_type_name': '双色球',
                'play_type': '单式',
                'amount': 10.00,
                'bet_count': 156,
                'popularity_score': 95
            },
            {
                'id': 2,
                'lottery_type_name': '大乐透',
                'play_type': '复式',
                'amount': 20.00,
                'bet_count': 89,
                'popularity_score': 87
            },
            {
                'id': 3,
                'lottery_type_name': '福彩3D',
                'play_type': '直选',
                'amount': 5.00,
                'bet_count': 234,
                'popularity_score': 92
            }
        ]
        
        return Response({
            'code': 200,
            'msg': '获取热门投注成功',
            'data': popular_bets
        })
        
    except Exception as e:
        logger.error(f'获取热门投注失败: {e}')
        return Response({
            'code': 500,
            'msg': '获取热门投注失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_recommended_bets(request):
    """获取推荐投注"""
    try:
        # 模拟推荐投注数据
        recommended_bets = [
            {
                'id': 1,
                'lottery_type_name': '双色球',
                'play_type': '胆拖',
                'recommendation_score': 88,
                'reason': '历史中奖率高',
                'expected_return': 1.85
            },
            {
                'id': 2,
                'lottery_type_name': '大乐透',
                'play_type': '复式',
                'recommendation_score': 92,
                'reason': '号码分布均匀',
                'expected_return': 2.15
            },
            {
                'id': 3,
                'lottery_type_name': '福彩3D',
                'play_type': '组选',
                'recommendation_score': 85,
                'reason': '冷热号码分析',
                'expected_return': 1.65
            }
        ]
        
        return Response({
            'code': 200,
            'msg': '获取推荐投注成功',
            'data': recommended_bets
        })
        
    except Exception as e:
        logger.error(f'获取推荐投注失败: {e}')
        return Response({
            'code': 500,
            'msg': '获取推荐投注失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_lottery_results(request):
    """获取彩票开奖结果"""
    try:
        lottery_type = request.GET.get('type', 'ssc')
        
        # 模拟彩票开奖结果数据
        lottery_results = [
            {
                'id': 1,
                'lottery_type': lottery_type,
                'lottery_type_name': '时时彩',
                'period': '2025001',
                'numbers': ['1', '2', '3', '4', '5'],
                'open_time': '2025-01-01 10:00:00',
                'status': 'opened'
            },
            {
                'id': 2,
                'lottery_type': lottery_type,
                'lottery_type_name': '时时彩',
                'period': '2025002',
                'numbers': ['6', '7', '8', '9', '0'],
                'open_time': '2025-01-01 10:10:00',
                'status': 'opened'
            }
        ]
        
        return Response({
            'code': 200,
            'msg': '获取彩票开奖结果成功',
            'data': lottery_results
        })
        
    except Exception as e:
        logger.error(f'获取彩票开奖结果失败: {e}')
        return Response({
            'code': 500,
            'msg': '获取彩票开奖结果失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_lottery_periods(request):
    """获取彩票期号信息"""
    try:
        lottery_type = request.GET.get('type', 'ssc')
        
        # 模拟彩票期号数据
        period_info = {
            'current_period': '2025003',
            'next_period': '2025004',
            'current_status': 'betting',
            'next_open_time': '2025-01-01 10:20:00',
            'betting_deadline': '2025-01-01 10:19:30'
        }
        
        return Response({
            'code': 200,
            'msg': '获取彩票期号信息成功',
            'data': period_info
        })
        
    except Exception as e:
        logger.error(f'获取彩票期号信息失败: {e}')
        return Response({
            'code': 500,
            'msg': '获取彩票期号信息失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_unread_notification_count(request):
    """获取未读通知数量"""
    try:
        # 模拟未读通知数量
        unread_count = 3
        
        return Response({
            'code': 200,
            'msg': '获取未读通知数量成功',
            'data': {
                'unread_count': unread_count
            }
        })
        
    except Exception as e:
        logger.error(f'获取未读通知数量失败: {e}')
        return Response({
            'code': 500,
            'msg': '获取未读通知数量失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)