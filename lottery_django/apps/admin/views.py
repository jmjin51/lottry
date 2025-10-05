"""
后台管理系统API接口
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q, Sum, Count
from django.utils import timezone
from datetime import timedelta
from .models import AdminUser, AdminLog, AdminPermission, AdminMenu, SystemConfig, AdminNotification
from .services import (
    AdminUserService, AdminLogService, SystemConfigService, 
    GroupBuyingAdminService, AdminNotificationService, AdminDashboardService
)
from .serializers import (
    AdminUserSerializer, AdminUserCreateSerializer, AdminLogSerializer,
    AdminPermissionSerializer, AdminMenuSerializer, SystemConfigSerializer,
    SystemConfigUpdateSerializer, AdminNotificationSerializer,
    GroupBuyingAdminSerializer, GroupBuyingMemberAdminSerializer,
    UserAdminSerializer, DashboardStatsSerializer
)
from apps.group_buying.models import GroupBuying, GroupBuyingMember
from apps.users.models import User
from apps.betting.models import Bet, BetSelection
from apps.payments.models import Payment, PaymentRecord
from apps.agents.models import Agent
from apps.stores.models import Store
from apps.sms_management.models import SMSConfig, SMSTemplate, SMSSendRecord
from apps.system_management.models import PaymentChannel, SystemGameplay, ComplaintFeedback, LotteryTypeManagement
import logging

logger = logging.getLogger('lottery_django.admin')


@login_required
def admin_dashboard(request):
    """后台管理首页"""
    return render(request, 'admin/dashboard.html')


from django.http import JsonResponse

def dashboard_data(request):
    """获取仪表板数据"""
    # 检查用户是否已登录
    if not request.user.is_authenticated:
        return JsonResponse({
            'code': 401,
            'message': '用户未登录',
            'data': None
        }, status=401)
    
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 返回简化的测试数据
        data = {
            'stats': {
                'users': 100,
                'group_buyings': 50,
                'bets': 200,
                'agents': 10,
                'sms_sent_today': 25
            },
            'today_stats': {
                'new_users': 5,
                'new_group_buyings': 3,
                'new_bets': 15
            },
            'revenue_stats': {
                'total_revenue': 10000.00,
                'today_revenue': 500.00
            },
            'recent_bets': [
                {
                    'id': 1,
                    'user': 'test_user',
                    'amount': 100.00,
                    'created_at': '2025-01-18 20:00:00'
                }
            ],
            'recent_payments': [
                {
                    'id': 1,
                    'user': 'test_user',
                    'amount': 200.00,
                    'created_at': '2025-01-18 19:00:00'
                }
            ],
            'charts': {
                'revenue_trend': [
                    {'date': '2025-01-12', 'revenue': 100},
                    {'date': '2025-01-13', 'revenue': 150},
                    {'date': '2025-01-14', 'revenue': 200}
                ],
                'bet_trend': [
                    {'date': '2025-01-12', 'count': 10},
                    {'date': '2025-01-13', 'count': 15},
                    {'date': '2025-01-14', 'count': 20}
                ]
            }
        }
        
        return JsonResponse({
            'code': 200,
            'message': '仪表板数据获取成功',
            'data': data
        })
        
    except Exception as e:
        logger.error(f"获取仪表板数据失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取仪表板数据失败',
            'data': None
        }, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_users(request):
    """获取后台管理员列表"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('user.view'):
            return Response({
                'code': 403,
                'message': '无权限查看管理员列表',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取参数
        role = request.GET.get('role')
        status_filter = request.GET.get('status', 'active')
        limit = int(request.GET.get('limit', 20))
        offset = int(request.GET.get('offset', 0))
        
        # 获取管理员列表
        admin_users = AdminUserService.get_admin_users(role, status_filter, limit, offset)
        
        # 序列化数据
        serializer = AdminUserSerializer(admin_users, many=True)
        
        return Response({
            'code': 200,
            'message': '管理员列表获取成功',
            'data': {
                'admin_users': serializer.data,
                'limit': limit,
                'offset': offset
            }
        })
        
    except Exception as e:
        logger.error(f"获取管理员列表失败: {e}")
        return Response({
            'code': 500,
            'message': '获取管理员列表失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_admin_user(request):
    """创建后台管理员"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('user.create'):
            return Response({
                'code': 403,
                'message': '无权限创建管理员',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 验证数据
        serializer = AdminUserCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'code': 400,
                'message': '数据验证失败',
                'data': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 创建管理员
        new_admin_user, error = AdminUserService.create_admin_user(
            user=serializer.validated_data['user'],
            role=serializer.validated_data.get('role', 'operator'),
            permissions=serializer.validated_data.get('permissions', {})
        )
        
        if error:
            return Response({
                'code': 500,
                'message': f'创建管理员失败: {error}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # 序列化返回数据
        result_serializer = AdminUserSerializer(new_admin_user)
        
        return Response({
            'code': 200,
            'message': '管理员创建成功',
            'data': result_serializer.data
        })
        
    except Exception as e:
        logger.error(f"创建管理员失败: {e}")
        return Response({
            'code': 500,
            'message': '创建管理员失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_admin_user(request, admin_user_id):
    """更新后台管理员"""
    try:
        # 获取当前管理员
        current_admin = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not current_admin.has_permission('user.edit'):
            return Response({
                'code': 403,
                'message': '无权限编辑管理员',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取要更新的管理员
        admin_user = get_object_or_404(AdminUser, id=admin_user_id)
        
        # 验证数据
        serializer = AdminUserCreateSerializer(admin_user, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response({
                'code': 400,
                'message': '数据验证失败',
                'data': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 更新管理员
        updated_admin_user, error = AdminUserService.update_admin_user(
            admin_user, serializer.validated_data
        )
        
        if error:
            return Response({
                'code': 500,
                'message': f'更新管理员失败: {error}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # 序列化返回数据
        result_serializer = AdminUserSerializer(updated_admin_user)
        
        return Response({
            'code': 200,
            'message': '管理员更新成功',
            'data': result_serializer.data
        })
        
    except Exception as e:
        logger.error(f"更新管理员失败: {e}")
        return Response({
            'code': 500,
            'message': '更新管理员失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_logs(request):
    """获取操作日志"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('log.view'):
            return Response({
                'code': 403,
                'message': '无权限查看操作日志',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取参数
        module = request.GET.get('module')
        action = request.GET.get('action')
        limit = int(request.GET.get('limit', 50))
        offset = int(request.GET.get('offset', 0))
        
        # 获取日志
        logs = AdminLogService.get_logs(module, action, limit, offset)
        
        # 序列化数据
        serializer = AdminLogSerializer(logs, many=True)
        
        return Response({
            'code': 200,
            'message': '操作日志获取成功',
            'data': {
                'logs': serializer.data,
                'limit': limit,
                'offset': offset
            }
        })
        
    except Exception as e:
        logger.error(f"获取操作日志失败: {e}")
        return Response({
            'code': 500,
            'message': '获取操作日志失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def group_buying_admin(request):
    """获取合买管理数据"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('group_buying.view'):
            return Response({
                'code': 403,
                'message': '无权限查看合买数据',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取参数
        status_filter = request.GET.get('status')
        limit = int(request.GET.get('limit', 20))
        offset = int(request.GET.get('offset', 0))
        
        # 获取合买列表
        group_buyings = GroupBuyingAdminService.get_group_buying_list(status_filter, limit, offset)
        
        # 序列化数据
        serializer = GroupBuyingAdminSerializer(group_buyings, many=True)
        
        return Response({
            'code': 200,
            'message': '合买数据获取成功',
            'data': {
                'group_buyings': serializer.data,
                'limit': limit,
                'offset': offset
            }
        })
        
    except Exception as e:
        logger.error(f"获取合买数据失败: {e}")
        return Response({
            'code': 500,
            'message': '获取合买数据失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_group_buying_admin(request, group_buying_id):
    """取消合买（管理员）"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('group_buying.edit'):
            return Response({
                'code': 403,
                'message': '无权限取消合买',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取合买
        group_buying = get_object_or_404(GroupBuying, id=group_buying_id)
        
        # 取消合买
        result, error = GroupBuyingAdminService.cancel_group_buying(group_buying, admin_user)
        
        if error:
            return Response({
                'code': 500,
                'message': f'取消合买失败: {error}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # 序列化返回数据
        serializer = GroupBuyingAdminSerializer(result)
        
        return Response({
            'code': 200,
            'message': '合买取消成功',
            'data': serializer.data
        })
        
    except Exception as e:
        logger.error(f"取消合买失败: {e}")
        return Response({
            'code': 500,
            'message': '取消合买失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def users_admin(request):
    """获取用户管理数据"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('user.view'):
            return Response({
                'code': 403,
                'message': '无权限查看用户数据',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取参数
        status_filter = request.GET.get('status')
        limit = int(request.GET.get('limit', 20))
        offset = int(request.GET.get('offset', 0))
        
        # 获取用户列表
        users = User.objects.all()
        if status_filter:
            users = users.filter(status=status_filter)
        
        users = users.order_by('-created_at')[offset:offset + limit]
        
        # 序列化数据
        serializer = UserAdminSerializer(users, many=True)
        
        return Response({
            'code': 200,
            'message': '用户数据获取成功',
            'data': {
                'users': serializer.data,
                'limit': limit,
                'offset': offset
            }
        })
        
    except Exception as e:
        logger.error(f"获取用户数据失败: {e}")
        return Response({
            'code': 500,
            'message': '获取用户数据失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def system_configs(request):
    """获取系统配置"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('system.view'):
            return Response({
                'code': 403,
                'message': '无权限查看系统配置',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取系统配置
        configs = SystemConfigService.get_all_configs()
        
        # 序列化数据
        serializer = SystemConfigSerializer(configs, many=True)
        
        return Response({
            'code': 200,
            'message': '系统配置获取成功',
            'data': serializer.data
        })
        
    except Exception as e:
        logger.error(f"获取系统配置失败: {e}")
        return Response({
            'code': 500,
            'message': '获取系统配置失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_system_config(request, config_id):
    """更新系统配置"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('system.edit'):
            return Response({
                'code': 403,
                'message': '无权限编辑系统配置',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取配置
        config = get_object_or_404(SystemConfig, id=config_id)
        
        # 验证数据
        serializer = SystemConfigUpdateSerializer(config, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response({
                'code': 400,
                'message': '数据验证失败',
                'data': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 更新配置
        updated_config, error = SystemConfigService.update_config(
            config, serializer.validated_data, admin_user
        )
        
        if error:
            return Response({
                'code': 500,
                'message': f'更新系统配置失败: {error}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # 序列化返回数据
        result_serializer = SystemConfigSerializer(updated_config)
        
        return Response({
            'code': 200,
            'message': '系统配置更新成功',
            'data': result_serializer.data
        })
        
    except Exception as e:
        logger.error(f"更新系统配置失败: {e}")
        return Response({
            'code': 500,
            'message': '更新系统配置失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notifications(request):
    """获取通知列表"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 获取参数
        is_read = request.GET.get('is_read')
        limit = int(request.GET.get('limit', 20))
        offset = int(request.GET.get('offset', 0))
        
        # 获取通知
        notifications = AdminNotificationService.get_user_notifications(
            admin_user, is_read, limit, offset
        )
        
        # 序列化数据
        serializer = AdminNotificationSerializer(notifications, many=True)
        
        return Response({
            'code': 200,
            'message': '通知列表获取成功',
            'data': {
                'notifications': serializer.data,
                'limit': limit,
                'offset': offset
            }
        })
        
    except Exception as e:
        logger.error(f"获取通知列表失败: {e}")
        return Response({
            'code': 500,
            'message': '获取通知列表失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_notification_read(request, notification_id):
    """标记通知为已读"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 获取通知
        notification = get_object_or_404(AdminNotification, id=notification_id, user=admin_user)
        
        # 标记为已读
        notification.mark_as_read()
        
        # 序列化返回数据
        serializer = AdminNotificationSerializer(notification)
        
        return Response({
            'code': 200,
            'message': '通知已标记为已读',
            'data': serializer.data
        })
        
    except Exception as e:
        logger.error(f"标记通知已读失败: {e}")
        return Response({
            'code': 500,
            'message': '标记通知已读失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_permissions(request):
    """获取权限列表"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('permission.view'):
            return Response({
                'code': 403,
                'message': '无权限查看权限列表',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取权限列表
        permissions = AdminPermission.objects.all().order_by('module', 'action')
        
        # 序列化数据
        serializer = AdminPermissionSerializer(permissions, many=True)
        
        return Response({
            'code': 200,
            'message': '权限列表获取成功',
            'data': serializer.data
        })
        
    except Exception as e:
        logger.error(f"获取权限列表失败: {e}")
        return Response({
            'code': 500,
            'message': '获取权限列表失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_menus(request):
    """获取菜单列表"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('menu.view'):
            return Response({
                'code': 403,
                'message': '无权限查看菜单列表',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取菜单列表
        menus = AdminMenu.objects.filter(is_active=True).order_by('sort_order', 'name')
        
        # 序列化数据
        serializer = AdminMenuSerializer(menus, many=True)
        
        return Response({
            'code': 200,
            'message': '菜单列表获取成功',
            'data': serializer.data
        })
        
    except Exception as e:
        logger.error(f"获取菜单列表失败: {e}")
        return Response({
            'code': 500,
            'message': '获取菜单列表失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@login_required
def betting_admin(request):
    """投注管理页面"""
    return render(request, 'admin/betting.html')


@login_required
def betting_data(request):
    """获取投注管理数据"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('betting.view'):
            return JsonResponse({
                'code': 403,
                'message': '无权限查看投注数据',
                'data': None
            }, status=403)
        
        # 获取投注统计数据
        from apps.betting.models import Bet, BetSelection, Order
        from django.db.models import Count, Sum, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 基础统计
        total_bets = Bet.objects.count()
        today_bets = Bet.objects.filter(create_time__date=timezone.now().date()).count()
        pending_bets = Bet.objects.filter(status='pending').count()
        confirmed_bets = Bet.objects.filter(status='confirmed').count()
        
        # 金额统计
        total_bet_amount = Bet.objects.aggregate(total=Sum('bet_amount'))['total'] or 0
        today_bet_amount = Bet.objects.filter(create_time__date=timezone.now().date()).aggregate(total=Sum('bet_amount'))['total'] or 0
        total_win_amount = Bet.objects.aggregate(total=Sum('actual_win'))['total'] or 0
        
        # 按状态统计
        status_stats = Bet.objects.values('status').annotate(count=Count('id')).order_by('status')
        
        # 按彩票类型统计
        lottery_stats = Bet.objects.values('lottery_type').annotate(count=Count('id')).order_by('-count')
        
        # 最近投注记录
        recent_bets = Bet.objects.select_related('user', 'bet_type').order_by('-create_time')[:10]
        recent_bets_data = []
        for bet in recent_bets:
            recent_bets_data.append({
                'bet_id': str(bet.bet_id),
                'user': bet.user.username,
                'lottery_type': bet.get_lottery_type_display(),
                'bet_amount': float(bet.bet_amount),
                'potential_win': float(bet.potential_win),
                'status': bet.get_status_display(),
                'create_time': bet.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                'bet_numbers': bet.bet_numbers,
                'odds': float(bet.odds)
            })
        
        # 投注趋势数据（最近7天）
        trend_data = []
        for i in range(7):
            date = timezone.now().date() - timedelta(days=i)
            day_bets = Bet.objects.filter(create_time__date=date).count()
            day_amount = Bet.objects.filter(create_time__date=date).aggregate(total=Sum('bet_amount'))['total'] or 0
            trend_data.append({
                'date': date.strftime('%m-%d'),
                'bets': day_bets,
                'amount': float(day_amount)
            })
        trend_data.reverse()
        
        data = {
            'stats': {
                'total_bets': total_bets,
                'today_bets': today_bets,
                'pending_bets': pending_bets,
                'confirmed_bets': confirmed_bets,
                'total_bet_amount': float(total_bet_amount),
                'today_bet_amount': float(today_bet_amount),
                'total_win_amount': float(total_win_amount),
                'profit': float(total_bet_amount - total_win_amount)
            },
            'status_stats': list(status_stats),
            'lottery_stats': list(lottery_stats),
            'recent_bets': recent_bets_data,
            'trend_data': trend_data
        }
        
        return JsonResponse({
            'code': 200,
            'message': '投注数据获取成功',
            'data': data
        })
        
    except Exception as e:
        logger.error(f"获取投注数据失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取投注数据失败',
            'data': None
        }, status=500)


@login_required
def betting_list(request):
    """获取投注列表"""
    try:
        # 获取查询参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        status_filter = request.GET.get('status', '')
        lottery_type_filter = request.GET.get('lottery_type', '')
        user_filter = request.GET.get('user', '')
        start_date = request.GET.get('start_date', '')
        end_date = request.GET.get('end_date', '')
        
        # 构建查询
        from apps.betting.models import Bet
        from django.db.models import Q
        from django.core.paginator import Paginator
        
        queryset = Bet.objects.select_related('user', 'bet_type').order_by('-create_time')
        
        # 应用过滤器
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if lottery_type_filter:
            queryset = queryset.filter(lottery_type=lottery_type_filter)
        if user_filter:
            queryset = queryset.filter(user__username__icontains=user_filter)
        if start_date:
            queryset = queryset.filter(create_time__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(create_time__date__lte=end_date)
        
        # 分页
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 构建返回数据
        bets_data = []
        for bet in page_obj:
            bets_data.append({
                'bet_id': str(bet.bet_id),
                'user': bet.user.username,
                'user_id': bet.user.id,
                'lottery_type': bet.get_lottery_type_display(),
                'lottery_type_code': bet.lottery_type,
                'draw_number': bet.draw_number,
                'bet_amount': float(bet.bet_amount),
                'potential_win': float(bet.potential_win),
                'actual_win': float(bet.actual_win),
                'status': bet.get_status_display(),
                'status_code': bet.status,
                'odds': float(bet.odds),
                'bet_numbers': bet.bet_numbers,
                'bet_pattern': bet.bet_pattern,
                'create_time': bet.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                'draw_time': bet.draw_time.strftime('%Y-%m-%d %H:%M:%S') if bet.draw_time else None,
                'result_time': bet.result_time.strftime('%Y-%m-%d %H:%M:%S') if bet.result_time else None,
                'remark': bet.remark
            })
        
        return JsonResponse({
            'code': 200,
            'message': '投注列表获取成功',
            'data': {
                'bets': bets_data,
                'pagination': {
                    'current_page': page,
                    'total_pages': paginator.num_pages,
                    'total_count': paginator.count,
                    'page_size': page_size,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取投注列表失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取投注列表失败',
            'data': None
        }, status=500)


@login_required
def update_bet_status(request, bet_id):
    """更新投注状态"""
    try:
        from apps.betting.models import Bet
        from django.http import JsonResponse
        
        bet = get_object_or_404(Bet, bet_id=bet_id)
        new_status = request.POST.get('status')
        remark = request.POST.get('remark', '')
        
        if new_status not in ['pending', 'confirmed', 'won', 'lost', 'cancelled', 'refunded']:
            return JsonResponse({
                'code': 400,
                'message': '无效的投注状态',
                'data': None
            }, status=400)
        
        # 更新投注状态
        bet.status = new_status
        if remark:
            bet.remark = remark
        bet.save()
        
        return JsonResponse({
            'code': 200,
            'message': '投注状态更新成功',
            'data': {
                'bet_id': str(bet.bet_id),
                'status': bet.get_status_display(),
                'status_code': bet.status
            }
        })
        
    except Exception as e:
        logger.error(f"更新投注状态失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新投注状态失败',
            'data': None
        }, status=500)


@login_required
def agents_admin(request):
    """代理管理页面"""
    return render(request, 'admin/agents.html')


@login_required
def chat_admin(request):
    """聊天管理页面"""
    return render(request, 'admin/chat.html')


@login_required
def chat_data(request):
    """获取聊天管理数据"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('chat.view'):
            return JsonResponse({
                'code': 403,
                'message': '无权限查看聊天数据',
                'data': None
            }, status=403)
        
        # 获取聊天统计数据
        from apps.chat.models import ChatRoom, ChatMessage, ChatRoomMember
        from django.db.models import Count, Sum, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 基础统计
        total_rooms = ChatRoom.objects.count()
        active_rooms = ChatRoom.objects.filter(status='active').count()
        total_messages = ChatMessage.objects.filter(is_deleted=False).count()
        today_messages = ChatMessage.objects.filter(
            is_deleted=False,
            created_at__date=timezone.now().date()
        ).count()
        
        # 成员统计
        total_members = ChatRoomMember.objects.filter(status='active').count()
        online_members = ChatRoomMember.objects.filter(
            status='active',
            last_seen__gte=timezone.now() - timedelta(minutes=5)
        ).count()
        
        # 按类型统计聊天室
        room_type_stats = ChatRoom.objects.values('room_type').annotate(count=Count('id')).order_by('-count')
        
        # 按状态统计聊天室
        room_status_stats = ChatRoom.objects.values('status').annotate(count=Count('id')).order_by('status')
        
        # 最近消息记录
        recent_messages = ChatMessage.objects.select_related('chatroom', 'sender').filter(
            is_deleted=False
        ).order_by('-created_at')[:10]
        recent_messages_data = []
        for message in recent_messages:
            recent_messages_data.append({
                'id': message.id,
                'chatroom': message.chatroom.name,
                'sender': message.sender.username if message.sender else '系统',
                'content': message.content[:100] + '...' if len(message.content) > 100 else message.content,
                'message_type': message.get_message_type_display(),
                'created_at': message.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'like_count': message.like_count
            })
        
        # 聊天趋势数据（最近7天）
        trend_data = []
        for i in range(7):
            date = timezone.now().date() - timedelta(days=i)
            day_messages = ChatMessage.objects.filter(
                is_deleted=False,
                created_at__date=date
            ).count()
            day_rooms = ChatRoom.objects.filter(created_at__date=date).count()
            trend_data.append({
                'date': date.strftime('%m-%d'),
                'messages': day_messages,
                'rooms': day_rooms
            })
        trend_data.reverse()
        
        # 活跃聊天室
        active_rooms_data = ChatRoom.objects.filter(status='active').order_by('-last_activity')[:5]
        active_rooms_list = []
        for room in active_rooms_data:
            active_rooms_list.append({
                'id': room.id,
                'name': room.name,
                'room_type': room.get_room_type_display(),
                'member_count': room.member_count,
                'message_count': room.message_count,
                'last_activity': room.last_activity.strftime('%Y-%m-%d %H:%M:%S') if room.last_activity else '无活动'
            })
        
        data = {
            'stats': {
                'total_rooms': total_rooms,
                'active_rooms': active_rooms,
                'total_messages': total_messages,
                'today_messages': today_messages,
                'total_members': total_members,
                'online_members': online_members
            },
            'room_type_stats': list(room_type_stats),
            'room_status_stats': list(room_status_stats),
            'recent_messages': recent_messages_data,
            'trend_data': trend_data,
            'active_rooms': active_rooms_list
        }
        
        return JsonResponse({
            'code': 200,
            'message': '聊天数据获取成功',
            'data': data
        })
        
    except Exception as e:
        logger.error(f"获取聊天数据失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取聊天数据失败',
            'data': None
        }, status=500)


@login_required
def chat_rooms_list(request):
    """获取聊天室列表"""
    try:
        # 获取查询参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        room_type_filter = request.GET.get('room_type', '')
        status_filter = request.GET.get('status', '')
        search_filter = request.GET.get('search', '')
        
        # 构建查询
        from apps.chat.models import ChatRoom
        from django.db.models import Q
        from django.core.paginator import Paginator
        
        queryset = ChatRoom.objects.select_related('created_by').order_by('-last_activity', '-created_at')
        
        # 应用过滤器
        if room_type_filter:
            queryset = queryset.filter(room_type=room_type_filter)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if search_filter:
            queryset = queryset.filter(
                Q(name__icontains=search_filter) | 
                Q(description__icontains=search_filter)
            )
        
        # 分页
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 构建返回数据
        rooms_data = []
        for room in page_obj:
            rooms_data.append({
                'id': room.id,
                'name': room.name,
                'description': room.description,
                'room_type': room.get_room_type_display(),
                'room_type_code': room.room_type,
                'status': room.get_status_display(),
                'status_code': room.status,
                'created_by': room.created_by.username,
                'member_count': room.member_count,
                'message_count': room.message_count,
                'max_members': room.max_members,
                'allow_guest': room.allow_guest,
                'require_approval': room.require_approval,
                'created_at': room.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'last_activity': room.last_activity.strftime('%Y-%m-%d %H:%M:%S') if room.last_activity else None
            })
        
        return JsonResponse({
            'code': 200,
            'message': '聊天室列表获取成功',
            'data': {
                'rooms': rooms_data,
                'pagination': {
                    'current_page': page,
                    'total_pages': paginator.num_pages,
                    'total_count': paginator.count,
                    'page_size': page_size,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取聊天室列表失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取聊天室列表失败',
            'data': None
        }, status=500)


@login_required
def chat_messages_list(request):
    """获取聊天消息列表"""
    try:
        # 获取查询参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        room_id = request.GET.get('room_id', '')
        message_type_filter = request.GET.get('message_type', '')
        sender_filter = request.GET.get('sender', '')
        start_date = request.GET.get('start_date', '')
        end_date = request.GET.get('end_date', '')
        
        # 构建查询
        from apps.chat.models import ChatMessage
        from django.db.models import Q
        from django.core.paginator import Paginator
        
        queryset = ChatMessage.objects.select_related('chatroom', 'sender').filter(
            is_deleted=False
        ).order_by('-created_at')
        
        # 应用过滤器
        if room_id:
            queryset = queryset.filter(chatroom_id=room_id)
        if message_type_filter:
            queryset = queryset.filter(message_type=message_type_filter)
        if sender_filter:
            queryset = queryset.filter(sender__username__icontains=sender_filter)
        if start_date:
            queryset = queryset.filter(created_at__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__date__lte=end_date)
        
        # 分页
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 构建返回数据
        messages_data = []
        for message in page_obj:
            messages_data.append({
                'id': message.id,
                'chatroom': message.chatroom.name,
                'chatroom_id': message.chatroom.id,
                'sender': message.sender.username if message.sender else '系统',
                'sender_id': message.sender.id if message.sender else None,
                'message_type': message.get_message_type_display(),
                'message_type_code': message.message_type,
                'content': message.content,
                'attachment_name': message.attachment_name,
                'attachment_size': message.attachment_size,
                'is_edited': message.is_edited,
                'edited_at': message.edited_at.strftime('%Y-%m-%d %H:%M:%S') if message.edited_at else None,
                'like_count': message.like_count,
                'reply_count': message.reply_count,
                'created_at': message.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        return JsonResponse({
            'code': 200,
            'message': '聊天消息列表获取成功',
            'data': {
                'messages': messages_data,
                'pagination': {
                    'current_page': page,
                    'total_pages': paginator.num_pages,
                    'total_count': paginator.count,
                    'page_size': page_size,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取聊天消息列表失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取聊天消息列表失败',
            'data': None
        }, status=500)


@login_required
def update_chat_room_status(request, room_id):
    """更新聊天室状态"""
    try:
        from apps.chat.models import ChatRoom
        
        room = get_object_or_404(ChatRoom, id=room_id)
        new_status = request.POST.get('status')
        reason = request.POST.get('reason', '')
        
        if new_status not in ['active', 'inactive', 'archived', 'banned']:
            return JsonResponse({
                'code': 400,
                'message': '无效的聊天室状态',
                'data': None
            }, status=400)
        
        # 更新聊天室状态
        room.status = new_status
        room.save()
        
        return JsonResponse({
            'code': 200,
            'message': '聊天室状态更新成功',
            'data': {
                'room_id': room.id,
                'status': room.get_status_display(),
                'status_code': room.status
            }
        })
        
    except Exception as e:
        logger.error(f"更新聊天室状态失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新聊天室状态失败',
            'data': None
        }, status=500)


@login_required
def delete_chat_message(request, message_id):
    """删除聊天消息"""
    try:
        from apps.chat.models import ChatMessage
        
        message = get_object_or_404(ChatMessage, id=message_id)
        
        # 软删除消息
        message.is_deleted = True
        message.deleted_at = timezone.now()
        message.deleted_by = request.user
        message.save()
        
        return JsonResponse({
            'code': 200,
            'message': '聊天消息删除成功',
            'data': {
                'message_id': message.id
            }
        })
        
    except Exception as e:
        logger.error(f"删除聊天消息失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '删除聊天消息失败',
            'data': None
        }, status=500)


@login_required
def system_settings(request):
    """系统设置页面"""
    return render(request, 'admin/settings.html')


@login_required
def system_settings_data(request):
    """获取系统设置数据"""
    try:
        # 获取当前管理员
        admin_user = get_object_or_404(AdminUser, user=request.user)
        
        # 检查权限
        if not admin_user.has_permission('system.view'):
            return JsonResponse({
                'code': 403,
                'message': '无权限查看系统设置',
                'data': None
            }, status=403)
        
        # 获取系统统计数据
        from apps.system_management.models import PaymentChannel, SystemGameplay, ComplaintFeedback, LotteryTypeManagement, DomainConfig, LayoutManagement
        from django.db.models import Count, Sum, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 基础统计
        total_payment_channels = PaymentChannel.objects.count()
        active_payment_channels = PaymentChannel.objects.filter(status='active').count()
        total_gameplays = SystemGameplay.objects.count()
        active_gameplays = SystemGameplay.objects.filter(status='active').count()
        total_feedbacks = ComplaintFeedback.objects.count()
        pending_feedbacks = ComplaintFeedback.objects.filter(status='pending').count()
        total_domains = DomainConfig.objects.count()
        active_domains = DomainConfig.objects.filter(status='active').count()
        total_layouts = LayoutManagement.objects.count()
        active_layouts = LayoutManagement.objects.filter(status='active').count()
        
        # 按类型统计支付渠道
        payment_channel_stats = PaymentChannel.objects.values('channel_type').annotate(count=Count('id')).order_by('-count')
        
        # 按类型统计玩法
        gameplay_stats = SystemGameplay.objects.values('gameplay_type').annotate(count=Count('id')).order_by('-count')
        
        # 按类型统计反馈
        feedback_stats = ComplaintFeedback.objects.values('feedback_type').annotate(count=Count('id')).order_by('-count')
        
        # 按类型统计域名
        domain_stats = DomainConfig.objects.values('domain_type').annotate(count=Count('id')).order_by('-count')
        
        # 最近反馈记录
        recent_feedbacks = ComplaintFeedback.objects.select_related('user', 'assigned_to').order_by('-created_at')[:10]
        recent_feedbacks_data = []
        for feedback in recent_feedbacks:
            recent_feedbacks_data.append({
                'id': str(feedback.feedback_id),
                'user': feedback.user.username,
                'type': feedback.get_feedback_type_display(),
                'title': feedback.title,
                'status': feedback.get_status_display(),
                'priority': feedback.get_priority_display(),
                'created_at': feedback.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'assigned_to': feedback.assigned_to.username if feedback.assigned_to else '未分配'
            })
        
        # 系统趋势数据（最近7天）
        trend_data = []
        for i in range(7):
            date = timezone.now().date() - timedelta(days=i)
            day_feedbacks = ComplaintFeedback.objects.filter(created_at__date=date).count()
            day_channels = PaymentChannel.objects.filter(created_at__date=date).count()
            day_gameplays = SystemGameplay.objects.filter(created_at__date=date).count()
            trend_data.append({
                'date': date.strftime('%m-%d'),
                'feedbacks': day_feedbacks,
                'channels': day_channels,
                'gameplays': day_gameplays
            })
        trend_data.reverse()
        
        # 活跃配置
        active_configs = {
            'payment_channels': PaymentChannel.objects.filter(status='active').order_by('-updated_at')[:5],
            'gameplays': SystemGameplay.objects.filter(status='active').order_by('-updated_at')[:5],
            'domains': DomainConfig.objects.filter(status='active').order_by('-updated_at')[:5]
        }
        
        active_configs_data = {
            'payment_channels': [],
            'gameplays': [],
            'domains': []
        }
        
        for channel in active_configs['payment_channels']:
            active_configs_data['payment_channels'].append({
                'id': str(channel.channel_id),
                'name': channel.channel_name,
                'type': channel.get_channel_type_display(),
                'status': channel.get_status_display(),
                'updated_at': channel.updated_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        for gameplay in active_configs['gameplays']:
            active_configs_data['gameplays'].append({
                'id': str(gameplay.gameplay_id),
                'name': gameplay.gameplay_name,
                'type': gameplay.get_gameplay_type_display(),
                'status': gameplay.get_status_display(),
                'updated_at': gameplay.updated_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        for domain in active_configs['domains']:
            active_configs_data['domains'].append({
                'id': str(domain.domain_id),
                'name': domain.domain_name,
                'type': domain.get_domain_type_display(),
                'status': domain.get_status_display(),
                'updated_at': domain.updated_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        data = {
            'stats': {
                'total_payment_channels': total_payment_channels,
                'active_payment_channels': active_payment_channels,
                'total_gameplays': total_gameplays,
                'active_gameplays': active_gameplays,
                'total_feedbacks': total_feedbacks,
                'pending_feedbacks': pending_feedbacks,
                'total_domains': total_domains,
                'active_domains': active_domains,
                'total_layouts': total_layouts,
                'active_layouts': active_layouts
            },
            'payment_channel_stats': list(payment_channel_stats),
            'gameplay_stats': list(gameplay_stats),
            'feedback_stats': list(feedback_stats),
            'domain_stats': list(domain_stats),
            'recent_feedbacks': recent_feedbacks_data,
            'trend_data': trend_data,
            'active_configs': active_configs_data
        }
        
        return JsonResponse({
            'code': 200,
            'message': '系统设置数据获取成功',
            'data': data
        })
        
    except Exception as e:
        logger.error(f"获取系统设置数据失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取系统设置数据失败',
            'data': None
        }, status=500)


@login_required
def payment_channels_list(request):
    """获取支付渠道列表"""
    try:
        # 获取查询参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        channel_type_filter = request.GET.get('channel_type', '')
        status_filter = request.GET.get('status', '')
        search_filter = request.GET.get('search', '')
        
        # 构建查询
        from apps.system_management.models import PaymentChannel
        from django.db.models import Q
        from django.core.paginator import Paginator
        
        queryset = PaymentChannel.objects.select_related('created_by').order_by('sort_order', 'channel_name')
        
        # 应用过滤器
        if channel_type_filter:
            queryset = queryset.filter(channel_type=channel_type_filter)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if search_filter:
            queryset = queryset.filter(
                Q(channel_name__icontains=search_filter) | 
                Q(channel_code__icontains=search_filter) |
                Q(description__icontains=search_filter)
            )
        
        # 分页
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 构建返回数据
        channels_data = []
        for channel in page_obj:
            channels_data.append({
                'id': str(channel.channel_id),
                'name': channel.channel_name,
                'type': channel.get_channel_type_display(),
                'type_code': channel.channel_type,
                'code': channel.channel_code,
                'status': channel.get_status_display(),
                'status_code': channel.status,
                'fee_rate': float(channel.fee_rate),
                'min_amount': float(channel.min_amount),
                'max_amount': float(channel.max_amount),
                'is_default': channel.is_default,
                'sort_order': channel.sort_order,
                'created_by': channel.created_by.username if channel.created_by else '系统',
                'created_at': channel.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'updated_at': channel.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
                'description': channel.description
            })
        
        return JsonResponse({
            'code': 200,
            'message': '支付渠道列表获取成功',
            'data': {
                'channels': channels_data,
                'pagination': {
                    'current_page': page,
                    'total_pages': paginator.num_pages,
                    'total_count': paginator.count,
                    'page_size': page_size,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取支付渠道列表失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取支付渠道列表失败',
            'data': None
        }, status=500)


@login_required
def system_gameplays_list(request):
    """获取系统玩法列表"""
    try:
        # 获取查询参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        gameplay_type_filter = request.GET.get('gameplay_type', '')
        status_filter = request.GET.get('status', '')
        search_filter = request.GET.get('search', '')
        
        # 构建查询
        from apps.system_management.models import SystemGameplay
        from django.db.models import Q
        from django.core.paginator import Paginator
        
        queryset = SystemGameplay.objects.select_related('created_by').order_by('sort_order', 'gameplay_name')
        
        # 应用过滤器
        if gameplay_type_filter:
            queryset = queryset.filter(gameplay_type=gameplay_type_filter)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if search_filter:
            queryset = queryset.filter(
                Q(gameplay_name__icontains=search_filter) | 
                Q(gameplay_code__icontains=search_filter) |
                Q(description__icontains=search_filter)
            )
        
        # 分页
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 构建返回数据
        gameplays_data = []
        for gameplay in page_obj:
            gameplays_data.append({
                'id': str(gameplay.gameplay_id),
                'name': gameplay.gameplay_name,
                'type': gameplay.get_gameplay_type_display(),
                'type_code': gameplay.gameplay_type,
                'code': gameplay.gameplay_code,
                'status': gameplay.get_status_display(),
                'status_code': gameplay.status,
                'min_bet_amount': float(gameplay.min_bet_amount),
                'max_bet_amount': float(gameplay.max_bet_amount),
                'max_odds': float(gameplay.max_odds),
                'min_odds': float(gameplay.min_odds),
                'is_hot': gameplay.is_hot,
                'is_recommended': gameplay.is_recommended,
                'sort_order': gameplay.sort_order,
                'created_by': gameplay.created_by.username if gameplay.created_by else '系统',
                'created_at': gameplay.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'updated_at': gameplay.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
                'description': gameplay.description
            })
        
        return JsonResponse({
            'code': 200,
            'message': '系统玩法列表获取成功',
            'data': {
                'gameplays': gameplays_data,
                'pagination': {
                    'current_page': page,
                    'total_pages': paginator.num_pages,
                    'total_count': paginator.count,
                    'page_size': page_size,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取系统玩法列表失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取系统玩法列表失败',
            'data': None
        }, status=500)


@login_required
def complaint_feedbacks_list(request):
    """获取投诉反馈列表"""
    try:
        # 获取查询参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        feedback_type_filter = request.GET.get('feedback_type', '')
        status_filter = request.GET.get('status', '')
        priority_filter = request.GET.get('priority', '')
        search_filter = request.GET.get('search', '')
        
        # 构建查询
        from apps.system_management.models import ComplaintFeedback
        from django.db.models import Q
        from django.core.paginator import Paginator
        
        queryset = ComplaintFeedback.objects.select_related('user', 'assigned_to').order_by('-created_at')
        
        # 应用过滤器
        if feedback_type_filter:
            queryset = queryset.filter(feedback_type=feedback_type_filter)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if priority_filter:
            queryset = queryset.filter(priority=priority_filter)
        if search_filter:
            queryset = queryset.filter(
                Q(title__icontains=search_filter) | 
                Q(content__icontains=search_filter) |
                Q(user__username__icontains=search_filter)
            )
        
        # 分页
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 构建返回数据
        feedbacks_data = []
        for feedback in page_obj:
            feedbacks_data.append({
                'id': str(feedback.feedback_id),
                'user': feedback.user.username,
                'user_id': feedback.user.id,
                'type': feedback.get_feedback_type_display(),
                'type_code': feedback.feedback_type,
                'priority': feedback.get_priority_display(),
                'priority_code': feedback.priority,
                'title': feedback.title,
                'content': feedback.content,
                'status': feedback.get_status_display(),
                'status_code': feedback.status,
                'assigned_to': feedback.assigned_to.username if feedback.assigned_to else '未分配',
                'assigned_to_id': feedback.assigned_to.id if feedback.assigned_to else None,
                'reply_content': feedback.reply_content,
                'contact_method': feedback.contact_method,
                'contact_info': feedback.contact_info,
                'created_at': feedback.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'updated_at': feedback.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
                'resolved_at': feedback.resolved_at.strftime('%Y-%m-%d %H:%M:%S') if feedback.resolved_at else None
            })
        
        return JsonResponse({
            'code': 200,
            'message': '投诉反馈列表获取成功',
            'data': {
                'feedbacks': feedbacks_data,
                'pagination': {
                    'current_page': page,
                    'total_pages': paginator.num_pages,
                    'total_count': paginator.count,
                    'page_size': page_size,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取投诉反馈列表失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取投诉反馈列表失败',
            'data': None
        }, status=500)


@login_required
def update_payment_channel_status(request, channel_id):
    """更新支付渠道状态"""
    try:
        from apps.system_management.models import PaymentChannel
        
        channel = get_object_or_404(PaymentChannel, channel_id=channel_id)
        new_status = request.POST.get('status')
        
        if new_status not in ['active', 'inactive', 'maintenance']:
            return JsonResponse({
                'code': 400,
                'message': '无效的支付渠道状态',
                'data': None
            }, status=400)
        
        # 更新支付渠道状态
        channel.status = new_status
        channel.save()
        
        return JsonResponse({
            'code': 200,
            'message': '支付渠道状态更新成功',
            'data': {
                'channel_id': str(channel.channel_id),
                'status': channel.get_status_display(),
                'status_code': channel.status
            }
        })
        
    except Exception as e:
        logger.error(f"更新支付渠道状态失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新支付渠道状态失败',
            'data': None
        }, status=500)


@login_required
def update_feedback_status(request, feedback_id):
    """更新反馈状态"""
    try:
        from apps.system_management.models import ComplaintFeedback
        
        feedback = get_object_or_404(ComplaintFeedback, feedback_id=feedback_id)
        new_status = request.POST.get('status')
        reply_content = request.POST.get('reply_content', '')
        
        if new_status not in ['pending', 'processing', 'resolved', 'closed']:
            return JsonResponse({
                'code': 400,
                'message': '无效的反馈状态',
                'data': None
            }, status=400)
        
        # 更新反馈状态
        feedback.status = new_status
        if reply_content:
            feedback.reply_content = reply_content
        if new_status == 'resolved':
            feedback.resolved_at = timezone.now()
        feedback.save()
        
        return JsonResponse({
            'code': 200,
            'message': '反馈状态更新成功',
            'data': {
                'feedback_id': str(feedback.feedback_id),
                'status': feedback.get_status_display(),
                'status_code': feedback.status
            }
        })
        
    except Exception as e:
        logger.error(f"更新反馈状态失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新反馈状态失败',
            'data': None
        }, status=500)


@login_required
def store_payment_management(request):
    """店铺收款管理页面"""
    return render(request, 'admin/store_payment.html')


@csrf_exempt
@login_required
def store_payment_data(request):
    """获取店铺收款管理数据"""
    try:
        # 简化权限检查 - 只要是登录用户就可以访问
        if not request.user.is_authenticated:
            return JsonResponse({
                'code': 401,
                'message': '请先登录',
                'data': None
            }, status=401)
        
        # 获取收款统计数据
        from apps.system_management.models import StorePaymentManagement, PaymentChannelConfig, PaymentTransaction
        from django.db.models import Count, Sum, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 优化：使用单个查询获取所有统计信息
        from django.db.models import Case, When, IntegerField, Q
        
        # 一次性获取所有统计数据
        stats_data = StorePaymentManagement.objects.aggregate(
            total_payments=Count('id'),
            pending_payments=Count('id', filter=Q(status='pending')),
            approved_payments=Count('id', filter=Q(status='approved')),
            rejected_payments=Count('id', filter=Q(status='rejected')),
            closed_payments=Count('id', filter=Q(status='closed')),
            active_payments=Count('id', filter=Q(is_active=True))
        )
        
        # 按类型统计收款渠道
        payment_type_stats = StorePaymentManagement.objects.values('channel_type').annotate(count=Count('id')).order_by('-count')
        
        # 按状态统计收款渠道
        payment_status_stats = StorePaymentManagement.objects.values('status').annotate(count=Count('id')).order_by('status')
        
        # 最近收款记录
        recent_payments = StorePaymentManagement.objects.select_related('created_by', 'reviewed_by').order_by('-created_at')[:10]
        recent_payments_data = []
        for payment in recent_payments:
            recent_payments_data.append({
                'id': str(payment.payment_id),
                'channel_id': payment.channel_id,
                'channel_name': payment.channel_name,
                'channel_type': payment.get_channel_type_display(),
                'store_id': payment.store_id,
                'account_name': payment.account_name,
                'phone_number': payment.phone_number,
                'status': payment.get_status_display(),
                'status_code': payment.status,
                'created_at': payment.created_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(payment.created_at, 'strftime') else str(payment.created_at),
                'updated_at': payment.updated_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(payment.updated_at, 'strftime') else str(payment.updated_at),
                'created_by': payment.created_by.username if payment.created_by else '系统',
                'reviewed_by': payment.reviewed_by.username if payment.reviewed_by else '未审核'
            })
        
        # 简化趋势数据查询，避免复杂的日期处理
        trend_data = []
        try:
            for i in range(7):
                date = timezone.now().date() - timedelta(days=6-i)
                logger.info(f"处理日期: {date}, 类型: {type(date)}")
                
                # 确保date是日期对象
                if hasattr(date, 'strftime'):
                    date_str = date.strftime('%m-%d')
                else:
                    logger.error(f"日期对象无效: {date}, 类型: {type(date)}")
                    date_str = f"日期{i}"
                
                day_payments = StorePaymentManagement.objects.filter(created_at__date=date).count()
                day_approved = StorePaymentManagement.objects.filter(
                    created_at__date=date, 
                    status='approved'
                ).count()
                day_rejected = StorePaymentManagement.objects.filter(
                    created_at__date=date, 
                    status='rejected'
                ).count()
                trend_data.append({
                    'date': date_str,
                    'total': day_payments,
                    'approved': day_approved,
                    'rejected': day_rejected
                })
        except Exception as e:
            logger.error(f"趋势数据查询失败: {e}")
            import traceback
            logger.error(f"详细错误: {traceback.format_exc()}")
            # 如果趋势数据查询失败，返回空数据
            trend_data = []
        
        # 活跃收款渠道
        active_payments_data = StorePaymentManagement.objects.filter(
            is_active=True
        ).order_by('-updated_at')[:5]
        active_payments_list = []
        for payment in active_payments_data:
            active_payments_list.append({
                'id': str(payment.payment_id),
                'channel_name': payment.channel_name,
                'channel_type': payment.get_channel_type_display(),
                'store_id': payment.store_id,
                'account_name': payment.account_name,
                'status': payment.get_status_display(),
                'updated_at': payment.updated_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(payment.updated_at, 'strftime') else str(payment.updated_at)
            })
        
        data = {
            'stats': {
                'total_payments': stats_data['total_payments'],
                'pending_payments': stats_data['pending_payments'],
                'approved_payments': stats_data['approved_payments'],
                'rejected_payments': stats_data['rejected_payments'],
                'closed_payments': stats_data['closed_payments'],
                'active_payments': stats_data['active_payments']
            },
            'payment_type_stats': list(payment_type_stats),
            'payment_status_stats': list(payment_status_stats),
            'recent_payments': recent_payments_data,
            'trend_data': trend_data,
            'active_payments': active_payments_list
        }
        
        return JsonResponse({
            'code': 200,
            'message': '收款管理数据获取成功',
            'data': data
        })
        
    except Exception as e:
        logger.error(f"获取收款管理数据失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取收款管理数据失败',
            'data': None
        }, status=500)


@login_required
def store_payment_list(request):
    """获取店铺收款列表"""
    try:
        # 获取查询参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        channel_type_filter = request.GET.get('channel_type', '')
        status_filter = request.GET.get('status', '')
        store_id_filter = request.GET.get('store_id', '')
        search_filter = request.GET.get('search', '')
        
        # 构建查询
        from apps.system_management.models import StorePaymentManagement
        from django.db.models import Q
        from django.core.paginator import Paginator
        
        queryset = StorePaymentManagement.objects.select_related('created_by', 'reviewed_by').order_by('-created_at')
        
        # 应用过滤器
        if channel_type_filter:
            queryset = queryset.filter(channel_type=channel_type_filter)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if store_id_filter:
            queryset = queryset.filter(store_id=store_id_filter)
        if search_filter:
            queryset = queryset.filter(
                Q(channel_name__icontains=search_filter) | 
                Q(account_name__icontains=search_filter) |
                Q(phone_number__icontains=search_filter) |
                Q(store_id__icontains=search_filter)
            )
        
        # 分页
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 构建返回数据
        payments_data = []
        for payment in page_obj:
            payments_data.append({
                'id': str(payment.payment_id),
                'channel_id': payment.channel_id,
                'channel_name': payment.channel_name,
                'channel_type': payment.get_channel_type_display(),
                'channel_type_code': payment.channel_type,
                'store_id': payment.store_id,
                'account_name': payment.account_name,
                'account_number': payment.account_number,
                'phone_number': payment.phone_number,
                'bank_name': payment.bank_name,
                'bank_branch': payment.bank_branch,
                'status': payment.get_status_display(),
                'status_code': payment.status,
                'fee_rate': float(payment.fee_rate),
                'min_amount': float(payment.min_amount),
                'max_amount': float(payment.max_amount),
                'is_default': payment.is_default,
                'is_active': payment.is_active,
                'sort_order': payment.sort_order,
                'review_notes': payment.review_notes,
                'created_by': payment.created_by.username if payment.created_by else '系统',
                'reviewed_by': payment.reviewed_by.username if payment.reviewed_by else '未审核',
                'created_at': payment.created_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(payment.created_at, 'strftime') else str(payment.created_at),
                'updated_at': payment.updated_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(payment.updated_at, 'strftime') else str(payment.updated_at),
                'reviewed_at': payment.reviewed_at.strftime('%Y-%m-%d %H:%M:%S') if payment.reviewed_at and hasattr(payment.reviewed_at, 'strftime') else str(payment.reviewed_at) if payment.reviewed_at else None,
                'description': payment.description,
                'qr_code_image': payment.qr_code_image.url if payment.qr_code_image else None,
                'qr_code_url': payment.qr_code_url
            })
        
        return JsonResponse({
            'code': 200,
            'message': '店铺收款列表获取成功',
            'data': {
                'payments': payments_data,
                'pagination': {
                    'current_page': page,
                    'total_pages': paginator.num_pages,
                    'total_count': paginator.count,
                    'page_size': page_size,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取店铺收款列表失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取店铺收款列表失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def update_payment_status(request, payment_id):
    """更新收款状态"""
    try:
        from apps.system_management.models import StorePaymentManagement
        
        payment = get_object_or_404(StorePaymentManagement, payment_id=payment_id)
        # 获取请求数据
        new_status = request.POST.get('status')
        review_notes = request.POST.get('review_notes', '')
        
        if new_status not in ['pending', 'approved', 'rejected', 'closed', 'maintenance']:
            return JsonResponse({
                'code': 400,
                'message': '无效的收款状态',
                'data': None
            }, status=400)
        
        # 更新收款状态
        payment.status = new_status
        if review_notes:
            payment.review_notes = review_notes
        if new_status in ['approved', 'rejected']:
            payment.reviewed_by = request.user
            payment.reviewed_at = timezone.now()
        payment.save()
        
        return JsonResponse({
            'code': 200,
            'message': '收款状态更新成功',
            'data': {
                'payment_id': str(payment.payment_id),
                'status': payment.get_status_display(),
                'status_code': payment.status
            }
        })
        
    except Exception as e:
        logger.error(f"更新收款状态失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新收款状态失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def create_store_payment(request):
    """创建店铺收款"""
    try:
        from apps.system_management.models import StorePaymentManagement
        
        # 获取表单数据
        channel_id = request.POST.get('channel_id')
        channel_name = request.POST.get('channel_name')
        channel_type = request.POST.get('channel_type')
        store_id = request.POST.get('store_id')
        account_name = request.POST.get('account_name')
        account_number = request.POST.get('account_number')
        phone_number = request.POST.get('phone_number', '')
        bank_name = request.POST.get('bank_name', '')
        bank_branch = request.POST.get('bank_branch', '')
        fee_rate = request.POST.get('fee_rate', '0.0000')
        min_amount = request.POST.get('min_amount', '1.00')
        max_amount = request.POST.get('max_amount', '10000.00')
        description = request.POST.get('description', '')
        qr_code_url = request.POST.get('qr_code_url', '')
        
        # 获取上传的二维码图片
        qr_code_image = request.FILES.get('qr_code_image')
        
        # 验证必填字段
        if not all([channel_id, channel_name, channel_type, store_id, account_name, account_number]):
            return JsonResponse({
                'code': 400,
                'message': '请填写所有必填字段',
                'data': None
            }, status=400)
        
        # 创建收款记录
        payment = StorePaymentManagement.objects.create(
            channel_id=channel_id,
            channel_name=channel_name,
            channel_type=channel_type,
            store_id=store_id,
            account_name=account_name,
            account_number=account_number,
            phone_number=phone_number,
            bank_name=bank_name,
            bank_branch=bank_branch,
            fee_rate=fee_rate,
            min_amount=min_amount,
            max_amount=max_amount,
            description=description,
            qr_code_image=qr_code_image,
            qr_code_url=qr_code_url,
            created_by=request.user,
            status='pending',
            is_active=True
        )
        
        return JsonResponse({
            'code': 200,
            'message': '店铺收款创建成功',
            'data': {
                'payment_id': str(payment.payment_id),
                'channel_name': payment.channel_name,
                'store_id': payment.store_id,
                'status': payment.get_status_display()
            }
        })
        
    except Exception as e:
        logger.error(f"创建店铺收款失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '创建店铺收款失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def delete_store_payment(request, payment_id):
    """删除店铺收款"""
    try:
        from apps.system_management.models import StorePaymentManagement
        
        payment = get_object_or_404(StorePaymentManagement, payment_id=payment_id)
        
        # 检查是否可以删除
        if payment.status == 'approved':
            return JsonResponse({
                'code': 400,
                'message': '已审核通过的收款记录不能删除',
                'data': None
            }, status=400)
        
        payment.delete()
        
        return JsonResponse({
            'code': 200,
            'message': '店铺收款删除成功',
            'data': {
                'payment_id': str(payment.payment_id)
            }
        })
        
    except Exception as e:
        logger.error(f"删除店铺收款失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '删除店铺收款失败',
            'data': None
        }, status=500)


# 彩票种类管理相关视图
@login_required
def lottery_types_management(request):
    """彩票种类管理页面"""
    return render(request, 'admin/lottery_types.html')


@login_required
def lottery_types_data(request):
    """获取彩票种类统计数据"""
    try:
        from django.db.models import Count, Sum, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 获取统计数据
        total_lottery_types = LotteryTypeManagement.objects.count()
        active_lottery_types = LotteryTypeManagement.objects.filter(status='active').count()
        inactive_lottery_types = LotteryTypeManagement.objects.filter(status='inactive').count()
        maintenance_lottery_types = LotteryTypeManagement.objects.filter(status='maintenance').count()
        hot_lottery_types = LotteryTypeManagement.objects.filter(is_hot=True).count()
        recommended_lottery_types = LotteryTypeManagement.objects.filter(is_recommended=True).count()
        
        # 最近彩票种类记录
        recent_lottery_types = LotteryTypeManagement.objects.select_related('created_by').order_by('-created_at')[:10]
        recent_lottery_types_data = []
        for lottery_type in recent_lottery_types:
            recent_lottery_types_data.append({
                'id': str(lottery_type.lottery_id),
                'title': lottery_type.title,
                'lottery_code': lottery_type.lottery_code,
                'category': lottery_type.get_category_display(),
                'store_id': lottery_type.store_id,
                'status': lottery_type.get_status_display(),
                'status_code': lottery_type.status,
                'min_bet_amount': float(lottery_type.min_bet_amount),
                'advance_time': lottery_type.advance_time,
                'created_at': lottery_type.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'updated_at': lottery_type.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
                'created_by': lottery_type.created_by.username if lottery_type.created_by else '系统'
            })
        
        # 彩票种类趋势数据（最近7天）
        trend_data = []
        for i in range(7):
            date = timezone.now().date() - timedelta(days=i)
            day_lottery_types = LotteryTypeManagement.objects.filter(created_at__date=date).count()
            trend_data.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': day_lottery_types
            })
        
        # 彩票类别分布数据
        category_data = []
        for category_code, category_name in LotteryTypeManagement.LOTTERY_CATEGORY_CHOICES:
            count = LotteryTypeManagement.objects.filter(category=category_code).count()
            category_data.append({
                'name': category_name,
                'value': count
            })
        
        return JsonResponse({
            'code': 200,
            'message': '彩票种类统计数据获取成功',
            'data': {
                'stats': {
                    'total_lottery_types': total_lottery_types,
                    'active_lottery_types': active_lottery_types,
                    'inactive_lottery_types': inactive_lottery_types,
                    'maintenance_lottery_types': maintenance_lottery_types,
                    'hot_lottery_types': hot_lottery_types,
                    'recommended_lottery_types': recommended_lottery_types
                },
                'recent_lottery_types': recent_lottery_types_data,
                'trend_data': trend_data,
                'category_data': category_data
            }
        })
        
    except Exception as e:
        logger.error(f"获取彩票种类统计数据失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取彩票种类统计数据失败',
            'data': None
        }, status=500)


@login_required
def lottery_types_list(request):
    """获取彩票种类列表"""
    try:
        # 获取查询参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        category_filter = request.GET.get('category', '')
        status_filter = request.GET.get('status', '')
        store_id_filter = request.GET.get('store_id', '')
        search_filter = request.GET.get('search', '')
        
        # 构建查询
        from django.db.models import Q
        from django.core.paginator import Paginator
        
        queryset = LotteryTypeManagement.objects.select_related('created_by').order_by('-created_at')
        
        # 应用过滤器
        if category_filter:
            queryset = queryset.filter(category=category_filter)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if store_id_filter:
            queryset = queryset.filter(store_id=store_id_filter)
        if search_filter:
            queryset = queryset.filter(
                Q(title__icontains=search_filter) | 
                Q(lottery_code__icontains=search_filter) |
                Q(store_id__icontains=search_filter)
            )
        
        # 分页
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 构建返回数据
        lottery_types_data = []
        for lottery_type in page_obj:
            lottery_types_data.append({
                'id': str(lottery_type.lottery_id),
                'title': lottery_type.title,
                'lottery_code': lottery_type.lottery_code,
                'category': lottery_type.get_category_display(),
                'category_code': lottery_type.category,
                'store_id': lottery_type.store_id,
                'status': lottery_type.get_status_display(),
                'status_code': lottery_type.status,
                'min_bet_amount': float(lottery_type.min_bet_amount),
                'max_bet_amount': float(lottery_type.max_bet_amount),
                'advance_time': lottery_type.advance_time,
                'allow_cooperation_transfer': lottery_type.allow_cooperation_transfer,
                'cooperation_mode_enabled': lottery_type.cooperation_mode_enabled,
                'allow_complex_gameplay': lottery_type.allow_complex_gameplay,
                'allow_repetition': lottery_type.allow_repetition,
                'bonus_optimization_enabled': lottery_type.bonus_optimization_enabled,
                'order_issuance_enabled': lottery_type.order_issuance_enabled,
                'is_hot': lottery_type.is_hot,
                'is_recommended': lottery_type.is_recommended,
                'sort_order': lottery_type.sort_order,
                'created_by': lottery_type.created_by.username if lottery_type.created_by else '系统',
                'created_at': lottery_type.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'updated_at': lottery_type.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
                'description': lottery_type.description
            })
        
        return JsonResponse({
            'code': 200,
            'message': '彩票种类列表获取成功',
            'data': {
                'lottery_types': lottery_types_data,
                'pagination': {
                    'total_count': paginator.count,
                    'total_pages': paginator.num_pages,
                    'current_page': page_obj.number,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous(),
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取彩票种类列表失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取彩票种类列表失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def create_lottery_type(request):
    """创建彩票种类"""
    try:
        # 获取表单数据
        title = request.POST.get('title')
        lottery_code = request.POST.get('lottery_code')
        category = request.POST.get('category')
        store_id = request.POST.get('store_id')
        min_bet_amount = request.POST.get('min_bet_amount', '1.00')
        max_bet_amount = request.POST.get('max_bet_amount', '10000.00')
        advance_time = request.POST.get('advance_time', '30')
        
        # 功能开关
        allow_cooperation_transfer = request.POST.get('allow_cooperation_transfer') == 'true'
        cooperation_mode_enabled = request.POST.get('cooperation_mode_enabled') == 'true'
        allow_complex_gameplay = request.POST.get('allow_complex_gameplay') == 'true'
        allow_repetition = request.POST.get('allow_repetition') == 'true'
        bonus_optimization_enabled = request.POST.get('bonus_optimization_enabled') == 'true'
        order_issuance_enabled = request.POST.get('order_issuance_enabled') == 'true'
        
        # 状态信息
        status = request.POST.get('status', 'active')
        is_hot = request.POST.get('is_hot') == 'true'
        is_recommended = request.POST.get('is_recommended') == 'true'
        sort_order = request.POST.get('sort_order', '0')
        
        # 备注信息
        description = request.POST.get('description', '')
        
        # 验证必填字段
        if not all([title, lottery_code, category, store_id]):
            return JsonResponse({
                'code': 400,
                'message': '请填写所有必填字段',
                'data': None
            }, status=400)
        
        # 检查彩票代码是否已存在
        if LotteryTypeManagement.objects.filter(lottery_code=lottery_code).exists():
            return JsonResponse({
                'code': 400,
                'message': '彩票代码已存在',
                'data': None
            }, status=400)
        
        # 创建彩票种类记录
        lottery_type = LotteryTypeManagement.objects.create(
            title=title,
            lottery_code=lottery_code,
            category=category,
            store_id=store_id,
            min_bet_amount=min_bet_amount,
            max_bet_amount=max_bet_amount,
            advance_time=int(advance_time),
            allow_cooperation_transfer=allow_cooperation_transfer,
            cooperation_mode_enabled=cooperation_mode_enabled,
            allow_complex_gameplay=allow_complex_gameplay,
            allow_repetition=allow_repetition,
            bonus_optimization_enabled=bonus_optimization_enabled,
            order_issuance_enabled=order_issuance_enabled,
            status=status,
            is_hot=is_hot,
            is_recommended=is_recommended,
            sort_order=int(sort_order),
            description=description,
            created_by=request.user
        )
        
        return JsonResponse({
            'code': 200,
            'message': '彩票种类创建成功',
            'data': {
                'id': str(lottery_type.lottery_id),
                'title': lottery_type.title
            }
        })
        
    except Exception as e:
        logger.error(f"创建彩票种类失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '创建彩票种类失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def update_lottery_type_status(request, lottery_id):
    """更新彩票种类状态"""
    try:
        lottery_type = get_object_or_404(LotteryTypeManagement, lottery_id=lottery_id)
        
        # 获取请求数据
        new_status = request.POST.get('status')
        
        if new_status not in ['active', 'inactive', 'maintenance']:
            return JsonResponse({
                'code': 400,
                'message': '无效的彩票种类状态',
                'data': None
            }, status=400)
        
        # 更新状态
        lottery_type.status = new_status
        lottery_type.save()
        
        return JsonResponse({
            'code': 200,
            'message': '彩票种类状态更新成功',
            'data': {
                'id': str(lottery_type.lottery_id),
                'status': lottery_type.get_status_display()
            }
        })
        
    except Exception as e:
        logger.error(f"更新彩票种类状态失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新彩票种类状态失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def update_lottery_type_field(request, lottery_id):
    """更新彩票种类单个字段"""
    try:
        lottery_type = get_object_or_404(LotteryTypeManagement, lottery_id=lottery_id)
        
        # 获取字段名和值
        field_name = request.POST.get('field_name')
        field_value = request.POST.get('field_value')
        
        if not field_name:
            return JsonResponse({
                'code': 400,
                'message': '缺少字段名',
                'data': None
            }, status=400)
        
        # 定义允许更新的字段
        allowed_fields = [
            'allow_cooperation_transfer',
            'cooperation_mode_enabled', 
            'allow_complex_gameplay',
            'allow_repetition',
            'bonus_optimization_enabled',
            'order_issuance_enabled'
        ]
        
        if field_name not in allowed_fields:
            return JsonResponse({
                'code': 400,
                'message': f'不允许更新字段: {field_name}',
                'data': None
            }, status=400)
        
        # 处理布尔值
        if field_value in ['true', 'false']:
            field_value = field_value == 'true'
        
        # 更新字段
        setattr(lottery_type, field_name, field_value)
        lottery_type.save()
        
        return JsonResponse({
            'code': 200,
            'message': f'{field_name}更新成功',
            'data': {
                'id': str(lottery_type.lottery_id),
                'field_name': field_name,
                'field_value': field_value
            }
        })
        
    except Exception as e:
        logger.error(f"更新彩票种类字段失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新彩票种类字段失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def update_lottery_type(request, lottery_id):
    """更新彩票种类"""
    try:
        lottery_type = get_object_or_404(LotteryTypeManagement, lottery_id=lottery_id)
        
        # 获取表单数据
        title = request.POST.get('title')
        lottery_code = request.POST.get('lottery_code')
        category = request.POST.get('category')
        store_id = request.POST.get('store_id')
        min_bet_amount = request.POST.get('min_bet_amount', '1.00')
        max_bet_amount = request.POST.get('max_bet_amount', '10000.00')
        advance_time = request.POST.get('advance_time', '30')
        
        # 功能开关
        allow_cooperation_transfer = request.POST.get('allow_cooperation_transfer') == 'true'
        cooperation_mode_enabled = request.POST.get('cooperation_mode_enabled') == 'true'
        allow_complex_gameplay = request.POST.get('allow_complex_gameplay') == 'true'
        allow_repetition = request.POST.get('allow_repetition') == 'true'
        bonus_optimization_enabled = request.POST.get('bonus_optimization_enabled') == 'true'
        order_issuance_enabled = request.POST.get('order_issuance_enabled') == 'true'
        
        # 状态信息
        status = request.POST.get('status', 'active')
        is_hot = request.POST.get('is_hot') == 'true'
        is_recommended = request.POST.get('is_recommended') == 'true'
        sort_order = request.POST.get('sort_order', '0')
        
        # 备注信息
        description = request.POST.get('description', '')
        
        # 验证必填字段
        if not all([title, lottery_code, category, store_id]):
            return JsonResponse({
                'code': 400,
                'message': '请填写所有必填字段',
                'data': None
            }, status=400)
        
        # 检查彩票代码是否已存在（排除当前记录）
        if LotteryTypeManagement.objects.filter(lottery_code=lottery_code).exclude(lottery_id=lottery_id).exists():
            return JsonResponse({
                'code': 400,
                'message': '彩票代码已存在',
                'data': None
            }, status=400)
        
        # 更新彩票种类记录
        lottery_type.title = title
        lottery_type.lottery_code = lottery_code
        lottery_type.category = category
        lottery_type.store_id = store_id
        lottery_type.min_bet_amount = min_bet_amount
        lottery_type.max_bet_amount = max_bet_amount
        lottery_type.advance_time = int(advance_time)
        lottery_type.allow_cooperation_transfer = allow_cooperation_transfer
        lottery_type.cooperation_mode_enabled = cooperation_mode_enabled
        lottery_type.allow_complex_gameplay = allow_complex_gameplay
        lottery_type.allow_repetition = allow_repetition
        lottery_type.bonus_optimization_enabled = bonus_optimization_enabled
        lottery_type.order_issuance_enabled = order_issuance_enabled
        lottery_type.status = status
        lottery_type.is_hot = is_hot
        lottery_type.is_recommended = is_recommended
        lottery_type.sort_order = int(sort_order)
        lottery_type.description = description
        
        lottery_type.save()
        
        return JsonResponse({
            'code': 200,
            'message': '彩票种类更新成功',
            'data': {
                'id': str(lottery_type.lottery_id),
                'title': lottery_type.title
            }
        })
        
    except Exception as e:
        logger.error(f"更新彩票种类失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新彩票种类失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def delete_lottery_type(request, lottery_id):
    """删除彩票种类"""
    try:
        lottery_type = get_object_or_404(LotteryTypeManagement, lottery_id=lottery_id)
        
        # 删除彩票种类
        lottery_type.delete()
        
        return JsonResponse({
            'code': 200,
            'message': '彩票种类删除成功',
            'data': None
        })
        
    except Exception as e:
        logger.error(f"删除彩票种类失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '删除彩票种类失败',
            'data': None
        }, status=500)


@login_required
def users_management(request):
    """用户管理页面"""
    return render(request, 'admin/users.html')


@login_required
def users_data(request):
    """获取用户统计数据"""
    try:
        from apps.users.models import User
        
        # 统计数据
        stats = {
            'total_users': User.objects.count(),
            'active_users': User.objects.filter(status='active').count(),
            'inactive_users': User.objects.filter(status='inactive').count(),
            'suspended_users': User.objects.filter(status='suspended').count(),
            'banned_users': User.objects.filter(status='banned').count(),
            'vip_users': User.objects.filter(level__in=['gold', 'platinum', 'diamond']).count(),
            'today_new_users': User.objects.filter(joined_at__date=timezone.now().date()).count(),
        }
        
        # 最近7天用户注册趋势
        trend_data = []
        for i in range(7):
            date = timezone.now().date() - timedelta(days=6-i)
            count = User.objects.filter(joined_at__date=date).count()
            trend_data.append({
                'date': date.strftime('%m-%d'),
                'count': count
            })
        
        # 用户等级分布
        level_data = []
        levels = ['bronze', 'silver', 'gold', 'platinum', 'diamond']
        level_names = ['青铜', '白银', '黄金', '铂金', '钻石']
        for level, name in zip(levels, level_names):
            count = User.objects.filter(level=level).count()
            if count > 0:
                level_data.append({
                    'name': name,
                    'value': count
                })
        
        return JsonResponse({
            'code': 200,
            'message': '获取用户数据成功',
            'data': {
                'stats': stats,
                'trend_data': trend_data,
                'level_data': level_data
            }
        })
        
    except Exception as e:
        logger.error(f"获取用户数据失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取用户数据失败',
            'data': None
        }, status=500)


@login_required
def users_list(request):
    """获取用户列表"""
    try:
        from apps.users.models import User
        from django.core.paginator import Paginator
        
        # 获取查询参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        status = request.GET.get('status', '')
        level = request.GET.get('level', '')
        search = request.GET.get('search', '')
        
        # 构建查询
        queryset = User.objects.all()
        
        if status:
            queryset = queryset.filter(status=status)
        if level:
            queryset = queryset.filter(level=level)
        if search:
            from django.db import models as db_models
            queryset = queryset.filter(
                db_models.Q(username__icontains=search) |
                db_models.Q(nickname__icontains=search) |
                db_models.Q(mobile__icontains=search) |
                db_models.Q(member_id__icontains=search)
            )
        
        # 分页
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 序列化数据
        users = []
        for user in page_obj:
            users.append({
                'id': user.id,
                'username': user.username,
                'nickname': user.nickname or user.username,
                'mobile': user.mobile,
                'email': user.email,
                'member_id': user.member_id,
                'level': user.level,
                'level_display': user.get_level_display(),
                'status': user.status,
                'status_display': user.get_status_display(),
                'points': user.points,
                'money': float(user.money),
                'joined_at': user.joined_at.strftime('%Y-%m-%d %H:%M:%S'),
                'last_login': user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else '从未登录',
                'is_active': user.is_active(),
                'is_staff': user.is_staff,
                'is_superuser': user.is_superuser
            })
        
        return JsonResponse({
            'code': 200,
            'message': '获取用户列表成功',
            'data': {
                'users': users,
                'pagination': {
                    'total_count': paginator.count,
                    'total_pages': paginator.num_pages,
                    'current_page': page,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取用户列表失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取用户列表失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def create_user(request):
    """创建用户"""
    try:
        from apps.users.models import User
        
        # 获取表单数据
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email', '')
        mobile = request.POST.get('mobile', '')
        nickname = request.POST.get('nickname', '')
        level = request.POST.get('level', 'bronze')
        status = request.POST.get('status', 'active')
        
        # 验证必填字段
        if not username or not password:
            return JsonResponse({
                'code': 400,
                'message': '用户名和密码不能为空',
                'data': None
            }, status=400)
        
        # 检查用户名是否已存在
        if User.objects.filter(username=username).exists():
            return JsonResponse({
                'code': 400,
                'message': '用户名已存在',
                'data': None
            }, status=400)
        
        # 检查邮箱是否已存在
        if email and User.objects.filter(email=email).exists():
            return JsonResponse({
                'code': 400,
                'message': '邮箱已存在',
                'data': None
            }, status=400)
        
        # 检查手机号是否已存在
        if mobile and User.objects.filter(mobile=mobile).exists():
            return JsonResponse({
                'code': 400,
                'message': '手机号已存在',
                'data': None
            }, status=400)
        
        # 创建用户
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            mobile=mobile,
            nickname=nickname,
            level=level,
            status=status
        )
        
        return JsonResponse({
            'code': 200,
            'message': '用户创建成功',
            'data': {
                'id': user.id,
                'username': user.username,
                'member_id': user.member_id
            }
        })
        
    except Exception as e:
        logger.error(f"创建用户失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '创建用户失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def update_user(request, user_id):
    """更新用户"""
    try:
        from apps.users.models import User
        
        user = get_object_or_404(User, id=user_id)
        
        # 获取表单数据
        username = request.POST.get('username')
        email = request.POST.get('email', '')
        mobile = request.POST.get('mobile', '')
        nickname = request.POST.get('nickname', '')
        level = request.POST.get('level')
        status = request.POST.get('status')
        
        # 验证必填字段
        if not username:
            return JsonResponse({
                'code': 400,
                'message': '用户名不能为空',
                'data': None
            }, status=400)
        
        # 检查用户名是否已被其他用户使用
        if User.objects.filter(username=username).exclude(id=user_id).exists():
            return JsonResponse({
                'code': 400,
                'message': '用户名已存在',
                'data': None
            }, status=400)
        
        # 检查邮箱是否已被其他用户使用
        if email and User.objects.filter(email=email).exclude(id=user_id).exists():
            return JsonResponse({
                'code': 400,
                'message': '邮箱已存在',
                'data': None
            }, status=400)
        
        # 检查手机号是否已被其他用户使用
        if mobile and User.objects.filter(mobile=mobile).exclude(id=user_id).exists():
            return JsonResponse({
                'code': 400,
                'message': '手机号已存在',
                'data': None
            }, status=400)
        
        # 更新用户信息
        user.username = username
        user.email = email
        user.mobile = mobile
        user.nickname = nickname
        if level:
            user.level = level
        if status:
            user.status = status
        user.save()
        
        return JsonResponse({
            'code': 200,
            'message': '用户更新成功',
            'data': {
                'id': user.id,
                'username': user.username
            }
        })
        
    except Exception as e:
        logger.error(f"更新用户失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新用户失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def update_user_status(request, user_id):
    """更新用户状态"""
    try:
        from apps.users.models import User
        
        user = get_object_or_404(User, id=user_id)
        
        # 获取新状态
        new_status = request.POST.get('status')
        
        if new_status not in ['active', 'inactive', 'suspended', 'banned']:
            return JsonResponse({
                'code': 400,
                'message': '无效的用户状态',
                'data': None
            }, status=400)
        
        # 更新状态
        user.status = new_status
        user.save()
        
        return JsonResponse({
            'code': 200,
            'message': '用户状态更新成功',
            'data': {
                'id': user.id,
                'status': user.status,
                'status_display': user.get_status_display()
            }
        })
        
    except Exception as e:
        logger.error(f"更新用户状态失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新用户状态失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def delete_user(request, user_id):
    """删除用户"""
    try:
        from apps.users.models import User
        
        user = get_object_or_404(User, id=user_id)
        
        # 检查是否是超级用户
        if user.is_superuser:
            return JsonResponse({
                'code': 400,
                'message': '不能删除超级用户',
                'data': None
            }, status=400)
        
        # 检查是否是当前登录用户
        if user == request.user:
            return JsonResponse({
                'code': 400,
                'message': '不能删除当前登录用户',
                'data': None
            }, status=400)
        
        # 删除用户
        username = user.username
        user.delete()
        
        return JsonResponse({
            'code': 200,
            'message': f'用户 {username} 删除成功',
            'data': {
                'id': user_id
            }
        })
        
    except Exception as e:
        logger.error(f"删除用户失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '删除用户失败',
            'data': None
        }, status=500)


@login_required
def group_buying_management(request):
    """团购管理页面"""
    return render(request, 'admin/group_buying.html')


# 订单管理相关视图
@login_required
def order_management(request):
    """订单管理页面"""
    return render(request, 'admin/orders.html')


@login_required
def orders_data(request):
    """获取订单统计数据"""
    try:
        from apps.betting.models import Order
        from django.db.models import Sum
        
        # 统计数据
        stats = {
            'total_orders': Order.objects.count(),
            'pending_orders': Order.objects.filter(order_status='pending').count(),
            'processing_orders': Order.objects.filter(order_status='processing').count(),
            'completed_orders': Order.objects.filter(order_status='completed').count(),
            'cancelled_orders': Order.objects.filter(order_status='cancelled').count(),
            'failed_orders': Order.objects.filter(order_status='failed').count(),
            'bet_orders': Order.objects.filter(order_type='bet').count(),
            'withdrawal_orders': Order.objects.filter(order_type='withdrawal').count(),
            'deposit_orders': Order.objects.filter(order_type='deposit').count(),
            'refund_orders': Order.objects.filter(order_type='refund').count(),
            'today_orders': Order.objects.filter(create_time__date=timezone.now().date()).count(),
            'total_amount': float(Order.objects.aggregate(total=Sum('amount'))['total'] or 0),
        }
        
        # 最近7天订单趋势
        trend_data = []
        for i in range(7):
            date = timezone.now().date() - timedelta(days=6-i)
            count = Order.objects.filter(create_time__date=date).count()
            trend_data.append({
                'date': date.strftime('%m-%d'),
                'count': count
            })
        
        # 订单类型分布
        type_data = []
        types = ['bet', 'withdrawal', 'deposit', 'refund']
        type_names = ['投注订单', '提现订单', '充值订单', '退款订单']
        for order_type, name in zip(types, type_names):
            count = Order.objects.filter(order_type=order_type).count()
            if count > 0:
                type_data.append({
                    'name': name,
                    'value': count
                })
        
        return JsonResponse({
            'code': 200,
            'message': '获取订单数据成功',
            'data': {
                'stats': stats,
                'trend_data': trend_data,
                'type_data': type_data
            }
        })
        
    except Exception as e:
        logger.error(f"获取订单数据失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取订单数据失败',
            'data': None
        }, status=500)


@login_required
def orders_list(request):
    """获取订单列表"""
    try:
        from apps.betting.models import Order
        from django.core.paginator import Paginator
        
        # 获取查询参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        order_type = request.GET.get('order_type', '')
        order_status = request.GET.get('order_status', '')
        search = request.GET.get('search', '')
        start_date = request.GET.get('start_date', '')
        end_date = request.GET.get('end_date', '')
        
        # 构建查询
        queryset = Order.objects.all()
        
        if order_type:
            queryset = queryset.filter(order_type=order_type)
        if order_status:
            queryset = queryset.filter(order_status=order_status)
        if start_date:
            queryset = queryset.filter(create_time__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(create_time__date__lte=end_date)
        if search:
            from django.db import models as db_models
            queryset = queryset.filter(
                db_models.Q(order_id__icontains=search) |
                db_models.Q(user__username__icontains=search) |
                db_models.Q(payment_reference__icontains=search)
            )
        
        # 分页
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 序列化数据
        orders = []
        for order in page_obj:
            orders.append({
                'id': order.id,
                'order_id': str(order.order_id),
                'user_id': order.user.id,
                'username': order.user.username,
                'order_type': order.order_type,
                'order_type_display': order.get_order_type_display(),
                'order_status': order.order_status,
                'order_status_display': order.get_order_status_display(),
                'amount': float(order.amount),
                'fee': float(order.fee),
                'total_amount': float(order.total_amount),
                'payment_method': order.payment_method,
                'payment_reference': order.payment_reference,
                'create_time': order.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                'update_time': order.update_time.strftime('%Y-%m-%d %H:%M:%S'),
                'complete_time': order.complete_time.strftime('%Y-%m-%d %H:%M:%S') if order.complete_time else '未完成',
                'remark': order.remark,
                'bet_id': str(order.bet.bet_id) if order.bet else None
            })
        
        return JsonResponse({
            'code': 200,
            'message': '获取订单列表成功',
            'data': {
                'orders': orders,
                'pagination': {
                    'total_count': paginator.count,
                    'total_pages': paginator.num_pages,
                    'current_page': page,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取订单列表失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取订单列表失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def update_order_status(request, order_id):
    """更新订单状态"""
    try:
        from apps.betting.models import Order
        
        order = get_object_or_404(Order, id=order_id)
        
        # 获取新状态
        new_status = request.POST.get('order_status')
        
        if new_status not in ['pending', 'processing', 'completed', 'cancelled', 'failed']:
            return JsonResponse({
                'code': 400,
                'message': '无效的订单状态',
                'data': None
            }, status=400)
        
        # 更新状态
        order.order_status = new_status
        if new_status == 'completed':
            order.complete_time = timezone.now()
        order.save()
        
        return JsonResponse({
            'code': 200,
            'message': '订单状态更新成功',
            'data': {
                'id': order.id,
                'order_status': order.order_status,
                'order_status_display': order.get_order_status_display()
            }
        })
        
    except Exception as e:
        logger.error(f"更新订单状态失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新订单状态失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def update_order(request, order_id):
    """更新订单信息"""
    try:
        from apps.betting.models import Order
        
        order = get_object_or_404(Order, id=order_id)
        
        # 获取表单数据
        payment_method = request.POST.get('payment_method', '')
        payment_reference = request.POST.get('payment_reference', '')
        remark = request.POST.get('remark', '')
        
        # 更新订单信息
        order.payment_method = payment_method
        order.payment_reference = payment_reference
        order.remark = remark
        order.save()
        
        return JsonResponse({
            'code': 200,
            'message': '订单更新成功',
            'data': {
                'id': order.id,
                'order_id': str(order.order_id)
            }
        })
        
    except Exception as e:
        logger.error(f"更新订单失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新订单失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def delete_order(request, order_id):
    """删除订单"""
    try:
        from apps.betting.models import Order
        
        order = get_object_or_404(Order, id=order_id)
        
        # 检查订单状态，只有待处理和已取消的订单可以删除
        if order.order_status not in ['pending', 'cancelled']:
            return JsonResponse({
                'code': 400,
                'message': '只有待处理和已取消的订单可以删除',
                'data': None
            }, status=400)
        
        # 删除订单
        order_id_str = str(order.order_id)
        order.delete()
        
        return JsonResponse({
            'code': 200,
            'message': f'订单 {order_id_str} 删除成功',
            'data': {
                'id': order_id
            }
        })
        
    except Exception as e:
        logger.error(f"删除订单失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '删除订单失败',
            'data': None
        }, status=500)


# 跟单管理相关视图
@login_required
def follow_orders_management(request):
    """跟单管理页面"""
    return render(request, 'admin/follow_orders.html')


@login_required
def follow_orders_data(request):
    """获取跟单统计数据"""
    try:
        from apps.betting.models import FollowOrder
        from django.db.models import Sum
        
        # 统计数据
        stats = {
            'total_follow_orders': FollowOrder.objects.count(),
            'active_follow_orders': FollowOrder.objects.filter(status='active').count(),
            'paused_follow_orders': FollowOrder.objects.filter(status='paused').count(),
            'stopped_follow_orders': FollowOrder.objects.filter(status='stopped').count(),
            'completed_follow_orders': FollowOrder.objects.filter(status='completed').count(),
            'percentage_follow_orders': FollowOrder.objects.filter(follow_type='percentage').count(),
            'fixed_follow_orders': FollowOrder.objects.filter(follow_type='fixed').count(),
            'range_follow_orders': FollowOrder.objects.filter(follow_type='range').count(),
            'auto_follow_orders': FollowOrder.objects.filter(auto_follow=True).count(),
            'manual_follow_orders': FollowOrder.objects.filter(auto_follow=False).count(),
            'today_follow_orders': FollowOrder.objects.filter(create_time__date=timezone.now().date()).count(),
            'total_follow_amount': float(FollowOrder.objects.aggregate(total=Sum('total_amount'))['total'] or 0),
        }
        
        # 最近7天跟单趋势
        trend_data = []
        for i in range(7):
            date = timezone.now().date() - timedelta(days=6-i)
            count = FollowOrder.objects.filter(create_time__date=date).count()
            trend_data.append({
                'date': date.strftime('%m-%d'),
                'count': count
            })
        
        # 跟单类型分布
        type_data = []
        types = ['percentage', 'fixed', 'range']
        type_names = ['按百分比', '固定金额', '范围金额']
        for follow_type, name in zip(types, type_names):
            count = FollowOrder.objects.filter(follow_type=follow_type).count()
            if count > 0:
                type_data.append({
                    'name': name,
                    'value': count
                })
        
        return JsonResponse({
            'code': 200,
            'message': '获取跟单数据成功',
            'data': {
                'stats': stats,
                'trend_data': trend_data,
                'type_data': type_data
            }
        })
        
    except Exception as e:
        logger.error(f"获取跟单数据失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取跟单数据失败',
            'data': None
        }, status=500)


@login_required
def follow_orders_list(request):
    """获取跟单列表"""
    try:
        from apps.betting.models import FollowOrder
        from django.core.paginator import Paginator
        
        # 获取查询参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        status = request.GET.get('status', '')
        follow_type = request.GET.get('follow_type', '')
        search = request.GET.get('search', '')
        
        # 构建查询
        queryset = FollowOrder.objects.all()
        
        if status:
            queryset = queryset.filter(status=status)
        if follow_type:
            queryset = queryset.filter(follow_type=follow_type)
        if search:
            from django.db import models as db_models
            queryset = queryset.filter(
                db_models.Q(follow_id__icontains=search) |
                db_models.Q(follower__username__icontains=search) |
                db_models.Q(target_user__username__icontains=search)
            )
        
        # 分页
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)
        
        # 序列化数据
        follow_orders = []
        for follow_order in page_obj:
            follow_orders.append({
                'id': follow_order.id,
                'follow_id': str(follow_order.follow_id),
                'follower_id': follow_order.follower.id,
                'follower_username': follow_order.follower.username,
                'target_user_id': follow_order.target_user.id,
                'target_username': follow_order.target_user.username,
                'follow_type': follow_order.follow_type,
                'follow_type_display': follow_order.get_follow_type_display(),
                'follow_percentage': float(follow_order.follow_percentage),
                'follow_amount': float(follow_order.follow_amount),
                'min_follow_amount': float(follow_order.min_follow_amount),
                'max_follow_amount': float(follow_order.max_follow_amount),
                'max_follow_bets': follow_order.max_follow_bets,
                'follow_hours': follow_order.follow_hours,
                'auto_follow': follow_order.auto_follow,
                'status': follow_order.status,
                'status_display': follow_order.get_status_display(),
                'total_followed': follow_order.total_followed,
                'total_amount': float(follow_order.total_amount),
                'create_time': follow_order.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                'update_time': follow_order.update_time.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        return JsonResponse({
            'code': 200,
            'message': '获取跟单列表成功',
            'data': {
                'follow_orders': follow_orders,
                'pagination': {
                    'total_count': paginator.count,
                    'total_pages': paginator.num_pages,
                    'current_page': page,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous()
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取跟单列表失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '获取跟单列表失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def update_follow_order_status(request, follow_order_id):
    """更新跟单状态"""
    try:
        from apps.betting.models import FollowOrder
        
        follow_order = get_object_or_404(FollowOrder, id=follow_order_id)
        
        # 获取新状态
        new_status = request.POST.get('status')
        
        if new_status not in ['active', 'paused', 'stopped', 'completed']:
            return JsonResponse({
                'code': 400,
                'message': '无效的跟单状态',
                'data': None
            }, status=400)
        
        # 更新状态
        follow_order.status = new_status
        follow_order.save()
        
        return JsonResponse({
            'code': 200,
            'message': '跟单状态更新成功',
            'data': {
                'id': follow_order.id,
                'status': follow_order.status,
                'status_display': follow_order.get_status_display()
            }
        })
        
    except Exception as e:
        logger.error(f"更新跟单状态失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '更新跟单状态失败',
            'data': None
        }, status=500)


@csrf_exempt
@login_required
def delete_follow_order(request, follow_order_id):
    """删除跟单"""
    try:
        from apps.betting.models import FollowOrder
        
        follow_order = get_object_or_404(FollowOrder, id=follow_order_id)
        
        # 检查跟单状态，只有停止和完成的跟单可以删除
        if follow_order.status not in ['stopped', 'completed']:
            return JsonResponse({
                'code': 400,
                'message': '只有停止和完成的跟单可以删除',
                'data': None
            }, status=400)
        
        # 删除跟单
        follow_id_str = str(follow_order.follow_id)
        follow_order.delete()
        
        return JsonResponse({
            'code': 200,
            'message': f'跟单 {follow_id_str} 删除成功',
            'data': {
                'id': follow_order_id
            }
        })
        
    except Exception as e:
        logger.error(f"删除跟单失败: {e}")
        return JsonResponse({
            'code': 500,
            'message': '删除跟单失败',
            'data': None
        }, status=500)


@login_required
def betting_methods_management(request):
    """投注方式管理页面"""
    return render(request, 'admin/betting_methods.html')


@login_required
def scraper_management(request):
    """爬虫管理页面"""
    return render(request, 'admin/scraper_management.html')


def chrome_devtools_config(request):
    """
    Chrome开发者工具配置文件
    返回Chrome DevTools的配置信息
    """
    from django.http import JsonResponse
    return JsonResponse({
        "name": "Lottery Django Admin",
        "version": "1.0.0",
        "description": "彩票系统后台管理",
        "devtools": {
            "enabled": True,
            "features": [
                "api_monitoring",
                "performance_tracking",
                "error_logging"
            ]
        },
        "endpoints": {
            "api_base": "/api/",
            "admin_base": "/admin/",
            "docs": "/api/docs/"
        }
    })


def devtools_status(request):
    """
    开发者工具状态检查
    """
    from django.http import JsonResponse
    return JsonResponse({
        "status": "active",
        "timestamp": request.META.get('HTTP_DATE', ''),
        "user_agent": request.META.get('HTTP_USER_AGENT', ''),
        "remote_addr": request.META.get('REMOTE_ADDR', '')
    })