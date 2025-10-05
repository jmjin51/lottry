"""
缓存管理API视图
"""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone
from .managers import cache_manager, cache_invalidation, cache_metrics
from .warmup import cache_warmup_service, cache_preloader
from .monitoring import cache_monitor, cache_alert
from apps.permissions.decorators import require_superuser
import logging

logger = logging.getLogger('lottery_django.cache')


@api_view(['GET'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_stats(request):
    """获取缓存统计信息"""
    try:
        stats = cache_monitor.get_cache_stats()
        
        return Response({
            'code': 200,
            'msg': 'success',
            'data': stats
        })
        
    except Exception as e:
        logger.error(f'获取缓存统计信息失败: {e}')
        return Response({
            'code': 500,
            'msg': f'获取统计信息失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_health(request):
    """获取缓存健康状态"""
    try:
        health = cache_monitor.get_cache_health()
        
        return Response({
            'code': 200,
            'msg': 'success',
            'data': health
        })
        
    except Exception as e:
        logger.error(f'获取缓存健康状态失败: {e}')
        return Response({
            'code': 500,
            'msg': f'获取健康状态失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_keys_info(request):
    """获取缓存键信息"""
    try:
        pattern = request.GET.get('pattern', '*')
        limit = int(request.GET.get('limit', 100))
        
        keys_info = cache_monitor.get_cache_keys_info(pattern, limit)
        
        return Response({
            'code': 200,
            'msg': 'success',
            'data': keys_info
        })
        
    except Exception as e:
        logger.error(f'获取缓存键信息失败: {e}')
        return Response({
            'code': 500,
            'msg': f'获取键信息失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_clear(request):
    """清理缓存"""
    try:
        cache_type = request.data.get('type', 'all')
        pattern = request.data.get('pattern', '')
        
        if cache_type == 'all':
            # 清理所有缓存
            result = cache_manager.clear()
            message = '清理所有缓存成功' if result else '清理所有缓存失败'
        elif cache_type == 'pattern':
            # 根据模式清理缓存
            result = cache_monitor.clear_cache_by_pattern(pattern)
            message = result.get('message', '清理缓存模式失败')
        else:
            return Response({
                'code': 400,
                'msg': '不支持的清理类型',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'code': 200,
            'msg': message,
            'data': {
                'type': cache_type,
                'pattern': pattern,
                'result': result
            }
        })
        
    except Exception as e:
        logger.error(f'清理缓存失败: {e}')
        return Response({
            'code': 500,
            'msg': f'清理缓存失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_warmup(request):
    """缓存预热"""
    try:
        warmup_type = request.data.get('type', 'all')
        
        if warmup_type == 'all':
            result = cache_warmup_service.warmup_all()
        else:
            cache_warmup_service.warmup_specific_data(warmup_type)
            result = {
                'success': True,
                'message': f'预热 {warmup_type} 缓存成功',
                'stats': cache_warmup_service.get_warmup_stats()
            }
        
        return Response({
            'code': 200 if result['success'] else 400,
            'msg': result['message'],
            'data': result.get('stats', {})
        })
        
    except Exception as e:
        logger.error(f'缓存预热失败: {e}')
        return Response({
            'code': 500,
            'msg': f'缓存预热失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_preload(request):
    """缓存预加载"""
    try:
        preload_type = request.data.get('type')
        target_id = request.data.get('id')
        
        if not preload_type or not target_id:
            return Response({
                'code': 400,
                'msg': '缺少预加载类型或目标ID',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if preload_type == 'user_permissions':
            cache_preloader.preload_user_permissions(int(target_id))
            message = f'预加载用户权限成功: {target_id}'
        elif preload_type == 'match_odds':
            sport_type = request.data.get('sport_type', 'football')
            cache_preloader.preload_match_odds(target_id, sport_type)
            message = f'预加载比赛赔率成功: {target_id}'
        elif preload_type == 'team_statistics':
            sport_type = request.data.get('sport_type', 'football')
            cache_preloader.preload_team_statistics(target_id, sport_type)
            message = f'预加载球队统计成功: {target_id}'
        else:
            return Response({
                'code': 400,
                'msg': '不支持的预加载类型',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'code': 200,
            'msg': message,
            'data': {
                'type': preload_type,
                'target_id': target_id
            }
        })
        
    except Exception as e:
        logger.error(f'缓存预加载失败: {e}')
        return Response({
            'code': 500,
            'msg': f'缓存预加载失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_performance(request):
    """获取缓存性能指标"""
    try:
        performance = cache_monitor.get_cache_performance()
        
        return Response({
            'code': 200,
            'msg': 'success',
            'data': performance
        })
        
    except Exception as e:
        logger.error(f'获取缓存性能指标失败: {e}')
        return Response({
            'code': 500,
            'msg': f'获取性能指标失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_alerts(request):
    """获取缓存告警"""
    try:
        alerts = cache_alert.check_alerts()
        
        return Response({
            'code': 200,
            'msg': 'success',
            'data': {
                'alerts': alerts,
                'alert_count': len(alerts),
                'critical_count': len([a for a in alerts if a.get('level') == 'critical']),
                'warning_count': len([a for a in alerts if a.get('level') == 'warning']),
            }
        })
        
    except Exception as e:
        logger.error(f'获取缓存告警失败: {e}')
        return Response({
            'code': 500,
            'msg': f'获取告警失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_invalidate_user(request):
    """失效用户缓存"""
    try:
        user_id = request.data.get('user_id')
        
        if not user_id:
            return Response({
                'code': 400,
                'msg': '缺少用户ID',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        cache_invalidation.invalidate_user_cache(user_id)
        
        return Response({
            'code': 200,
            'msg': f'失效用户缓存成功: {user_id}',
            'data': {
                'user_id': user_id
            }
        })
        
    except Exception as e:
        logger.error(f'失效用户缓存失败: {e}')
        return Response({
            'code': 500,
            'msg': f'失效用户缓存失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_invalidate_match(request):
    """失效比赛缓存"""
    try:
        match_id = request.data.get('match_id')
        sport_type = request.data.get('sport_type', 'football')
        
        if not match_id:
            return Response({
                'code': 400,
                'msg': '缺少比赛ID',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        cache_invalidation.invalidate_match_cache(match_id, sport_type)
        
        return Response({
            'code': 200,
            'msg': f'失效比赛缓存成功: {match_id}',
            'data': {
                'match_id': match_id,
                'sport_type': sport_type
            }
        })
        
    except Exception as e:
        logger.error(f'失效比赛缓存失败: {e}')
        return Response({
            'code': 500,
            'msg': f'失效比赛缓存失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_invalidate_league(request):
    """失效联赛缓存"""
    try:
        league_id = request.data.get('league_id')
        
        if not league_id:
            return Response({
                'code': 400,
                'msg': '缺少联赛ID',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        cache_invalidation.invalidate_league_cache(league_id)
        
        return Response({
            'code': 200,
            'msg': f'失效联赛缓存成功: {league_id}',
            'data': {
                'league_id': league_id
            }
        })
        
    except Exception as e:
        logger.error(f'失效联赛缓存失败: {e}')
        return Response({
            'code': 500,
            'msg': f'失效联赛缓存失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_invalidate_team(request):
    """失效球队缓存"""
    try:
        team_id = request.data.get('team_id')
        
        if not team_id:
            return Response({
                'code': 400,
                'msg': '缺少球队ID',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        cache_invalidation.invalidate_team_cache(team_id)
        
        return Response({
            'code': 200,
            'msg': f'失效球队缓存成功: {team_id}',
            'data': {
                'team_id': team_id
            }
        })
        
    except Exception as e:
        logger.error(f'失效球队缓存失败: {e}')
        return Response({
            'code': 500,
            'msg': f'失效球队缓存失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def cache_reset_metrics(request):
    """重置缓存指标"""
    try:
        cache_metrics.reset_metrics()
        
        return Response({
            'code': 200,
            'msg': '重置缓存指标成功',
            'data': None
        })
        
    except Exception as e:
        logger.error(f'重置缓存指标失败: {e}')
        return Response({
            'code': 500,
            'msg': f'重置缓存指标失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
