"""
开发者工具相关视图
"""
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt


@csrf_exempt
@require_http_methods(["GET"])
def chrome_devtools_config(request):
    """
    Chrome开发者工具配置文件
    返回Chrome DevTools的配置信息
    """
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


@csrf_exempt
@require_http_methods(["GET"])
def devtools_status(request):
    """
    开发者工具状态检查
    """
    return JsonResponse({
        "status": "active",
        "timestamp": request.META.get('HTTP_DATE', ''),
        "user_agent": request.META.get('HTTP_USER_AGENT', ''),
        "remote_addr": request.META.get('REMOTE_ADDR', '')
    })

