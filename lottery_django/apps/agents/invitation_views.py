"""
邀请关系管理API
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import get_user_model
from django.utils import timezone
from decimal import Decimal
import logging

from .models import Agent, Invitation
from .invitations import InvitationService, InvitationType, InvitationCodeGenerator, InvitationStatisticsService
from .rewards import InvitationRewardService, TeamRewardService
from .serializers import InvitationSerializer, InvitationCreateSerializer, InvitationQuerySerializer

User = get_user_model()
logger = logging.getLogger('lottery_django.agents')


# 邀请码管理API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generate_invitation_code(request, agent_id):
    """
    生成邀请码
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        invitation_type = request.data.get('invitation_type', 'agent')
        
        if invitation_type not in ['agent', 'user', 'special']:
            return Response({
                'code': 400,
                'msg': '无效的邀请类型',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        code_generator = InvitationCodeGenerator()
        invitation_code = code_generator.generate_invitation_code(agent, InvitationType(invitation_type))
        
        return Response({
            'code': 200,
            'msg': '生成成功',
            'data': {
                'invitation_code': invitation_code,
                'agent_id': str(agent.agent_id),
                'agent_name': agent.agent_name,
                'invitation_type': invitation_type,
                'generate_time': timezone.now().isoformat()
            }
        })
        
    except Agent.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '代理商不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"生成邀请码失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def validate_invitation_code(request):
    """
    验证邀请码
    """
    try:
        invitation_code = request.data.get('invitation_code')
        
        if not invitation_code:
            return Response({
                'code': 400,
                'msg': '邀请码不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        code_generator = InvitationCodeGenerator()
        result = code_generator.validate_invitation_code(invitation_code)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '验证成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"验证邀请码失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# 邀请关系管理API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_invitation(request, agent_id):
    """
    创建邀请关系
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        invitation_data = request.data
        invitation_type = request.data.get('invitation_type', 'agent')
        
        if invitation_type not in ['agent', 'user', 'special']:
            return Response({
                'code': 400,
                'msg': '无效的邀请类型',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        invitation_service = InvitationService()
        result = invitation_service.create_invitation(agent, invitation_data, InvitationType(invitation_type))
        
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
        logger.error(f"创建邀请关系失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def accept_invitation(request):
    """
    接受邀请
    """
    try:
        invitation_code = request.data.get('invitation_code')
        invitee_data = request.data.get('invitee_data', {})
        
        if not invitation_code:
            return Response({
                'code': 400,
                'msg': '邀请码不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取当前用户
        user = request.user if request.user.is_authenticated else None
        if not user:
            return Response({
                'code': 401,
                'msg': '用户未登录',
                'data': None
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        invitation_service = InvitationService()
        result = invitation_service.accept_invitation(invitation_code, user, invitee_data)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '接受成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"接受邀请失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_invitation_info(request, invitation_code):
    """
    获取邀请信息
    """
    try:
        invitation_service = InvitationService()
        result = invitation_service.get_invitation_info(invitation_code)
        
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
        logger.error(f"获取邀请信息失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_agent_invitations(request, agent_id):
    """
    获取代理商邀请列表
    """
    try:
        status = request.GET.get('status')
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        
        invitation_service = InvitationService()
        result = invitation_service.get_agent_invitations(agent_id, status, page, page_size)
        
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
        logger.error(f"获取代理商邀请列表失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_invitation(request, invitation_id):
    """
    取消邀请
    """
    try:
        reason = request.data.get('reason', '')
        
        invitation_service = InvitationService()
        result = invitation_service.cancel_invitation(invitation_id, request.user, reason)
        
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
        logger.error(f"取消邀请失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# 邀请统计API
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_invitation_statistics(request):
    """
    获取邀请统计信息
    """
    try:
        agent_id = request.GET.get('agent_id')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        from datetime import datetime
        start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00')) if start_date else None
        end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00')) if end_date else None
        
        statistics_service = InvitationStatisticsService()
        result = statistics_service.get_invitation_statistics(agent_id, start_date, end_date)
        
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
        logger.error(f"获取邀请统计信息失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_agent_invitation_summary(request, agent_id):
    """
    获取代理商邀请汇总
    """
    try:
        statistics_service = InvitationStatisticsService()
        result = statistics_service.get_agent_invitation_summary(agent_id)
        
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
        logger.error(f"获取代理商邀请汇总失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# 邀请奖励API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_invitation_reward(request, agent_id):
    """
    计算邀请奖励
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        invitation_data = request.data
        
        reward_service = InvitationRewardService()
        result = reward_service.calculate_invitation_reward(agent, invitation_data)
        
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
        logger.error(f"计算邀请奖励失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def give_invitation_reward(request, invitation_id):
    """
    发放邀请奖励
    """
    try:
        invitation = Invitation.objects.get(invitation_id=invitation_id)
        
        reward_service = InvitationRewardService()
        result = reward_service.give_invitation_reward(invitation)
        
        if result['success']:
            return Response({
                'code': 200,
                'msg': '发放成功',
                'data': result['data']
            })
        else:
            return Response({
                'code': 400,
                'msg': result['error_message'],
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
    except Invitation.DoesNotExist:
        return Response({
            'code': 404,
            'msg': '邀请记录不存在',
            'data': None
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"发放邀请奖励失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_reward_statistics(request):
    """
    获取奖励统计信息
    """
    try:
        agent_id = request.GET.get('agent_id')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        from datetime import datetime
        start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00')) if start_date else None
        end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00')) if end_date else None
        
        reward_service = InvitationRewardService()
        result = reward_service.get_reward_statistics(agent_id, start_date, end_date)
        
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
        logger.error(f"获取奖励统计信息失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# 团队奖励API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_team_performance_reward(request, agent_id):
    """
    计算团队业绩奖励
    """
    try:
        agent = Agent.objects.get(agent_id=agent_id)
        performance_data = request.data
        
        team_reward_service = TeamRewardService()
        result = team_reward_service.calculate_team_performance_reward(agent, performance_data)
        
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
        logger.error(f"计算团队业绩奖励失败: {e}")
        return Response({
            'code': 500,
            'msg': '系统错误',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
