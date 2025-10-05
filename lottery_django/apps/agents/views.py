"""
代理商等级管理API
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import get_user_model
from django.utils import timezone
import logging

from .models import Agent, AgentLevel, Invitation, Commission
from .services import AgentService
from .levels import LevelUpgradeService, LevelBenefitService, LevelAdjustmentService, LevelStatisticsService
from .serializers import AgentSerializer, AgentLevelSerializer, InvitationSerializer, CommissionSerializer

User = get_user_model()
logger = logging.getLogger('lottery_django.agents')


# 代理商等级管理API
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_level_list(request):
    """
    获取代理商等级列表
    """
    try:
        levels = AgentLevel.objects.filter(status='active').order_by('level_order')
        
        level_list = []
        for level in levels:
            level_list.append({
                'level_id': str(level.level_id),
                'name': level.name,
                'level_type': level.level_type,
                'level_order': level.level_order,
                'min_deposit': float(level.min_deposit),
                'min_team_deposit': float(level.min_team_deposit),
                'min_team_count': level.min_team_count,
                'min_monthly_deposit': float(level.min_monthly_deposit),
                'deposit_commission_rate': float(level.deposit_commission_rate),
                'bet_commission_rate': float(level.bet_commission_rate),
                'win_commission_rate': float(level.win_commission_rate),
                'max_withdraw_amount': float(level.max_withdraw_amount),
                'withdraw_fee_rate': float(level.withdraw_fee_rate),
                'daily_withdraw_limit': float(level.daily_withdraw_limit),
                'description': level.description,
                'benefits': level.benefits
            })
        
        return Response({
            'code': 200,
            'msg': '获取成功',
            'data': level_list
        })
        
    except Exception as e:
        logger.error(f"获取代理商等级列表失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_level_detail(request, level_id):
    """
    获取代理商等级详情
    """
    try:
        level = AgentLevel.objects.get(level_id=level_id)
        
        level_data = {
            'level_id': str(level.level_id),
            'name': level.name,
            'level_type': level.level_type,
            'level_order': level.level_order,
            'min_deposit': float(level.min_deposit),
            'min_team_deposit': float(level.min_team_deposit),
            'min_team_count': level.min_team_count,
            'min_monthly_deposit': float(level.min_monthly_deposit),
            'deposit_commission_rate': float(level.deposit_commission_rate),
            'bet_commission_rate': float(level.bet_commission_rate),
            'win_commission_rate': float(level.win_commission_rate),
            'max_withdraw_amount': float(level.max_withdraw_amount),
            'withdraw_fee_rate': float(level.withdraw_fee_rate),
            'daily_withdraw_limit': float(level.daily_withdraw_limit),
            'status': level.status,
            'description': level.description,
            'benefits': level.benefits,
            'create_time': level.create_time.isoformat(),
            'update_time': level.update_time.isoformat()
        }
        
        return Response({
            'code': 200,
            'msg': '获取成功',
            'data': level_data
        })
        
    except AgentLevel.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '等级不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取代理商等级详情失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_upgrade_eligibility(request, agent_id):
    """
    检查代理商升级资格
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        
        upgrade_service = LevelUpgradeService()
        result = upgrade_service.check_upgrade_eligibility(agent)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '检查成功',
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
        logger.error(f"检查升级资格失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upgrade_agent_level(request, agent_id):
    """
    升级代理商等级
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        target_level_id = request.data.get('target_level_id')
        reason = request.data.get('reason', '')
        
        if not target_level_id:
            return Response({
                'code': 400,
                'msg': '目标等级ID不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        target_level = AgentLevel.objects.get(level_id=target_level_id)
        
        upgrade_service = LevelUpgradeService()
        result = upgrade_service.upgrade_agent_level(agent, target_level, request.user, reason)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '升级成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': result.get('conditions')
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except AgentLevel.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '目标等级不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"升级代理商等级失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_agent_benefits(request, agent_id):
    """
    获取代理商权益
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        
        benefit_service = LevelBenefitService()
        result = benefit_service.get_agent_benefits(agent)
        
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
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取代理商权益失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def adjust_agent_level(request, agent_id):
    """
    调整代理商等级
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        target_level_id = request.data.get('target_level_id')
        reason = request.data.get('reason', '')
        adjustment_type = request.data.get('adjustment_type', 'manual')
        
        if not target_level_id:
            return Response({
                'code': 400,
                'msg': '目标等级ID不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        target_level = AgentLevel.objects.get(level_id=target_level_id)
        
        adjustment_service = LevelAdjustmentService()
        result = adjustment_service.adjust_agent_level(agent, target_level, request.user, reason, adjustment_type)
        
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
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except AgentLevel.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '目标等级不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"调整代理商等级失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_level_statistics(request):
    """
    获取等级统计信息
    """
    try:
        statistics_service = LevelStatisticsService()
        result = statistics_service.get_level_statistics()
        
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
        logger.error(f"获取等级统计信息失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_agent_level_progress(request, agent_id):
    """
    获取代理商等级进度
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        
        statistics_service = LevelStatisticsService()
        result = statistics_service.get_agent_level_progress(agent)
        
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
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取代理商等级进度失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# 代理商管理API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_agent(request):
    """
    创建代理商
    """
    try:
        agent_data = request.data
        agent_data['agent_code'] = agent_data.get('agent_code', f"AG{request.user.id:06d}")
        agent_data['invite_code'] = agent_data.get('invite_code', f"INV{request.user.id:06d}")
        
        agent_service = AgentService()
        result = agent_service.create_agent(request.user, agent_data)
        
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
        
    except Exception as e:
        logger.error(f"创建代理商失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_agent_info(request, agent_id):
    """
    获取代理商信息
    """
    try:
        agent_service = AgentService()
        result = agent_service.get_agent_info(agent_id)
        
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
        logger.error(f"获取代理商信息失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_agent_info(request, agent_id):
    """
    更新代理商信息
    """
    try:
        update_data = request.data
        
        agent_service = AgentService()
        result = agent_service.update_agent_info(agent_id, update_data, request.user)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '更新成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"更新代理商信息失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_agent_list(request):
    """
    获取代理商列表
    """
    try:
        filters = {
            'status': request.GET.get('status'),
            'agent_type': request.GET.get('agent_type'),
            'agent_level': request.GET.get('agent_level'),
            'parent_agent': request.GET.get('parent_agent'),
            'search': request.GET.get('search')
        }
        
        # 移除空值
        filters = {k: v for k, v in filters.items() if v is not None}
        
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        
        agent_service = AgentService()
        result = agent_service.get_agent_list(filters, page, page_size)
        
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
        logger.error(f"获取代理商列表失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_agent_statistics(request, agent_id=None):
    """
    获取代理商统计信息
    """
    try:
        agent_service = AgentService()
        result = agent_service.get_agent_statistics(agent_id)
        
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
        logger.error(f"获取代理商统计信息失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def approve_agent(request, agent_id):
    """
    审核通过代理商
    """
    try:
        comment = request.data.get('comment', '')
        
        agent_service = AgentService()
        result = agent_service.approve_agent(agent_id, request.user, comment)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '审核通过成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"审核通过代理商失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reject_agent(request, agent_id):
    """
    审核拒绝代理商
    """
    try:
        comment = request.data.get('comment', '')
        
        agent_service = AgentService()
        result = agent_service.reject_agent(agent_id, request.user, comment)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '审核拒绝成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"审核拒绝代理商失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def suspend_agent(request, agent_id):
    """
    暂停代理商
    """
    try:
        comment = request.data.get('comment', '')
        
        agent_service = AgentService()
        result = agent_service.suspend_agent(agent_id, request.user, comment)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '暂停成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"暂停代理商失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def disable_agent(request, agent_id):
    """
    禁用代理商
    """
    try:
        comment = request.data.get('comment', '')
        
        agent_service = AgentService()
        result = agent_service.disable_agent(agent_id, request.user, comment)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '禁用成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"禁用代理商失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
