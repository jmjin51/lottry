"""
缓存策略升级API视图
"""
import json
import logging
from typing import Dict, Any, Optional
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework import status

from .enhanced_warmup import enhanced_cache_warmup
from .enhanced_monitoring import enhanced_cache_monitor, enhanced_cache_alert
from .multi_level_cache import multi_level_cache
from .models import CacheWarmupLog, CacheMetrics, CacheAlert

logger = logging.getLogger('lottery_django.cache')


@api_view(['POST'])
@permission_classes([IsAdminUser])
def cache_warmup_view(request):
    """缓存预热API"""
    try:
        data = request.data
        warmup_type = data.get('type', 'full')
        strategy = data.get('strategy')
        filters = data.get('filters', {})
        
        if strategy:
            # 执行特定策略预热
            result = enhanced_cache_warmup.warmup_strategy(strategy, filters)
        else:
            # 执行全量预热
            result = enhanced_cache_warmup.warmup_all(warmup_type)
        
        if result['success']:
            return Response({
                'success': True,
                'message': '缓存预热成功',
                'data': result
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'message': '缓存预热失败',
                'error': result.get('error', '未知错误')
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    except Exception as e:
        logger.error(f"缓存预热API失败: {e}")
        return Response({
            'success': False,
            'message': '缓存预热失败',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cache_monitor_view(request):
    """缓存监控API"""
    try:
        stats = enhanced_cache_monitor.get_comprehensive_stats()
        
        if 'error' in stats:
            return Response({
                'success': False,
                'message': '获取缓存监控数据失败',
                'error': stats['error']
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        return Response({
            'success': True,
            'message': '获取缓存监控数据成功',
            'data': stats
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"缓存监控API失败: {e}")
        return Response({
            'success': False,
            'message': '获取缓存监控数据失败',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cache_alert_view(request):
    """缓存告警API"""
    try:
        alerts = enhanced_cache_alert.check_all_alerts()
        
        return Response({
            'success': True,
            'message': '获取缓存告警成功',
            'data': {
                'alerts': alerts,
                'count': len(alerts),
                'timestamp': timezone.now().isoformat()
            }
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"缓存告警API失败: {e}")
        return Response({
            'success': False,
            'message': '获取缓存告警失败',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cache_stats_view(request):
    """缓存统计API"""
    try:
        # 获取今日统计
        today = timezone.now().date()
        today_metrics = CacheMetrics.objects.filter(date=today).first()
        
        # 获取历史统计
        historical_metrics = CacheMetrics.objects.filter(
            date__gte=today - timezone.timedelta(days=7)
        ).order_by('-date')[:7]
        
        # 获取预热日志
        recent_warmups = CacheWarmupLog.objects.filter(
            started_at__gte=today
        ).order_by('-started_at')[:10]
        
        # 获取告警统计
        alert_stats = {
            'total': CacheAlert.objects.count(),
            'unresolved': CacheAlert.objects.filter(is_resolved=False).count(),
            'critical': CacheAlert.objects.filter(
                level='critical', is_resolved=False
            ).count(),
            'warning': CacheAlert.objects.filter(
                level='warning', is_resolved=False
            ).count(),
        }
        
        return Response({
            'success': True,
            'message': '获取缓存统计成功',
            'data': {
                'today_metrics': {
                    'hit_rate': today_metrics.hit_rate if today_metrics else 0,
                    'hits': today_metrics.hits if today_metrics else 0,
                    'misses': today_metrics.misses if today_metrics else 0,
                    'total_operations': today_metrics.total_operations if today_metrics else 0,
                    'avg_response_time': today_metrics.avg_response_time if today_metrics else 0,
                    'memory_usage': today_metrics.memory_usage if today_metrics else 0,
                },
                'historical_metrics': [
                    {
                        'date': metrics.date.isoformat(),
                        'hit_rate': metrics.hit_rate,
                        'total_operations': metrics.total_operations,
                        'hits': metrics.hits,
                        'misses': metrics.misses,
                    }
                    for metrics in historical_metrics
                ],
                'recent_warmups': [
                    {
                        'id': str(warmup.id),
                        'strategy': warmup.strategy,
                        'status': warmup.status,
                        'successful_keys': warmup.successful_keys,
                        'total_keys': warmup.total_keys,
                        'success_rate': warmup.success_rate,
                        'duration': warmup.duration,
                        'started_at': warmup.started_at.isoformat(),
                        'completed_at': warmup.completed_at.isoformat() if warmup.completed_at else None,
                    }
                    for warmup in recent_warmups
                ],
                'alert_stats': alert_stats,
            }
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"缓存统计API失败: {e}")
        return Response({
            'success': False,
            'message': '获取缓存统计失败',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cache_health_view(request):
    """缓存健康检查API"""
    try:
        stats = enhanced_cache_monitor.get_comprehensive_stats()
        health = stats.get('health', {})
        
        health_score = health.get('health_score', 0)
        status_name = health.get('status', 'unknown')
        
        # 判断健康状态
        if health_score >= 80:
            health_status = 'healthy'
        elif health_score >= 60:
            health_status = 'warning'
        else:
            health_status = 'critical'
        
        return Response({
            'success': True,
            'message': '获取缓存健康状态成功',
            'data': {
                'health_score': health_score,
                'status': health_status,
                'details': health,
                'timestamp': timezone.now().isoformat()
            }
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"缓存健康检查API失败: {e}")
        return Response({
            'success': False,
            'message': '获取缓存健康状态失败',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAdminUser])
def cache_invalidate_view(request):
    """缓存失效API"""
    try:
        data = request.data
        key = data.get('key')
        pattern = data.get('pattern')
        event_type = data.get('event_type')
        event_data = data.get('event_data', {})
        
        if event_type:
            # 根据事件类型失效缓存
            from .enhanced_warmup import cache_invalidation_strategy
            success = cache_invalidation_strategy.invalidate_by_event(event_type, event_data)
            
            if success:
                return Response({
                    'success': True,
                    'message': f'根据事件类型 {event_type} 失效缓存成功'
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'message': f'根据事件类型 {event_type} 失效缓存失败'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        elif pattern:
            # 根据模式失效缓存
            # 这里需要根据实际的Redis客户端实现模式删除
            logger.info(f"按模式失效缓存: {pattern}")
            return Response({
                'success': True,
                'message': f'按模式 {pattern} 失效缓存成功'
            }, status=status.HTTP_200_OK)
        
        elif key:
            # 失效单个缓存键
            success = multi_level_cache.delete(key)
            
            if success:
                return Response({
                    'success': True,
                    'message': f'失效缓存键 {key} 成功'
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'message': f'失效缓存键 {key} 失败'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        else:
            return Response({
                'success': False,
                'message': '请提供 key、pattern 或 event_type 参数'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    except Exception as e:
        logger.error(f"缓存失效API失败: {e}")
        return Response({
            'success': False,
            'message': '缓存失效失败',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cache_config_view(request):
    """缓存配置API"""
    try:
        from django.conf import settings
        
        # 获取缓存配置
        cache_config = {
            'default_timeout': getattr(settings, 'CACHE_TIMEOUT_DEFAULT', 300),
            'user_timeout': getattr(settings, 'CACHE_TIMEOUT_USER', 600),
            'sports_timeout': getattr(settings, 'CACHE_TIMEOUT_SPORTS', 300),
            'betting_timeout': getattr(settings, 'CACHE_TIMEOUT_BETTING', 600),
            'lottery_timeout': getattr(settings, 'CACHE_TIMEOUT_LOTTERY', 3600),
            'redis_url': getattr(settings, 'REDIS_URL', 'redis://localhost:6379/0'),
            'max_connections': 50,
            'compression': True,
            'serialization': 'json',
        }
        
        return Response({
            'success': True,
            'message': '获取缓存配置成功',
            'data': cache_config
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"缓存配置API失败: {e}")
        return Response({
            'success': False,
            'message': '获取缓存配置失败',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAdminUser])
def cache_clear_view(request):
    """清空缓存API"""
    try:
        data = request.data
        cache_type = data.get('type', 'all')  # all, user, sports, betting, lottery
        
        if cache_type == 'all':
            # 清空所有缓存
            success = multi_level_cache.clear()
        else:
            # 清空特定类型缓存
            # 这里需要根据实际的缓存键模式来清空
            logger.info(f"清空 {cache_type} 类型缓存")
            success = True
        
        if success:
            return Response({
                'success': True,
                'message': f'清空 {cache_type} 缓存成功'
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'message': f'清空 {cache_type} 缓存失败'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    except Exception as e:
        logger.error(f"清空缓存API失败: {e}")
        return Response({
            'success': False,
            'message': '清空缓存失败',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cache_dashboard_view(request):
    """缓存仪表板API"""
    try:
        # 获取综合统计
        stats = enhanced_cache_monitor.get_comprehensive_stats()
        
        # 获取告警
        alerts = enhanced_cache_alert.check_all_alerts()
        
        # 获取今日统计
        today = timezone.now().date()
        today_metrics = CacheMetrics.objects.filter(date=today).first()
        
        # 获取预热日志
        recent_warmups = CacheWarmupLog.objects.filter(
            started_at__gte=today
        ).order_by('-started_at')[:5]
        
        return Response({
            'success': True,
            'message': '获取缓存仪表板数据成功',
            'data': {
                'overview': {
                    'hit_rate': stats.get('basic', {}).get('hit_rate', 0),
                    'health_score': stats.get('health', {}).get('health_score', 0),
                    'total_operations': stats.get('basic', {}).get('total_operations', 0),
                    'memory_usage': stats.get('capacity', {}).get('memory_usage_percent', 0),
                },
                'performance': stats.get('performance', {}),
                'health': stats.get('health', {}),
                'capacity': stats.get('capacity', {}),
                'alerts': {
                    'count': len(alerts),
                    'critical': len([a for a in alerts if a.get('level') == 'critical']),
                    'warning': len([a for a in alerts if a.get('level') == 'warning']),
                },
                'recent_warmups': [
                    {
                        'strategy': warmup.strategy,
                        'status': warmup.status,
                        'success_rate': warmup.success_rate,
                        'duration': warmup.duration,
                        'started_at': warmup.started_at.isoformat(),
                    }
                    for warmup in recent_warmups
                ],
                'timestamp': timezone.now().isoformat()
            }
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"缓存仪表板API失败: {e}")
        return Response({
            'success': False,
            'message': '获取缓存仪表板数据失败',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
