"""
支付通知API视图
"""
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional

from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination

from .notification_models import PaymentNotification, NotificationSettings
from .notification_service import notification_service
from .serializers import (
    PaymentNotificationSerializer,
    NotificationSettingsSerializer,
    NotificationTemplateSerializer
)

User = get_user_model()
logger = logging.getLogger(__name__)


class NotificationPagination(PageNumberPagination):
    """通知分页"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class NotificationListView(APIView):
    """通知列表视图"""
    permission_classes = [IsAuthenticated]
    pagination_class = NotificationPagination
    
    def get(self, request):
        """获取用户通知列表"""
        try:
            user = request.user
            
            # 获取查询参数
            notification_type = request.query_params.get('type')
            is_read = request.query_params.get('is_read')
            limit = int(request.query_params.get('limit', 20))
            offset = int(request.query_params.get('offset', 0))
            
            # 转换is_read参数
            is_read_bool = None
            if is_read is not None:
                is_read_bool = is_read.lower() == 'true'
            
            # 获取通知
            notifications = notification_service.get_user_notifications(
                user=user,
                notification_type=notification_type,
                is_read=is_read_bool,
                limit=limit,
                offset=offset
            )
            
            # 序列化数据
            serializer = PaymentNotificationSerializer(notifications, many=True)
            
            # 获取未读数量
            unread_count = notification_service.get_unread_count(user)
            
            return Response({
                'code': 1,
                'msg': '获取通知列表成功',
                'data': {
                    'notifications': serializer.data,
                    'unread_count': unread_count,
                    'total': len(notifications)
                }
            })
            
        except Exception as e:
            logger.error(f"获取通知列表失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取通知列表失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class NotificationDetailView(APIView):
    """通知详情视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, notification_id):
        """获取通知详情"""
        try:
            user = request.user
            
            try:
                notification = PaymentNotification.objects.get(
                    id=notification_id,
                    user=user
                )
            except PaymentNotification.DoesNotExist:
                return Response({
                    'code': 0,
                    'msg': '通知不存在',
                    'data': None
                }, status=status.HTTP_404_NOT_FOUND)
            
            # 标记为已读
            if not notification.is_read:
                notification.mark_as_read()
            
            serializer = PaymentNotificationSerializer(notification)
            
            return Response({
                'code': 1,
                'msg': '获取通知详情成功',
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"获取通知详情失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取通知详情失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_notifications_read(request):
    """标记通知为已读"""
    try:
        user = request.user
        notification_ids = request.data.get('notification_ids', [])
        
        if not notification_ids:
            return Response({
                'code': 0,
                'msg': '请提供要标记的通知ID列表',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 标记为已读
        count = notification_service.mark_notifications_as_read(
            user=user,
            notification_ids=notification_ids
        )
        
        return Response({
            'code': 1,
            'msg': f'成功标记 {count} 个通知为已读',
            'data': {'marked_count': count}
        })
        
    except Exception as e:
        logger.error(f"标记通知为已读失败: {e}")
        return Response({
            'code': 0,
            'msg': f'标记通知为已读失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_all_notifications_read(request):
    """标记所有通知为已读"""
    try:
        user = request.user
        
        # 获取所有未读通知
        unread_notifications = PaymentNotification.objects.filter(
            user=user,
            is_read=False
        )
        
        # 标记为已读
        count = unread_notifications.update(
            is_read=True,
            read_at=timezone.now()
        )
        
        return Response({
            'code': 1,
            'msg': f'成功标记 {count} 个通知为已读',
            'data': {'marked_count': count}
        })
        
    except Exception as e:
        logger.error(f"标记所有通知为已读失败: {e}")
        return Response({
            'code': 0,
            'msg': f'标记所有通知为已读失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_notification(request, notification_id):
    """删除通知"""
    try:
        user = request.user
        
        try:
            notification = PaymentNotification.objects.get(
                id=notification_id,
                user=user
            )
        except PaymentNotification.DoesNotExist:
            return Response({
                'code': 0,
                'msg': '通知不存在',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
        
        notification.delete()
        
        return Response({
            'code': 1,
            'msg': '删除通知成功',
            'data': None
        })
        
    except Exception as e:
        logger.error(f"删除通知失败: {e}")
        return Response({
            'code': 0,
            'msg': f'删除通知失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class NotificationSettingsView(APIView):
    """通知设置视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取用户通知设置"""
        try:
            user = request.user
            
            try:
                settings = user.notification_settings
            except NotificationSettings.DoesNotExist:
                # 创建默认设置
                settings = NotificationSettings.objects.create(user=user)
            
            serializer = NotificationSettingsSerializer(settings)
            
            return Response({
                'code': 1,
                'msg': '获取通知设置成功',
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"获取通知设置失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取通知设置失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def put(self, request):
        """更新用户通知设置"""
        try:
            user = request.user
            
            try:
                settings = user.notification_settings
            except NotificationSettings.DoesNotExist:
                # 创建默认设置
                settings = NotificationSettings.objects.create(user=user)
            
            serializer = NotificationSettingsSerializer(
                settings,
                data=request.data,
                partial=True
            )
            
            if serializer.is_valid():
                serializer.save()
                
                return Response({
                    'code': 1,
                    'msg': '更新通知设置成功',
                    'data': serializer.data
                })
            else:
                return Response({
                    'code': 0,
                    'msg': '更新通知设置失败',
                    'data': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            logger.error(f"更新通知设置失败: {e}")
            return Response({
                'code': 0,
                'msg': f'更新通知设置失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_unread_count(request):
    """获取未读通知数量"""
    try:
        user = request.user
        
        unread_count = notification_service.get_unread_count(user)
        
        return Response({
            'code': 1,
            'msg': '获取未读通知数量成功',
            'data': {'unread_count': unread_count}
        })
        
    except Exception as e:
        logger.error(f"获取未读通知数量失败: {e}")
        return Response({
            'code': 0,
            'msg': f'获取未读通知数量失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def test_notification(request):
    """测试通知功能"""
    try:
        user = request.user
        notification_type = request.data.get('type', 'test')
        title = request.data.get('title', '测试通知')
        content = request.data.get('content', '这是一个测试通知')
        
        # 创建测试通知
        notification = notification_service.create_notification(
            user=user,
            notification_type=notification_type,
            title=title,
            content=content,
            priority='normal',
            extra_data={'test': True}
        )
        
        if notification:
            serializer = PaymentNotificationSerializer(notification)
            
            return Response({
                'code': 1,
                'msg': '测试通知发送成功',
                'data': serializer.data
            })
        else:
            return Response({
                'code': 0,
                'msg': '测试通知发送失败',
                'data': None
            })
        
    except Exception as e:
        logger.error(f"测试通知失败: {e}")
        return Response({
            'code': 0,
            'msg': f'测试通知失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notification_statistics(request):
    """获取通知统计"""
    try:
        user = request.user
        
        # 获取各种统计信息
        total_notifications = PaymentNotification.objects.filter(user=user).count()
        unread_notifications = PaymentNotification.objects.filter(
            user=user,
            is_read=False
        ).count()
        
        # 按类型统计
        type_stats = PaymentNotification.objects.filter(
            user=user
        ).values('notification_type').annotate(
            count=models.Count('id')
        ).order_by('-count')
        
        # 最近7天的通知数量
        week_ago = timezone.now() - timedelta(days=7)
        week_notifications = PaymentNotification.objects.filter(
            user=user,
            created_at__gte=week_ago
        ).count()
        
        return Response({
            'code': 1,
            'msg': '获取通知统计成功',
            'data': {
                'total_notifications': total_notifications,
                'unread_notifications': unread_notifications,
                'week_notifications': week_notifications,
                'type_statistics': list(type_stats)
            }
        })
        
    except Exception as e:
        logger.error(f"获取通知统计失败: {e}")
        return Response({
            'code': 0,
            'msg': f'获取通知统计失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
