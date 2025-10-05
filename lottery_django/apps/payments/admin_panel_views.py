"""
管理员面板视图
"""
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional

from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination

from .admin_models import AdminUser, AdminRole, AdminLog, SystemConfig, SystemAnnouncement, AdminDashboard
from .models import Payment, PaymentMethod, Transaction, PaymentRecord
from .notification_models import PaymentNotification
from .serializers import (
    PaymentSerializer, 
    PaymentNotificationSerializer,
    AdminUserSerializer,
    AdminRoleSerializer,
    AdminLogSerializer,
    SystemConfigSerializer,
    SystemAnnouncementSerializer,
    AdminDashboardSerializer
)

User = get_user_model()
logger = logging.getLogger(__name__)


class AdminPermissionMixin:
    """管理员权限混入"""
    
    def check_admin_permission(self, request, permission):
        """检查管理员权限"""
        try:
            admin_user = request.user.admin_profile
            if not admin_user.is_active:
                return False
            return admin_user.has_permission(permission)
        except:
            return False


class AdminPagination(PageNumberPagination):
    """管理员分页"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class AdminDashboardView(APIView, AdminPermissionMixin):
    """管理员仪表板"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取仪表板数据"""
        try:
            # 检查管理员权限
            if not self.check_admin_permission(request, 'dashboard.view'):
                return Response({
                    'code': 0,
                    'msg': '权限不足',
                    'data': None
                }, status=status.HTTP_403_FORBIDDEN)
            
            # 获取统计数据
            stats = self._get_dashboard_stats()
            
            # 获取最近活动
            recent_activities = self._get_recent_activities()
            
            # 获取系统状态
            system_status = self._get_system_status()
            
            return Response({
                'code': 1,
                'msg': '获取仪表板数据成功',
                'data': {
                    'stats': stats,
                    'recent_activities': recent_activities,
                    'system_status': system_status
                }
            })
            
        except Exception as e:
            logger.error(f"获取仪表板数据失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取仪表板数据失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _get_dashboard_stats(self):
        """获取仪表板统计数据"""
        now = timezone.now()
        today = now.date()
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)
        
        # 用户统计
        total_users = User.objects.count()
        new_users_today = User.objects.filter(date_joined__date=today).count()
        new_users_week = User.objects.filter(date_joined__gte=week_ago).count()
        new_users_month = User.objects.filter(date_joined__gte=month_ago).count()
        
        # 支付统计
        total_payments = Payment.objects.count()
        today_payments = Payment.objects.filter(create_time__date=today).count()
        week_payments = Payment.objects.filter(create_time__gte=week_ago).count()
        month_payments = Payment.objects.filter(create_time__gte=month_ago).count()
        
        # 支付金额统计
        today_amount = Payment.objects.filter(
            create_time__date=today,
            status='success'
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        week_amount = Payment.objects.filter(
            create_time__gte=week_ago,
            status='success'
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        month_amount = Payment.objects.filter(
            create_time__gte=month_ago,
            status='success'
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        # 通知统计
        total_notifications = PaymentNotification.objects.count()
        unread_notifications = PaymentNotification.objects.filter(is_read=False).count()
        
        return {
            'users': {
                'total': total_users,
                'today': new_users_today,
                'week': new_users_week,
                'month': new_users_month
            },
            'payments': {
                'total': total_payments,
                'today': today_payments,
                'week': week_payments,
                'month': month_payments
            },
            'amounts': {
                'today': float(today_amount),
                'week': float(week_amount),
                'month': float(month_amount)
            },
            'notifications': {
                'total': total_notifications,
                'unread': unread_notifications
            }
        }
    
    def _get_recent_activities(self):
        """获取最近活动"""
        # 最近支付
        recent_payments = Payment.objects.order_by('-create_time')[:10]
        payment_serializer = PaymentSerializer(recent_payments, many=True)
        
        # 最近通知
        recent_notifications = PaymentNotification.objects.order_by('-created_at')[:10]
        notification_serializer = PaymentNotificationSerializer(recent_notifications, many=True)
        
        return {
            'recent_payments': payment_serializer.data,
            'recent_notifications': notification_serializer.data
        }
    
    def _get_system_status(self):
        """获取系统状态"""
        # 在线用户数
        online_users = User.objects.filter(is_online=True).count()
        
        # 系统配置
        system_configs = SystemConfig.objects.filter(is_public=True)
        config_serializer = SystemConfigSerializer(system_configs, many=True)
        
        # 活跃公告
        active_announcements = SystemAnnouncement.objects.filter(
            is_active=True,
            start_time__lte=timezone.now()
        ).filter(
            models.Q(end_time__isnull=True) | models.Q(end_time__gt=timezone.now())
        )[:5]
        
        announcement_serializer = SystemAnnouncementSerializer(active_announcements, many=True)
        
        return {
            'online_users': online_users,
            'system_configs': config_serializer.data,
            'active_announcements': announcement_serializer.data
        }


class AdminUserManagementView(APIView, AdminPermissionMixin):
    """管理员用户管理"""
    permission_classes = [IsAuthenticated]
    pagination_class = AdminPagination
    
    def get(self, request):
        """获取管理员列表"""
        try:
            if not self.check_admin_permission(request, 'admin.users.view'):
                return Response({
                    'code': 0,
                    'msg': '权限不足',
                    'data': None
                }, status=status.HTTP_403_FORBIDDEN)
            
            admin_users = AdminUser.objects.select_related('user', 'role').all()
            
            # 分页
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(admin_users, request)
            
            serializer = AdminUserSerializer(page, many=True)
            
            return paginator.get_paginated_response({
                'code': 1,
                'msg': '获取管理员列表成功',
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"获取管理员列表失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取管理员列表失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建管理员"""
        try:
            if not self.check_admin_permission(request, 'admin.users.create'):
                return Response({
                    'code': 0,
                    'msg': '权限不足',
                    'data': None
                }, status=status.HTTP_403_FORBIDDEN)
            
            # 创建管理员逻辑
            # TODO: 实现创建管理员逻辑
            
            return Response({
                'code': 1,
                'msg': '创建管理员成功',
                'data': None
            })
            
        except Exception as e:
            logger.error(f"创建管理员失败: {e}")
            return Response({
                'code': 0,
                'msg': f'创建管理员失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AdminLogView(APIView, AdminPermissionMixin):
    """管理员日志"""
    permission_classes = [IsAuthenticated]
    pagination_class = AdminPagination
    
    def get(self, request):
        """获取管理员日志"""
        try:
            if not self.check_admin_permission(request, 'admin.logs.view'):
                return Response({
                    'code': 0,
                    'msg': '权限不足',
                    'data': None
                }, status=status.HTTP_403_FORBIDDEN)
            
            # 获取查询参数
            action = request.query_params.get('action')
            admin_user_id = request.query_params.get('admin_user_id')
            start_date = request.query_params.get('start_date')
            end_date = request.query_params.get('end_date')
            
            # 构建查询
            logs = AdminLog.objects.select_related('admin_user__user').all()
            
            if action:
                logs = logs.filter(action__icontains=action)
            if admin_user_id:
                logs = logs.filter(admin_user_id=admin_user_id)
            if start_date:
                logs = logs.filter(created_at__date__gte=start_date)
            if end_date:
                logs = logs.filter(created_at__date__lte=end_date)
            
            # 分页
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(logs, request)
            
            serializer = AdminLogSerializer(page, many=True)
            
            return paginator.get_paginated_response({
                'code': 1,
                'msg': '获取管理员日志成功',
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"获取管理员日志失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取管理员日志失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SystemConfigView(APIView, AdminPermissionMixin):
    """系统配置管理"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取系统配置"""
        try:
            if not self.check_admin_permission(request, 'system.config.view'):
                return Response({
                    'code': 0,
                    'msg': '权限不足',
                    'data': None
                }, status=status.HTTP_403_FORBIDDEN)
            
            configs = SystemConfig.objects.all()
            serializer = SystemConfigSerializer(configs, many=True)
            
            return Response({
                'code': 1,
                'msg': '获取系统配置成功',
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"获取系统配置失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取系统配置失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def put(self, request):
        """更新系统配置"""
        try:
            if not self.check_admin_permission(request, 'system.config.update'):
                return Response({
                    'code': 0,
                    'msg': '权限不足',
                    'data': None
                }, status=status.HTTP_403_FORBIDDEN)
            
            # 更新配置逻辑
            # TODO: 实现更新配置逻辑
            
            return Response({
                'code': 1,
                'msg': '更新系统配置成功',
                'data': None
            })
            
        except Exception as e:
            logger.error(f"更新系统配置失败: {e}")
            return Response({
                'code': 0,
                'msg': f'更新系统配置失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SystemAnnouncementView(APIView, AdminPermissionMixin):
    """系统公告管理"""
    permission_classes = [IsAuthenticated]
    pagination_class = AdminPagination
    
    def get(self, request):
        """获取系统公告"""
        try:
            if not self.check_admin_permission(request, 'system.announcement.view'):
                return Response({
                    'code': 0,
                    'msg': '权限不足',
                    'data': None
                }, status=status.HTTP_403_FORBIDDEN)
            
            announcements = SystemAnnouncement.objects.select_related('created_by__user').all()
            
            # 分页
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(announcements, request)
            
            serializer = SystemAnnouncementSerializer(page, many=True)
            
            return paginator.get_paginated_response({
                'code': 1,
                'msg': '获取系统公告成功',
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"获取系统公告失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取系统公告失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建系统公告"""
        try:
            if not self.check_admin_permission(request, 'system.announcement.create'):
                return Response({
                    'code': 0,
                    'msg': '权限不足',
                    'data': None
                }, status=status.HTTP_403_FORBIDDEN)
            
            # 创建公告逻辑
            # TODO: 实现创建公告逻辑
            
            return Response({
                'code': 1,
                'msg': '创建系统公告成功',
                'data': None
            })
            
        except Exception as e:
            logger.error(f"创建系统公告失败: {e}")
            return Response({
                'code': 0,
                'msg': f'创建系统公告失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_statistics(request):
    """获取管理员统计信息"""
    try:
        # 检查管理员权限
        admin_user = request.user.admin_profile
        if not admin_user.is_active:
            return Response({
                'code': 0,
                'msg': '权限不足',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取统计信息
        stats = {
            'total_users': User.objects.count(),
            'total_payments': Payment.objects.count(),
            'total_transactions': Transaction.objects.count(),
            'total_notifications': PaymentNotification.objects.count(),
            'online_users': User.objects.filter(is_online=True).count(),
            'pending_payments': Payment.objects.filter(status='pending').count(),
            'successful_payments': Payment.objects.filter(status='success').count(),
            'failed_payments': Payment.objects.filter(status='failed').count(),
        }
        
        return Response({
            'code': 1,
            'msg': '获取统计信息成功',
            'data': stats
        })
        
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        return Response({
            'code': 0,
            'msg': f'获取统计信息失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
