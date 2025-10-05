"""
赔率计算API视图
"""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.utils import timezone
from decimal import Decimal
from .models import BetType
from .services import OddsService, RealTimeOddsService, OddsNotificationService
from .calculators import OddsCalculatorFactory, OddsValidator
from apps.sports.models import FootballMatch, BasketballMatch, Market, Bookmaker
import logging

logger = logging.getLogger('lottery_django.betting')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_bet_odds(request):
    """计算投注赔率"""
    try:
        selections = request.data.get('selections', [])
        bet_type = request.data.get('bet_type')
        
        if not selections:
            return Response({
                'code': 400,
                'msg': '投注选择不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not bet_type:
            return Response({
                'code': 400,
                'msg': '投注类型不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 计算赔率
        odds_service = OddsService()
        total_odds = odds_service.calculate_bet_odds(selections, bet_type)
        
        return Response({
            'code': 200,
            'msg': '赔率计算成功',
            'data': {
                'total_odds': float(total_odds),
                'selections_count': len(selections),
                'bet_type': bet_type
            }
        })
    
    except Exception as e:
        logger.error(f"计算投注赔率失败: {e}")
        return Response({
            'code': 400,
            'msg': '赔率计算失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_potential_win(request):
    """计算潜在奖金"""
    try:
        bet_amount = request.data.get('bet_amount')
        selections = request.data.get('selections', [])
        bet_type = request.data.get('bet_type')
        
        if not bet_amount:
            return Response({
                'code': 400,
                'msg': '投注金额不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not selections:
            return Response({
                'code': 400,
                'msg': '投注选择不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not bet_type:
            return Response({
                'code': 400,
                'msg': '投注类型不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 计算潜在奖金
        odds_service = OddsService()
        potential_win = odds_service.calculate_potential_win(
            Decimal(str(bet_amount)), selections, bet_type
        )
        
        return Response({
            'code': 200,
            'msg': '潜在奖金计算成功',
            'data': {
                'bet_amount': float(bet_amount),
                'potential_win': float(potential_win),
                'selections_count': len(selections),
                'bet_type': bet_type
            }
        })
    
    except Exception as e:
        logger.error(f"计算潜在奖金失败: {e}")
        return Response({
            'code': 400,
            'msg': '潜在奖金计算失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_commission(request):
    """计算佣金"""
    try:
        bet_amount = request.data.get('bet_amount')
        bet_type_id = request.data.get('bet_type_id')
        
        if not bet_amount:
            return Response({
                'code': 400,
                'msg': '投注金额不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not bet_type_id:
            return Response({
                'code': 400,
                'msg': '投注类型ID不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 计算佣金
        odds_service = OddsService()
        commission = odds_service.calculate_commission(
            Decimal(str(bet_amount)), bet_type_id
        )
        
        return Response({
            'code': 200,
            'msg': '佣金计算成功',
            'data': {
                'bet_amount': float(bet_amount),
                'commission': float(commission),
                'bet_type_id': bet_type_id
            }
        })
    
    except Exception as e:
        logger.error(f"计算佣金失败: {e}")
        return Response({
            'code': 400,
            'msg': '佣金计算失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_bet_summary(request):
    """计算投注摘要"""
    try:
        bet_amount = request.data.get('bet_amount')
        selections = request.data.get('selections', [])
        bet_type_id = request.data.get('bet_type_id')
        
        if not bet_amount:
            return Response({
                'code': 400,
                'msg': '投注金额不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not selections:
            return Response({
                'code': 400,
                'msg': '投注选择不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not bet_type_id:
            return Response({
                'code': 400,
                'msg': '投注类型ID不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 计算投注摘要
        odds_service = OddsService()
        summary = odds_service.calculate_bet_summary(
            Decimal(str(bet_amount)), selections, bet_type_id
        )
        
        # 转换Decimal为float
        for key, value in summary.items():
            if isinstance(value, Decimal):
                summary[key] = float(value)
        
        return Response({
            'code': 200,
            'msg': '投注摘要计算成功',
            'data': summary
        })
    
    except Exception as e:
        logger.error(f"计算投注摘要失败: {e}")
        return Response({
            'code': 400,
            'msg': '投注摘要计算失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_market_odds(request):
    """获取市场赔率"""
    try:
        market_id = request.GET.get('market_id')
        bookmaker_id = request.GET.get('bookmaker_id')
        match_id = request.GET.get('match_id')
        sport_type = request.GET.get('sport_type')
        
        if not all([market_id, bookmaker_id, match_id, sport_type]):
            return Response({
                'code': 400,
                'msg': '参数不完整',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取市场赔率
        odds_service = OddsService()
        odds = odds_service.get_market_odds(market_id, bookmaker_id, match_id, sport_type)
        
        return Response({
            'code': 200,
            'msg': '获取市场赔率成功',
            'data': {
                'market_id': market_id,
                'bookmaker_id': bookmaker_id,
                'match_id': match_id,
                'sport_type': sport_type,
                'odds': odds
            }
        })
    
    except Exception as e:
        logger.error(f"获取市场赔率失败: {e}")
        return Response({
            'code': 400,
            'msg': '获取市场赔率失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_odds_history(request):
    """获取赔率历史"""
    try:
        market_id = request.GET.get('market_id')
        bookmaker_id = request.GET.get('bookmaker_id')
        match_id = request.GET.get('match_id')
        limit = int(request.GET.get('limit', 100))
        
        if not all([market_id, bookmaker_id, match_id]):
            return Response({
                'code': 400,
                'msg': '参数不完整',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取赔率历史
        odds_service = OddsService()
        history = odds_service.get_odds_history(market_id, bookmaker_id, match_id, limit)
        
        history_data = []
        for item in history:
            history_data.append({
                'history_id': str(item.history_id),
                'market_name': item.market.name,
                'bookmaker_name': item.bookmaker.name,
                'match_id': item.match_id,
                'sport_type': item.sport_type,
                'old_odds': item.old_odds,
                'new_odds': item.new_odds,
                'change_reason': item.change_reason,
                'change_time': item.change_time
            })
        
        return Response({
            'code': 200,
            'msg': '获取赔率历史成功',
            'data': history_data
        })
    
    except Exception as e:
        logger.error(f"获取赔率历史失败: {e}")
        return Response({
            'code': 400,
            'msg': '获取赔率历史失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_odds_trend(request):
    """获取赔率趋势"""
    try:
        market_id = request.GET.get('market_id')
        bookmaker_id = request.GET.get('bookmaker_id')
        match_id = request.GET.get('match_id')
        
        if not all([market_id, bookmaker_id, match_id]):
            return Response({
                'code': 400,
                'msg': '参数不完整',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取赔率趋势
        odds_service = OddsService()
        trend = odds_service.get_odds_trend(market_id, bookmaker_id, match_id)
        
        return Response({
            'code': 200,
            'msg': '获取赔率趋势成功',
            'data': {
                'market_id': market_id,
                'bookmaker_id': bookmaker_id,
                'match_id': match_id,
                'trend': trend
            }
        })
    
    except Exception as e:
        logger.error(f"获取赔率趋势失败: {e}")
        return Response({
            'code': 400,
            'msg': '获取赔率趋势失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_live_odds(request):
    """获取实时赔率"""
    try:
        market_id = request.GET.get('market_id')
        bookmaker_id = request.GET.get('bookmaker_id')
        match_id = request.GET.get('match_id')
        sport_type = request.GET.get('sport_type')
        
        if not all([market_id, bookmaker_id, match_id, sport_type]):
            return Response({
                'code': 400,
                'msg': '参数不完整',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取实时赔率
        realtime_service = RealTimeOddsService()
        odds = realtime_service.get_live_odds(market_id, bookmaker_id, match_id, sport_type)
        
        return Response({
            'code': 200,
            'msg': '获取实时赔率成功',
            'data': odds
        })
    
    except Exception as e:
        logger.error(f"获取实时赔率失败: {e}")
        return Response({
            'code': 400,
            'msg': '获取实时赔率失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def validate_odds(request):
    """验证赔率"""
    try:
        odds = request.data.get('odds')
        bet_type_id = request.data.get('bet_type_id')
        
        if not odds:
            return Response({
                'code': 400,
                'msg': '赔率不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 验证赔率
        validator = OddsValidator()
        is_valid, errors = validator.validate_odds(odds, bet_type_id)
        
        if not is_valid:
            return Response({
                'code': 400,
                'msg': '赔率验证失败',
                'data': {
                    'valid': False,
                    'errors': errors
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'code': 200,
            'msg': '赔率验证成功',
            'data': {
                'valid': True,
                'odds': odds
            }
        })
    
    except Exception as e:
        logger.error(f"验证赔率失败: {e}")
        return Response({
            'code': 400,
            'msg': '验证赔率失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def subscribe_odds_updates(request):
    """订阅赔率更新"""
    try:
        user = request.user
        market_id = request.data.get('market_id')
        bookmaker_id = request.data.get('bookmaker_id')
        match_id = request.data.get('match_id')
        
        if not all([market_id, bookmaker_id, match_id]):
            return Response({
                'code': 400,
                'msg': '参数不完整',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 订阅赔率更新
        notification_service = OddsNotificationService()
        result = notification_service.subscribe_odds_updates(
            user.id, market_id, bookmaker_id, match_id
        )
        
        return Response({
            'code': 200,
            'msg': '订阅赔率更新成功',
            'data': {
                'subscribed': result,
                'market_id': market_id,
                'bookmaker_id': bookmaker_id,
                'match_id': match_id
            }
        })
    
    except Exception as e:
        logger.error(f"订阅赔率更新失败: {e}")
        return Response({
            'code': 400,
            'msg': '订阅赔率更新失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def unsubscribe_odds_updates(request):
    """取消订阅赔率更新"""
    try:
        user = request.user
        market_id = request.data.get('market_id')
        bookmaker_id = request.data.get('bookmaker_id')
        match_id = request.data.get('match_id')
        
        if not all([market_id, bookmaker_id, match_id]):
            return Response({
                'code': 400,
                'msg': '参数不完整',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 取消订阅赔率更新
        notification_service = OddsNotificationService()
        result = notification_service.unsubscribe_odds_updates(
            user.id, market_id, bookmaker_id, match_id
        )
        
        return Response({
            'code': 200,
            'msg': '取消订阅赔率更新成功',
            'data': {
                'unsubscribed': result,
                'market_id': market_id,
                'bookmaker_id': bookmaker_id,
                'match_id': match_id
            }
        })
    
    except Exception as e:
        logger.error(f"取消订阅赔率更新失败: {e}")
        return Response({
            'code': 400,
            'msg': '取消订阅赔率更新失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_400_BAD_REQUEST)
