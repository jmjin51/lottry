"""
合买系统API接口
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db.models import Q
from .models import GroupBuying, GroupBuyingMember, GroupBuyingOrder, GroupBuyingStatistics
from .services import GroupBuyingService, GroupBuyingOrderService
from .serializers import (
    GroupBuyingSerializer, GroupBuyingCreateSerializer, GroupBuyingDetailSerializer,
    GroupBuyingMemberSerializer, GroupBuyingJoinSerializer, GroupBuyingOrderSerializer,
    GroupBuyingStatisticsSerializer, GroupBuyingListSerializer
)
import logging

logger = logging.getLogger('lottery_django.group_buying')


@api_view(['GET'])
@permission_classes([AllowAny])
def group_buying_list(request):
    """获取合买列表"""
    try:
        # 获取参数
        lottery_type = request.GET.get('lottery_type')
        status_filter = request.GET.get('status', 'recruiting')
        limit = int(request.GET.get('limit', 20))
        offset = int(request.GET.get('offset', 0))
        
        # 获取合买列表
        if request.user.is_authenticated:
            # 已登录用户可以看到所有公开合买
            queryset = GroupBuying.objects.filter(is_public=True)
        else:
            # 未登录用户只能看到招募中的公开合买
            queryset = GroupBuying.objects.filter(is_public=True, status='recruiting')
        
        # 应用过滤器
        if lottery_type:
            queryset = queryset.filter(lottery_type=lottery_type)
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # 分页
        group_buyings = queryset.order_by('-created_at')[offset:offset + limit]
        
        # 序列化数据
        serializer = GroupBuyingListSerializer(group_buyings, many=True, context={'request': request})
        
        return Response({
            'code': 200,
            'message': '合买列表获取成功',
            'data': {
                'group_buyings': serializer.data,
                'total': queryset.count(),
                'limit': limit,
                'offset': offset
            }
        })
        
    except Exception as e:
        logger.error(f"获取合买列表失败: {e}")
        return Response({
            'code': 500,
            'message': '获取合买列表失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([AllowAny])
def group_buying_detail(request, group_buying_id):
    """获取合买详情"""
    try:
        group_buying = get_object_or_404(GroupBuying, id=group_buying_id)
        
        # 检查权限
        if not group_buying.is_public and not request.user.is_authenticated:
            return Response({
                'code': 403,
                'message': '无权查看此合买',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 序列化数据
        serializer = GroupBuyingDetailSerializer(group_buying, context={'request': request})
        
        return Response({
            'code': 200,
            'message': '合买详情获取成功',
            'data': serializer.data
        })
        
    except Exception as e:
        logger.error(f"获取合买详情失败: {e}")
        return Response({
            'code': 500,
            'message': '获取合买详情失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def group_buying_create(request):
    """创建合买"""
    try:
        serializer = GroupBuyingCreateSerializer(data=request.data)
        if serializer.is_valid():
            # 创建合买
            group_buying, error = GroupBuyingService.create_group_buying(
                request.user, serializer.validated_data
            )
            
            if group_buying:
                # 序列化返回数据
                response_serializer = GroupBuyingSerializer(group_buying, context={'request': request})
                return Response({
                    'code': 200,
                    'message': '合买创建成功',
                    'data': response_serializer.data
                })
            else:
                return Response({
                    'code': 400,
                    'message': error,
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response({
                'code': 400,
                'message': '数据验证失败',
                'data': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"创建合买失败: {e}")
        return Response({
            'code': 500,
            'message': '创建合买失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def group_buying_join(request, group_buying_id):
    """参与合买"""
    try:
        serializer = GroupBuyingJoinSerializer(data=request.data)
        if serializer.is_valid():
            amount = serializer.validated_data['amount']
            
            # 参与合买
            member, error = GroupBuyingService.join_group_buying(
                request.user, group_buying_id, amount
            )
            
            if member:
                # 创建订单
                order, order_error = GroupBuyingOrderService.create_order(member)
                
                if order:
                    # 序列化返回数据
                    member_serializer = GroupBuyingMemberSerializer(member)
                    order_serializer = GroupBuyingOrderSerializer(order)
                    
                    return Response({
                        'code': 200,
                        'message': '参与合买成功',
                        'data': {
                            'member': member_serializer.data,
                            'order': order_serializer.data
                        }
                    })
                else:
                    return Response({
                        'code': 400,
                        'message': order_error,
                        'data': None
                    }, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response({
                    'code': 400,
                    'message': error,
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response({
                'code': 400,
                'message': '数据验证失败',
                'data': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"参与合买失败: {e}")
        return Response({
            'code': 500,
            'message': '参与合买失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def group_buying_cancel(request, group_buying_id):
    """取消合买"""
    try:
        success, error = GroupBuyingService.cancel_group_buying(request.user, group_buying_id)
        
        if success:
            return Response({
                'code': 200,
                'message': '合买取消成功',
                'data': None
            })
        else:
            return Response({
                'code': 400,
                'message': error,
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"取消合买失败: {e}")
        return Response({
            'code': 500,
            'message': '取消合买失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def group_buying_leave(request, group_buying_id):
    """退出合买"""
    try:
        success, error = GroupBuyingService.leave_group_buying(request.user, group_buying_id)
        
        if success:
            return Response({
                'code': 200,
                'message': '退出合买成功',
                'data': None
            })
        else:
            return Response({
                'code': 400,
                'message': error,
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"退出合买失败: {e}")
        return Response({
            'code': 500,
            'message': '退出合买失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_group_buyings(request):
    """获取用户发起的合买"""
    try:
        # 获取参数
        status_filter = request.GET.get('status')
        limit = int(request.GET.get('limit', 20))
        offset = int(request.GET.get('offset', 0))
        
        # 获取合买列表
        group_buyings = GroupBuyingService.get_user_group_buyings(
            request.user, status_filter, limit, offset
        )
        
        # 序列化数据
        serializer = GroupBuyingSerializer(group_buyings, many=True, context={'request': request})
        
        return Response({
            'code': 200,
            'message': '用户合买列表获取成功',
            'data': {
                'group_buyings': serializer.data,
                'limit': limit,
                'offset': offset
            }
        })
        
    except Exception as e:
        logger.error(f"获取用户合买列表失败: {e}")
        return Response({
            'code': 500,
            'message': '获取用户合买列表失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_participations(request):
    """获取用户参与的合买"""
    try:
        # 获取参数
        status_filter = request.GET.get('status')
        limit = int(request.GET.get('limit', 20))
        offset = int(request.GET.get('offset', 0))
        
        # 获取参与列表
        participations = GroupBuyingService.get_user_participations(
            request.user, status_filter, limit, offset
        )
        
        # 序列化数据
        serializer = GroupBuyingMemberSerializer(participations, many=True, context={'request': request})
        
        return Response({
            'code': 200,
            'message': '用户参与列表获取成功',
            'data': {
                'participations': serializer.data,
                'limit': limit,
                'offset': offset
            }
        })
        
    except Exception as e:
        logger.error(f"获取用户参与列表失败: {e}")
        return Response({
            'code': 500,
            'message': '获取用户参与列表失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_statistics(request):
    """获取用户合买统计"""
    try:
        # 获取或创建统计记录
        stats, created = GroupBuyingStatistics.objects.get_or_create(user=request.user)
        
        # 序列化数据
        serializer = GroupBuyingStatisticsSerializer(stats, context={'request': request})
        
        return Response({
            'code': 200,
            'message': '用户统计获取成功',
            'data': serializer.data
        })
        
    except Exception as e:
        logger.error(f"获取用户统计失败: {e}")
        return Response({
            'code': 500,
            'message': '获取用户统计失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def order_pay(request, order_no):
    """支付订单"""
    try:
        payment_no = request.data.get('payment_no')
        
        success, error = GroupBuyingOrderService.pay_order(order_no, payment_no)
        
        if success:
            return Response({
                'code': 200,
                'message': '订单支付成功',
                'data': None
            })
        else:
            return Response({
                'code': 400,
                'message': error,
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"支付订单失败: {e}")
        return Response({
            'code': 500,
            'message': '支付订单失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def order_cancel(request, order_no):
    """取消订单"""
    try:
        success, error = GroupBuyingOrderService.cancel_order(order_no)
        
        if success:
            return Response({
                'code': 200,
                'message': '订单取消成功',
                'data': None
            })
        else:
            return Response({
                'code': 400,
                'message': error,
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"取消订单失败: {e}")
        return Response({
            'code': 500,
            'message': '取消订单失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
