"""
系统健康检查视图
"""
from django.http import JsonResponse
from django.db import connection
from django.core.cache import cache
import redis
import psutil
from datetime import datetime
import json


def health_check(request):
    """
    系统健康检查端点
    """
    health_status = {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'services': {},
        'metrics': {}
    }
    
    try:
        # 检查数据库连接
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            health_status['services']['database'] = {
                'status': 'healthy',
                'message': '数据库连接正常'
            }
    except Exception as e:
        health_status['services']['database'] = {
            'status': 'unhealthy',
            'message': f'数据库连接失败: {str(e)}'
        }
        health_status['status'] = 'unhealthy'
    
    try:
        # 检查Redis连接
        r = redis.Redis(host='localhost', port=6379, db=0)
        r.ping()
        health_status['services']['redis'] = {
            'status': 'healthy',
            'message': 'Redis连接正常'
        }
    except Exception as e:
        health_status['services']['redis'] = {
            'status': 'unhealthy',
            'message': f'Redis连接失败: {str(e)}'
        }
        health_status['status'] = 'unhealthy'
    
    try:
        # 获取系统指标
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        health_status['metrics'] = {
            'cpu_percent': cpu_percent,
            'memory_percent': memory.percent,
            'memory_used_gb': round(memory.used / (1024**3), 2),
            'memory_total_gb': round(memory.total / (1024**3), 2),
            'disk_percent': disk.percent,
            'disk_used_gb': round(disk.used / (1024**3), 2),
            'disk_total_gb': round(disk.total / (1024**3), 2)
        }
        
        # 检查资源使用率
        if cpu_percent > 90:
            health_status['status'] = 'degraded'
        if memory.percent > 90:
            health_status['status'] = 'degraded'
        if disk.percent > 90:
            health_status['status'] = 'degraded'
            
    except Exception as e:
        health_status['metrics'] = {
            'error': f'获取系统指标失败: {str(e)}'
        }
    
    # 返回状态码
    if health_status['status'] == 'healthy':
        return JsonResponse(health_status, status=200)
    elif health_status['status'] == 'degraded':
        return JsonResponse(health_status, status=200)
    else:
        return JsonResponse(health_status, status=503)


def readiness_check(request):
    """
    就绪检查端点
    """
    try:
        # 检查数据库
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        
        # 检查Redis
        r = redis.Redis(host='localhost', port=6379, db=0)
        r.ping()
        
        return JsonResponse({
            'status': 'ready',
            'timestamp': datetime.now().isoformat()
        }, status=200)
        
    except Exception as e:
        return JsonResponse({
            'status': 'not_ready',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }, status=503)


def liveness_check(request):
    """
    存活检查端点
    """
    return JsonResponse({
        'status': 'alive',
        'timestamp': datetime.now().isoformat()
    }, status=200)
