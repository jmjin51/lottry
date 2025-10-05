"""
投注验证API视图
"""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from django.utils import timezone
from decimal import Decimal
from .models import BetType, BetLimit, BettingMethod, BettingMethodSetting, BettingMethodCommission
from .validators import BetValidator, EnhancedBetValidator, BetValidationMiddleware
from .rules import BetValidationService
from .serializers import (
    BettingMethodSerializer, BettingMethodSettingSerializer, 
    BettingMethodCommissionSerializer, BettingMethodStatsSerializer,
    CommissionRateSettingSerializer, CommissionCalculationSerializer
)
from .services import BettingMethodService, FollowOrderService
from apps.users.models import User
from apps.sports.models import FootballMatch, BasketballMatch
import logging

logger = logging.getLogger('lottery_django.betting')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def validate_bet(request):
    """验证投注"""
    try:
        user = request.user
        bet_data = request.data
        
        # 使用增强的验证器
        validator = EnhancedBetValidator(user, bet_data)
        validator.validate()
        
        return Response({
            'code': 200,
            'msg': '投注验证成功',
            'data': {
                'valid': True,
                'bet_amount': bet_data.get('bet_amount'),
                'total_odds': bet_data.get('total_odds'),
                'potential_win': bet_data.get('potential_win')
            }
        })
    
    except Exception as e:
        logger.error(f"投注验证失败: {e}")
        return Response({
            'code': 400,
            'msg': '投注验证失败',
            'data': {
                'valid': False,
                'errors': str(e) if isinstance(e, str) else e.messages if hasattr(e, 'messages') else [str(e)]
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def validate_bet_selection(request):
    """验证投注选择"""
    try:
        user = request.user
        selection_data = request.data
        
        # 使用验证服务
        validation_service = BetValidationService()
        errors = validation_service.validate_bet_selection(user, selection_data)
        
        if errors:
            return Response({
                'code': 400,
                'msg': '投注选择验证失败',
                'data': {
                    'valid': False,
                    'errors': errors
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'code': 200,
            'msg': '投注选择验证成功',
            'data': {
                'valid': True,
                'selection': selection_data
            }
        })
    
    except Exception as e:
        logger.error(f"投注选择验证失败: {e}")
        return Response({
            'code': 400,
            'msg': '投注选择验证失败',
            'data': {
                'valid': False,
                'errors': [str(e)]
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def validate_bet_type(request, bet_type_id):
    """验证投注类型"""
    try:
        # 使用验证服务
        validation_service = BetValidationService()
        errors = validation_service.validate_bet_type(bet_type_id)
        
        if errors:
            return Response({
                'code': 400,
                'msg': '投注类型验证失败',
                'data': {
                    'valid': False,
                    'errors': errors
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取投注类型详情
        bet_type = BetType.objects.get(bet_type_id=bet_type_id)
        
        return Response({
            'code': 200,
            'msg': '投注类型验证成功',
            'data': {
                'valid': True,
                'bet_type': {
                    'bet_type_id': bet_type.bet_type_id,
                    'name': bet_type.name,
                    'name_en': bet_type.name_en,
                    'bet_type': bet_type.bet_type,
                    'sport_type': bet_type.sport_type,
                    'min_bet_amount': float(bet_type.min_bet_amount),
                    'max_bet_amount': float(bet_type.max_bet_amount),
                    'min_odds': float(bet_type.min_odds),
                    'max_odds': float(bet_type.max_odds),
                    'min_selections': bet_type.min_selections,
                    'max_selections': bet_type.max_selections,
                    'commission_rate': float(bet_type.commission_rate)
                }
            }
        })
    
    except BetType.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '投注类型不存在',
            'data': {
                'valid': False,
                'errors': ['投注类型不存在']
            }
        }, status=status.HTTP_404_NOT_FOUND)
    
    except Exception as e:
        logger.error(f"投注类型验证失败: {e}")
        return Response({
            'code': 400,
            'msg': '投注类型验证失败',
            'data': {
                'valid': False,
                'errors': [str(e)]
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_bet_limits(request):
    """获取用户投注限制"""
    try:
        user = request.user
        bet_type_id = request.GET.get('bet_type_id')
        
        queryset = BetLimit.objects.filter(user=user)
        
        if bet_type_id:
            queryset = queryset.filter(bet_type__bet_type_id=bet_type_id)
        
        limits = []
        for limit in queryset:
            limits.append({
                'limit_id': limit.limit_id,
                'bet_type': limit.bet_type.name,
                'limit_type': limit.limit_type,
                'max_amount': float(limit.max_amount),
                'used_amount': float(limit.used_amount),
                'remaining_amount': float(limit.remaining_amount),
                'period_start': limit.period_start,
                'period_end': limit.period_end,
                'is_exceeded': limit.is_exceeded()
            })
        
        return Response({
            'code': 200,
            'msg': '获取投注限制成功',
            'data': limits
        })
    
    except Exception as e:
        logger.error(f"获取投注限制失败: {e}")
        return Response({
            'code': 400,
            'msg': '获取投注限制失败',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_user_balance(request):
    """检查用户余额"""
    try:
        user = request.user
        
        return Response({
            'code': 200,
            'msg': '检查用户余额成功',
            'data': {
                'user_id': user.id,
                'username': user.username,
                'balance': float(user.money),
                'is_active': user.is_active,
                'is_locked': user.is_locked(),
                'status': user.status
            }
        })
    
    except Exception as e:
        logger.error(f"检查用户余额失败: {e}")
        return Response({
            'code': 400,
            'msg': '检查用户余额失败',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_bet_types(request):
    """获取可用的投注类型"""
    try:
        sport_type = request.GET.get('sport_type')
        
        queryset = BetType.objects.filter(is_active=True)
        
        if sport_type:
            queryset = queryset.filter(sport_type=sport_type)
        
        bet_types = []
        for bet_type in queryset:
            bet_types.append({
                'bet_type_id': bet_type.bet_type_id,
                'name': bet_type.name,
                'name_en': bet_type.name_en,
                'bet_type': bet_type.bet_type,
                'sport_type': bet_type.sport_type,
                'description': bet_type.description,
                'min_bet_amount': float(bet_type.min_bet_amount),
                'max_bet_amount': float(bet_type.max_bet_amount),
                'min_odds': float(bet_type.min_odds),
                'max_odds': float(bet_type.max_odds),
                'min_selections': bet_type.min_selections,
                'max_selections': bet_type.max_selections,
                'commission_rate': float(bet_type.commission_rate),
                'sort_order': bet_type.sort_order
            })
        
        return Response({
            'code': 200,
            'msg': '获取投注类型成功',
            'data': bet_types
        })
    
    except Exception as e:
        logger.error(f"获取投注类型失败: {e}")
        return Response({
            'code': 400,
            'msg': '获取投注类型失败',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_bet_rules(request):
    """获取投注规则"""
    try:
        bet_type_id = request.GET.get('bet_type_id')
        sport_type = request.GET.get('sport_type')
        
        queryset = BetRule.objects.filter(is_active=True)
        
        if bet_type_id:
            queryset = queryset.filter(bet_type__bet_type_id=bet_type_id)
        
        if sport_type:
            queryset = queryset.filter(sport_type=sport_type)
        
        rules = []
        for rule in queryset:
            rules.append({
                'rule_id': rule.rule_id,
                'name': rule.name,
                'rule_type': rule.rule_type,
                'bet_type': rule.bet_type.name,
                'sport_type': rule.sport_type,
                'condition': rule.condition,
                'action': rule.action,
                'priority': rule.priority,
                'description': rule.description
            })
        
        return Response({
            'code': 200,
            'msg': '获取投注规则成功',
            'data': rules
        })
    
    except Exception as e:
        logger.error(f"获取投注规则失败: {e}")
        return Response({
            'code': 400,
            'msg': '获取投注规则失败',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def validate_match_status(request):
    """验证比赛状态"""
    try:
        match_id = request.data.get('match_id')
        sport_type = request.data.get('sport_type')
        
        if not match_id or not sport_type:
            return Response({
                'code': 400,
                'msg': '比赛ID和运动类型不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            if sport_type == 'football':
                match = FootballMatch.objects.get(match_id=match_id)
            elif sport_type == 'basketball':
                match = BasketballMatch.objects.get(match_id=match_id)
            else:
                return Response({
                    'code': 400,
                    'msg': '不支持的运动类型',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 检查比赛状态
            errors = []
            
            if match.betting_status != 'open':
                errors.append(f"比赛{match_id}投注已关闭")
            
            if match.is_finished:
                errors.append(f"比赛{match_id}已结束")
            
            if match.start_time <= timezone.now():
                errors.append(f"比赛{match_id}已开始")
            
            if errors:
                return Response({
                    'code': 400,
                    'msg': '比赛状态验证失败',
                    'data': {
                        'valid': False,
                        'errors': errors
                    }
                }, status=status.HTTP_400_BAD_REQUEST)
            
            return Response({
                'code': 200,
                'msg': '比赛状态验证成功',
                'data': {
                    'valid': True,
                    'match': {
                        'match_id': match.match_id,
                        'betting_status': match.betting_status,
                        'is_finished': match.is_finished,
                        'is_live': match.is_live,
                        'start_time': match.start_time
                    }
                }
            })
        
        except (FootballMatch.DoesNotExist, BasketballMatch.DoesNotExist):
            return Response({
                'code': 404,
                'msg': '比赛不存在',
                'data': {
                    'valid': False,
                    'errors': ['比赛不存在']
                }
            }, status=status.HTTP_404_NOT_FOUND)
    
    except Exception as e:
        logger.error(f"比赛状态验证失败: {e}")
        return Response({
            'code': 400,
            'msg': '比赛状态验证失败',
            'data': {
                'valid': False,
                'errors': [str(e)]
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
        
        errors = []
        
        # 基础赔率验证
        if odds <= 1.0:
            errors.append("赔率必须大于1.0")
        
        if odds > 1000.0:
            errors.append("赔率不能超过1000.0")
        
        # 投注类型赔率限制验证
        if bet_type_id:
            try:
                bet_type = BetType.objects.get(bet_type_id=bet_type_id)
                
                if odds < float(bet_type.min_odds):
                    errors.append(f"赔率不能低于{bet_type.min_odds}")
                
                if odds > float(bet_type.max_odds):
                    errors.append(f"赔率不能高于{bet_type.max_odds}")
            
            except BetType.DoesNotExist:
                errors.append("投注类型不存在")
        
        if errors:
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
        logger.error(f"赔率验证失败: {e}")
        return Response({
            'code': 400,
            'msg': '赔率验证失败',
            'data': {
                'valid': False,
                'errors': [str(e)]
            }
        }, status=status.HTTP_400_BAD_REQUEST)


@method_decorator(login_required, name='dispatch')
class BettingMethodViewSet(ModelViewSet):
    """投注方式管理API"""
    
    queryset = BettingMethod.objects.all()
    serializer_class = BettingMethodSerializer
    permission_classes = [AllowAny]  # 使用Django的login_required装饰器
    
    def get_queryset(self):
        """获取查询集"""
        queryset = BettingMethod.objects.all()
        
        # 过滤参数
        method_type = self.request.query_params.get('method_type')
        is_active = self.request.query_params.get('is_active')
        
        if method_type:
            queryset = queryset.filter(method_type=method_type)
        
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset.order_by('sort_order', 'name')
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """获取投注方式统计信息"""
        try:
            service = BettingMethodService()
            betting_method_id = request.query_params.get('betting_method_id')
            
            result = service.get_betting_method_stats(betting_method_id)
            
            if result['success']:
                serializer = BettingMethodStatsSerializer(result['data'], many=True)
                return Response({
                    'code': 200,
                    'msg': '统计信息获取成功',
                    'data': serializer.data
                })
            else:
                return Response({
                    'code': 400,
                    'msg': result['message'],
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return Response({
                'code': 500,
                'msg': '服务器内部错误',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['post'])
    def set_commission_rate(self, request, pk=None):
        """设置佣金比例"""
        try:
            betting_method = self.get_object()
            serializer = CommissionRateSettingSerializer(data=request.data)
            
            if serializer.is_valid():
                service = BettingMethodService()
                result = service.set_commission_rate(
                    betting_method.method_id,
                    serializer.validated_data['commission_rate'],
                    serializer.validated_data.get('user_id')
                )
                
                if result['success']:
                    return Response({
                        'code': 200,
                        'msg': '佣金比例设置成功',
                        'data': {
                            'betting_method_id': str(betting_method.method_id),
                            'commission_rate': float(serializer.validated_data['commission_rate']),
                            'setting_id': str(result['data'].setting_id)
                        }
                    })
                else:
                    return Response({
                        'code': 400,
                        'msg': result['message'],
                        'data': None
                    }, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response({
                    'code': 400,
                    'msg': '数据验证失败',
                    'data': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"设置佣金比例失败: {e}")
            return Response({
                'code': 500,
                'msg': '服务器内部错误',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['post'])
    def calculate_commission(self, request):
        """计算佣金"""
        try:
            serializer = CommissionCalculationSerializer(data=request.data)
            
            if serializer.is_valid():
                service = BettingMethodService()
                result = service.calculate_commission_from_winning(
                    serializer.validated_data['winning_amount'],
                    serializer.validated_data['betting_method_id'],
                    serializer.validated_data['user_id'],
                    serializer.validated_data.get('related_id'),
                    serializer.validated_data.get('related_type')
                )
                
                if result['success']:
                    return Response({
                        'code': 200,
                        'msg': '佣金计算成功',
                        'data': result['data']
                    })
                else:
                    return Response({
                        'code': 400,
                        'msg': result['message'],
                        'data': None
                    }, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response({
                    'code': 400,
                    'msg': '数据验证失败',
                    'data': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"计算佣金失败: {e}")
            return Response({
                'code': 500,
                'msg': '服务器内部错误',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@method_decorator(login_required, name='dispatch')
class BettingMethodSettingViewSet(ModelViewSet):
    """投注方式配置管理API"""
    
    queryset = BettingMethodSetting.objects.all()
    serializer_class = BettingMethodSettingSerializer
    permission_classes = [AllowAny]  # 使用Django的login_required装饰器
    
    def get_queryset(self):
        """获取查询集"""
        queryset = BettingMethodSetting.objects.all()
        
        # 过滤参数
        betting_method_id = self.request.query_params.get('betting_method_id')
        setting_type = self.request.query_params.get('setting_type')
        is_active = self.request.query_params.get('is_active')
        
        if betting_method_id:
            queryset = queryset.filter(betting_method__method_id=betting_method_id)
        
        if setting_type:
            queryset = queryset.filter(setting_type=setting_type)
        
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset.order_by('betting_method', 'setting_type', 'setting_key')


@method_decorator(login_required, name='dispatch')
class BettingMethodCommissionViewSet(ModelViewSet):
    """投注方式佣金管理API"""
    
    queryset = BettingMethodCommission.objects.all()
    serializer_class = BettingMethodCommissionSerializer
    permission_classes = [AllowAny]  # 使用Django的login_required装饰器
    
    def get_queryset(self):
        """获取查询集"""
        queryset = BettingMethodCommission.objects.all()
        
        # 过滤参数
        betting_method_id = self.request.query_params.get('betting_method_id')
        user_id = self.request.query_params.get('user_id')
        commission_type = self.request.query_params.get('commission_type')
        status_filter = self.request.query_params.get('status')
        
        if betting_method_id:
            queryset = queryset.filter(betting_method__method_id=betting_method_id)
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        
        if commission_type:
            queryset = queryset.filter(commission_type=commission_type)
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset.order_by('-create_time')


@api_view(['POST'])
@permission_classes([AllowAny])
@login_required
def create_follow_order_with_commission(request):
    """创建带佣金的跟单"""
    try:
        service = FollowOrderService()
        
        follow_data = request.data.copy()
        follow_data['commission_rate'] = follow_data.get('commission_rate', '0.05')
        
        result = service.create_follow_order_with_commission(
            follower_id=request.user.id,
            target_user_id=follow_data['target_user_id'],
            follow_data=follow_data
        )
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '跟单创建成功',
                'data': {
                    'follow_id': str(result['data'].follow_id),
                    'commission_rate': float(result['data'].commission_rate),
                    'follower': result['data'].follower.username,
                    'target_user': result['data'].target_user.username
                }
            })
        else:
            return Response({
                'code': 400,
                'msg': result['message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"创建跟单失败: {e}")
        return Response({
            'code': 500,
            'msg': '服务器内部错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
@login_required
def calculate_follow_commission(request):
    """计算跟单佣金"""
    try:
        service = FollowOrderService()
        
        follow_order_id = request.data.get('follow_order_id')
        winning_amount = request.data.get('winning_amount')
        
        if not follow_order_id or not winning_amount:
            return Response({
                'code': 400,
                'msg': '缺少必要参数',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        result = service.calculate_follow_commission(follow_order_id, winning_amount)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '跟单佣金计算成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"计算跟单佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '服务器内部错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
