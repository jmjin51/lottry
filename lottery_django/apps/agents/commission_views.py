"""
佣金管理API
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import get_user_model
from django.utils import timezone
from decimal import Decimal
import logging

from .models import Agent, Commission
from .commission import CommissionCalculator, CommissionType, CommissionAdjustmentCalculator
from .settlement import CommissionSettlementService, CommissionAdjustmentService, SettlementType
from .serializers import CommissionSerializer, CommissionCreateSerializer, CommissionQuerySerializer

User = get_user_model()
logger = logging.getLogger('lottery_django.agents')


# 佣金计算API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_deposit_commission(request, agent_id):
    """
    计算充值佣金
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        deposit_amount = Decimal(str(request.data.get('deposit_amount', 0)))
        related_id = request.data.get('related_id')
        
        if deposit_amount <= 0:
            return Response({
                'code': 400,
                'msg': '充值金额必须大于0',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        calculator = CommissionCalculator()
        result = calculator.calculate_deposit_commission(agent, deposit_amount, related_id)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '计算成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"计算充值佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_bet_commission(request, agent_id):
    """
    计算投注佣金
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        bet_amount = Decimal(str(request.data.get('bet_amount', 0)))
        related_id = request.data.get('related_id')
        
        if bet_amount <= 0:
            return Response({
                'code': 400,
                'msg': '投注金额必须大于0',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        calculator = CommissionCalculator()
        result = calculator.calculate_bet_commission(agent, bet_amount, related_id)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '计算成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"计算投注佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_win_commission(request, agent_id):
    """
    计算中奖佣金
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        win_amount = Decimal(str(request.data.get('win_amount', 0)))
        related_id = request.data.get('related_id')
        
        if win_amount <= 0:
            return Response({
                'code': 400,
                'msg': '中奖金额必须大于0',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        calculator = CommissionCalculator()
        result = calculator.calculate_win_commission(agent, win_amount, related_id)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '计算成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"计算中奖佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_team_commission(request, agent_id):
    """
    计算团队佣金
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        team_amount = Decimal(str(request.data.get('team_amount', 0)))
        commission_type = request.data.get('commission_type')
        related_id = request.data.get('related_id')
        
        if team_amount <= 0:
            return Response({
                'code': 400,
                'msg': '团队金额必须大于0',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if commission_type not in ['team_deposit', 'team_bet', 'team_win']:
            return Response({
                'code': 400,
                'msg': '无效的佣金类型',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        calculator = CommissionCalculator()
        result = calculator.calculate_team_commission(
            agent, team_amount, CommissionType(commission_type), related_id
        )
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '计算成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"计算团队佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_invitation_commission(request, agent_id):
    """
    计算邀请佣金
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        invitation_amount = Decimal(str(request.data.get('invitation_amount', 0)))
        related_id = request.data.get('related_id')
        
        if invitation_amount <= 0:
            return Response({
                'code': 400,
                'msg': '邀请金额必须大于0',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        calculator = CommissionCalculator()
        result = calculator.calculate_invitation_commission(agent, invitation_amount, related_id)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '计算成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"计算邀请佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_special_commission(request, agent_id):
    """
    计算特殊佣金
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        special_amount = Decimal(str(request.data.get('special_amount', 0)))
        related_id = request.data.get('related_id')
        related_type = request.data.get('related_type')
        
        if special_amount <= 0:
            return Response({
                'code': 400,
                'msg': '特殊金额必须大于0',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        calculator = CommissionCalculator()
        result = calculator.calculate_special_commission(agent, special_amount, related_id, related_type)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '计算成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"计算特殊佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_batch_commission(request, agent_id):
    """
    批量计算佣金
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        commission_data = request.data.get('commission_data', [])
        
        if not commission_data:
            return Response({
                'code': 400,
                'msg': '佣金数据不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        calculator = CommissionCalculator()
        result = calculator.calculate_batch_commission(agent, commission_data)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '计算成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"批量计算佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# 佣金结算API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_commission_record(request, agent_id):
    """
    创建佣金记录
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        commission_data = request.data
        
        settlement_service = CommissionSettlementService()
        result = settlement_service.create_commission_record(agent, commission_data)
        
        if result['success']:
            return Response({
                'code': 201,
                'msg': '创建成功',
                'data': result['data']
            }, status=status.HTTP_201_CREATED)
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"创建佣金记录失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def settle_commission(request, commission_id):
    """
    结算佣金
    """
    try:
        remark = request.data.get('remark', '')
        
        settlement_service = CommissionSettlementService()
        result = settlement_service.settle_commission(commission_id, request.user, remark)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '结算成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"结算佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def batch_settle_commissions(request):
    """
    批量结算佣金
    """
    try:
        commission_ids = request.data.get('commission_ids', [])
        remark = request.data.get('remark', '')
        
        if not commission_ids:
            return Response({
                'code': 400,
                'msg': '佣金ID列表不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        settlement_service = CommissionSettlementService()
        result = settlement_service.batch_settle_commissions(commission_ids, request.user, remark)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '批量结算成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"批量结算佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def auto_settle_commissions(request):
    """
    自动结算佣金
    """
    try:
        settlement_type = request.data.get('settlement_type')
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        
        if not settlement_type or not start_date or not end_date:
            return Response({
                'code': 400,
                'msg': '结算类型、开始日期、结束日期不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        from datetime import datetime
        start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        settlement_service = CommissionSettlementService()
        result = settlement_service.auto_settle_commissions(
            SettlementType(settlement_type), start_date, end_date
        )
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '自动结算成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"自动结算佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# 佣金查询API
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_commission_list(request):
    """
    获取佣金列表
    """
    try:
        agent_id = request.GET.get('agent_id')
        commission_type = request.GET.get('commission_type')
        status = request.GET.get('status')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        
        queryset = Commission.objects.select_related('agent', 'related_user')
        
        if agent_id:
            queryset = queryset.filter(agent_id=agent_id)
        if commission_type:
            queryset = queryset.filter(commission_type=commission_type)
        if status:
            queryset = queryset.filter(status=status)
        if start_date:
            queryset = queryset.filter(create_time__gte=start_date)
        if end_date:
            queryset = queryset.filter(create_time__lte=end_date)
        
        total_count = queryset.count()
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        commissions = queryset.order_by('-create_time')[start_index:end_index]
        
        commission_list = []
        for commission in commissions:
            commission_list.append({
                'commission_id': str(commission.commission_id),
                'agent_id': str(commission.agent.agent_id),
                'agent_name': commission.agent.agent_name,
                'agent_code': commission.agent.agent_code,
                'commission_type': commission.commission_type,
                'amount': float(commission.amount),
                'rate': float(commission.rate),
                'base_amount': float(commission.base_amount),
                'status': commission.status,
                'related_id': commission.related_id,
                'related_type': commission.related_type,
                'related_user': commission.related_user.username if commission.related_user else None,
                'remark': commission.remark,
                'settle_time': commission.settle_time.isoformat() if commission.settle_time else None,
                'settle_remark': commission.settle_remark,
                'create_time': commission.create_time.isoformat(),
                'update_time': commission.update_time.isoformat()
            })
        
        return Response({
            'code': 200,
            'msg': '获取成功',
            'data': {
                'commissions': commission_list,
                'total_count': total_count,
                'page': page,
                'page_size': page_size,
                'total_pages': (total_count + page_size - 1) // page_size
            }
        })
        
    except Exception as e:
        logger.error(f"获取佣金列表失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_commission_detail(request, commission_id):
    """
    获取佣金详情
    """
    try:
        commission = Commission.objects.select_related('agent', 'related_user').get(commission_id=commission_id)
        
        commission_data = {
            'commission_id': str(commission.commission_id),
            'agent_id': str(commission.agent.agent_id),
            'agent_name': commission.agent.agent_name,
            'agent_code': commission.agent.agent_code,
            'commission_type': commission.commission_type,
            'amount': float(commission.amount),
            'rate': float(commission.rate),
            'base_amount': float(commission.base_amount),
            'status': commission.status,
            'related_id': commission.related_id,
            'related_type': commission.related_type,
            'related_user': {
                'id': commission.related_user.id,
                'username': commission.related_user.username
            } if commission.related_user else None,
            'remark': commission.remark,
            'settle_time': commission.settle_time.isoformat() if commission.settle_time else None,
            'settle_remark': commission.settle_remark,
            'create_time': commission.create_time.isoformat(),
            'update_time': commission.update_time.isoformat()
        }
        
        return Response({
            'code': 200,
            'msg': '获取成功',
            'data': commission_data
        })
        
    except Commission.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '佣金记录不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取佣金详情失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_commission_statistics(request):
    """
    获取佣金统计信息
    """
    try:
        agent_id = request.GET.get('agent_id')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('start_date')
        
        from datetime import datetime
        start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00')) if start_date else None
        end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00')) if end_date else None
        
        settlement_service = CommissionSettlementService()
        result = settlement_service.get_settlement_statistics(agent_id, start_date, end_date)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '获取成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"获取佣金统计信息失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_agent_commission_summary(request, agent_id):
    """
    获取代理商佣金汇总
    """
    try:
        settlement_service = CommissionSettlementService()
        result = settlement_service.get_agent_commission_summary(agent_id)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '获取成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"获取代理商佣金汇总失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# 佣金调整API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def adjust_commission(request, commission_id):
    """
    调整佣金
    """
    try:
        adjustment_data = request.data
        reason = request.data.get('reason', '')
        
        adjustment_service = CommissionAdjustmentService()
        result = adjustment_service.adjust_commission(commission_id, adjustment_data, request.user, reason)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '调整成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"调整佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_commission(request, commission_id):
    """
    取消佣金
    """
    try:
        reason = request.data.get('reason', '')
        
        adjustment_service = CommissionAdjustmentService()
        result = adjustment_service.cancel_commission(commission_id, request.user, reason)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '取消成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"取消佣金失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
