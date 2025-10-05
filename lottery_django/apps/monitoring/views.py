"""
监控API接口
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from datetime import timedelta
from .app_monitor import app_monitor, get_monitoring_data
from .error_monitor import error_monitor, get_error_statistics, get_error_trends
from .log_collector import log_collector, LogEntry
from .models import ErrorLog
import logging

logger = logging.getLogger('lottery_django.monitoring')


@api_view(['GET'])
@permission_classes([IsAdminUser])
def monitoring_dashboard(request):
    """监控仪表板"""
    try:
        # 获取监控数据
        monitoring_data = get_monitoring_data()
        
        # 获取错误统计
        error_stats = get_error_statistics(24)
        
        # 获取日志统计
        log_stats = log_collector.get_log_statistics(24)
        
        # 获取活跃告警
        active_alerts = error_monitor.get_active_alerts()
        
        return Response({
            'code': 200,
            'message': '监控仪表板数据获取成功',
            'data': {
                'monitoring': monitoring_data,
                'errors': error_stats,
                'logs': log_stats,
                'alerts': active_alerts
            }
        })
    except Exception as e:
        logger.error(f"监控仪表板错误: {e}")
        return Response({
            'code': 500,
            'message': '获取监控仪表板数据失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def system_health(request):
    """系统健康检查"""
    try:
        health_status = app_monitor.get_health_status()
        
        return Response({
            'code': 200,
            'message': '系统健康检查成功',
            'data': health_status
        })
    except Exception as e:
        logger.error(f"系统健康检查错误: {e}")
        return Response({
            'code': 500,
            'message': '系统健康检查失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def system_metrics(request):
    """系统指标"""
    try:
        hours = int(request.GET.get('hours', 24))
        metrics_summary = app_monitor.get_metrics_summary(hours)
        
        return Response({
            'code': 200,
            'message': '系统指标获取成功',
            'data': metrics_summary
        })
    except Exception as e:
        logger.error(f"系统指标错误: {e}")
        return Response({
            'code': 500,
            'message': '获取系统指标失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def error_statistics(request):
    """错误统计"""
    try:
        hours = int(request.GET.get('hours', 24))
        error_stats = get_error_statistics(hours)
        
        return Response({
            'code': 200,
            'message': '错误统计获取成功',
            'data': error_stats
        })
    except Exception as e:
        logger.error(f"错误统计错误: {e}")
        return Response({
            'code': 500,
            'message': '获取错误统计失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def error_trends(request):
    """错误趋势"""
    try:
        days = int(request.GET.get('days', 7))
        error_trends_data = get_error_trends(days)
        
        return Response({
            'code': 200,
            'message': '错误趋势获取成功',
            'data': error_trends_data
        })
    except Exception as e:
        logger.error(f"错误趋势错误: {e}")
        return Response({
            'code': 500,
            'message': '获取错误趋势失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def error_list(request):
    """错误列表"""
    try:
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        error_type = request.GET.get('error_type')
        severity = request.GET.get('severity')
        resolved = request.GET.get('resolved')
        
        errors = ErrorLog.objects.all()
        
        # 筛选
        if error_type:
            errors = errors.filter(error_type=error_type)
        if severity:
            errors = errors.filter(severity=severity)
        if resolved is not None:
            errors = errors.filter(resolved=resolved.lower() == 'true')
        
        # 分页
        start = (page - 1) * page_size
        end = start + page_size
        errors_page = errors[start:end]
        
        # 序列化数据
        errors_data = []
        for error in errors_page:
            errors_data.append({
                'id': error.id,
                'error_type': error.error_type,
                'severity': error.severity,
                'error_message': error.error_message,
                'request_path': error.request_path,
                'request_method': error.request_method,
                'user_id': error.user_id,
                'ip_address': error.ip_address,
                'response_status': error.response_status,
                'timestamp': error.timestamp.isoformat(),
                'resolved': error.resolved,
                'resolved_at': error.resolved_at.isoformat() if error.resolved_at else None,
                'resolved_by': error.resolved_by.username if error.resolved_by else None
            })
        
        return Response({
            'code': 200,
            'message': '错误列表获取成功',
            'data': {
                'errors': errors_data,
                'total': errors.count(),
                'page': page,
                'page_size': page_size
            }
        })
    except Exception as e:
        logger.error(f"错误列表错误: {e}")
        return Response({
            'code': 500,
            'message': '获取错误列表失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAdminUser])
def resolve_error(request):
    """解决错误"""
    try:
        error_id = request.data.get('error_id')
        
        if not error_id:
            return Response({
                'code': 400,
                'message': '错误ID不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        success = error_monitor.resolve_error(error_id, request.user)
        
        if success:
            return Response({
                'code': 200,
                'message': '错误已解决',
                'data': {'error_id': error_id}
            })
        else:
            return Response({
                'code': 400,
                'message': '解决错误失败',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"解决错误失败: {e}")
        return Response({
            'code': 500,
            'message': '解决错误失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def log_statistics(request):
    """日志统计"""
    try:
        hours = int(request.GET.get('hours', 24))
        log_stats = log_collector.get_log_statistics(hours)
        
        return Response({
            'code': 200,
            'message': '日志统计获取成功',
            'data': log_stats
        })
    except Exception as e:
        logger.error(f"日志统计错误: {e}")
        return Response({
            'code': 500,
            'message': '获取日志统计失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def log_search(request):
    """日志搜索"""
    try:
        query = request.GET.get('query', '')
        level = request.GET.get('level')
        category = request.GET.get('category')
        user_id = request.GET.get('user_id')
        ip_address = request.GET.get('ip_address')
        limit = int(request.GET.get('limit', 100))
        
        # 时间范围
        start_time = None
        end_time = None
        if request.GET.get('start_time'):
            start_time = timezone.datetime.fromisoformat(request.GET.get('start_time'))
        if request.GET.get('end_time'):
            end_time = timezone.datetime.fromisoformat(request.GET.get('end_time'))
        
        search_results = log_collector.search_logs(
            query=query,
            level=level,
            category=category,
            user_id=user_id,
            ip_address=ip_address,
            start_time=start_time,
            end_time=end_time,
            limit=limit
        )
        
        return Response({
            'code': 200,
            'message': '日志搜索成功',
            'data': search_results
        })
    except Exception as e:
        logger.error(f"日志搜索错误: {e}")
        return Response({
            'code': 500,
            'message': '日志搜索失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def log_patterns(request):
    """日志模式分析"""
    try:
        hours = int(request.GET.get('hours', 24))
        patterns = log_collector.get_log_patterns(hours)
        
        return Response({
            'code': 200,
            'message': '日志模式分析成功',
            'data': patterns
        })
    except Exception as e:
        logger.error(f"日志模式分析错误: {e}")
        return Response({
            'code': 500,
            'message': '日志模式分析失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAdminUser])
def active_alerts(request):
    """活跃告警"""
    try:
        alerts = error_monitor.get_active_alerts()
        
        return Response({
            'code': 200,
            'message': '活跃告警获取成功',
            'data': alerts
        })
    except Exception as e:
        logger.error(f"活跃告警错误: {e}")
        return Response({
            'code': 500,
            'message': '获取活跃告警失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_logs(request):
    """用户日志"""
    try:
        hours = int(request.GET.get('hours', 24))
        user_id = request.user.id
        
        # 获取用户相关的日志
        end_time = timezone.now()
        start_time = end_time - timedelta(hours=hours)
        
        user_logs = LogEntry.objects.filter(
            user_id=user_id,
            timestamp__gte=start_time
        ).order_by('-timestamp')[:100]
        
        logs_data = []
        for log in user_logs:
            logs_data.append({
                'level': log.level,
                'category': log.category,
                'message': log.message,
                'module': log.module,
                'timestamp': log.timestamp.isoformat()
            })
        
        return Response({
            'code': 200,
            'message': '用户日志获取成功',
            'data': {
                'logs': logs_data,
                'total': len(logs_data),
                'period_hours': hours
            }
        })
    except Exception as e:
        logger.error(f"用户日志错误: {e}")
        return Response({
            'code': 500,
            'message': '获取用户日志失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)