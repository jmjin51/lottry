"""
体育数据同步API视图
"""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone
from .services import DataSyncService, RetryMechanism
from .validators import MatchDataValidator, OddsDataValidator, DataQualityChecker
from apps.permissions.decorators import require_superuser
import logging

logger = logging.getLogger('lottery_django.sports')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def sync_football_matches(request):
    """同步足球比赛数据"""
    try:
        # 获取参数
        params = request.data.get('params', {})
        validate = request.data.get('validate', False)
        retry_count = request.data.get('retry_count', 3)
        
        # 创建同步服务
        sync_service = DataSyncService()
        retry_mechanism = RetryMechanism(max_retries=retry_count)
        
        # 执行同步
        def sync_matches():
            return sync_service.sync_football_matches(params)
        
        result = retry_mechanism.execute_with_retry(sync_matches)
        
        return Response({
            'code': 200 if result['success'] else 400,
            'msg': result['message'],
            'data': {
                'stats': result.get('stats', {}),
                'validate': validate,
                'retry_count': retry_count
            }
        })
        
    except Exception as e:
        logger.error(f'同步足球比赛数据失败: {e}')
        return Response({
            'code': 500,
            'msg': f'同步失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def sync_basketball_matches(request):
    """同步篮球比赛数据"""
    try:
        # 获取参数
        params = request.data.get('params', {})
        validate = request.data.get('validate', False)
        retry_count = request.data.get('retry_count', 3)
        
        # 创建同步服务
        sync_service = DataSyncService()
        retry_mechanism = RetryMechanism(max_retries=retry_count)
        
        # 执行同步
        def sync_matches():
            return sync_service.sync_basketball_matches(params)
        
        result = retry_mechanism.execute_with_retry(sync_matches)
        
        return Response({
            'code': 200 if result['success'] else 400,
            'msg': result['message'],
            'data': {
                'stats': result.get('stats', {}),
                'validate': validate,
                'retry_count': retry_count
            }
        })
        
    except Exception as e:
        logger.error(f'同步篮球比赛数据失败: {e}')
        return Response({
            'code': 500,
            'msg': f'同步失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def sync_football_odds(request):
    """同步足球赔率数据"""
    try:
        # 获取参数
        params = request.data.get('params', {})
        validate = request.data.get('validate', False)
        retry_count = request.data.get('retry_count', 3)
        
        # 创建同步服务
        sync_service = DataSyncService()
        retry_mechanism = RetryMechanism(max_retries=retry_count)
        
        # 执行同步
        def sync_odds():
            return sync_service.sync_football_odds(params)
        
        result = retry_mechanism.execute_with_retry(sync_odds)
        
        return Response({
            'code': 200 if result['success'] else 400,
            'msg': result['message'],
            'data': {
                'stats': result.get('stats', {}),
                'validate': validate,
                'retry_count': retry_count
            }
        })
        
    except Exception as e:
        logger.error(f'同步足球赔率数据失败: {e}')
        return Response({
            'code': 500,
            'msg': f'同步失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def sync_basketball_odds(request):
    """同步篮球赔率数据"""
    try:
        # 获取参数
        params = request.data.get('params', {})
        validate = request.data.get('validate', False)
        retry_count = request.data.get('retry_count', 3)
        
        # 创建同步服务
        sync_service = DataSyncService()
        retry_mechanism = RetryMechanism(max_retries=retry_count)
        
        # 执行同步
        def sync_odds():
            return sync_service.sync_basketball_odds(params)
        
        result = retry_mechanism.execute_with_retry(sync_odds)
        
        return Response({
            'code': 200 if result['success'] else 400,
            'msg': result['message'],
            'data': {
                'stats': result.get('stats', {}),
                'validate': validate,
                'retry_count': retry_count
            }
        })
        
    except Exception as e:
        logger.error(f'同步篮球赔率数据失败: {e}')
        return Response({
            'code': 500,
            'msg': f'同步失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def sync_all_data(request):
    """同步所有体育数据"""
    try:
        # 获取参数
        params = request.data.get('params', {})
        validate = request.data.get('validate', False)
        retry_count = request.data.get('retry_count', 3)
        
        # 创建同步服务
        sync_service = DataSyncService()
        retry_mechanism = RetryMechanism(max_retries=retry_count)
        
        results = {}
        
        # 同步足球比赛
        def sync_football_matches():
            return sync_service.sync_football_matches(params)
        
        try:
            results['football_matches'] = retry_mechanism.execute_with_retry(sync_football_matches)
        except Exception as e:
            results['football_matches'] = {'success': False, 'message': str(e)}
        
        # 同步篮球比赛
        def sync_basketball_matches():
            return sync_service.sync_basketball_matches(params)
        
        try:
            results['basketball_matches'] = retry_mechanism.execute_with_retry(sync_basketball_matches)
        except Exception as e:
            results['basketball_matches'] = {'success': False, 'message': str(e)}
        
        # 同步足球赔率
        def sync_football_odds():
            return sync_service.sync_football_odds(params)
        
        try:
            results['football_odds'] = retry_mechanism.execute_with_retry(sync_football_odds)
        except Exception as e:
            results['football_odds'] = {'success': False, 'message': str(e)}
        
        # 同步篮球赔率
        def sync_basketball_odds():
            return sync_service.sync_basketball_odds(params)
        
        try:
            results['basketball_odds'] = retry_mechanism.execute_with_retry(sync_basketball_odds)
        except Exception as e:
            results['basketball_odds'] = {'success': False, 'message': str(e)}
        
        # 统计结果
        success_count = sum(1 for result in results.values() if result.get('success', False))
        total_count = len(results)
        
        return Response({
            'code': 200,
            'msg': f'数据同步完成，成功: {success_count}/{total_count}',
            'data': {
                'results': results,
                'stats': sync_service.get_sync_stats(),
                'validate': validate,
                'retry_count': retry_count
            }
        })
        
    except Exception as e:
        logger.error(f'同步所有体育数据失败: {e}')
        return Response({
            'code': 500,
            'msg': f'同步失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
@require_superuser
def sync_status(request):
    """获取同步状态"""
    try:
        # 这里可以添加同步状态检查逻辑
        # 比如检查最后一次同步时间、同步进度等
        
        status_info = {
            'last_sync_time': None,  # 可以从数据库或缓存中获取
            'sync_in_progress': False,  # 可以从任务队列中检查
            'total_matches': 0,  # 可以从数据库统计
            'total_odds': 0,  # 可以从数据库统计
            'api_status': 'unknown'  # 可以检查外部API状态
        }
        
        return Response({
            'code': 200,
            'msg': 'success',
            'data': status_info
        })
        
    except Exception as e:
        logger.error(f'获取同步状态失败: {e}')
        return Response({
            'code': 500,
            'msg': f'获取状态失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@require_superuser
def validate_data(request):
    """验证数据"""
    try:
        data = request.data.get('data')
        data_type = request.data.get('type', 'match')
        
        if not data:
            return Response({
                'code': 400,
                'msg': '缺少验证数据',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 根据类型选择验证器
        if data_type == 'match':
            validator = MatchDataValidator()
        elif data_type == 'odds':
            validator = OddsDataValidator()
        else:
            return Response({
                'code': 400,
                'msg': '不支持的验证类型',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 执行验证
        is_valid, errors, warnings = validator.validate(data)
        
        return Response({
            'code': 200,
            'msg': '验证完成',
            'data': {
                'is_valid': is_valid,
                'errors': errors,
                'warnings': warnings,
                'data_type': data_type
            }
        })
        
    except Exception as e:
        logger.error(f'数据验证失败: {e}')
        return Response({
            'code': 500,
            'msg': f'验证失败: {e}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
