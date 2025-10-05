"""
URL configuration for lottery_django project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.cache import never_cache
from django.http import HttpResponseRedirect
from apps.admin.views import chrome_devtools_config, devtools_status
from apps.api.health_views import health_check, readiness_check, liveness_check

@csrf_exempt
@never_cache
def home_redirect(request):
    """首页重定向到后台管理系统"""
    return HttpResponseRedirect('/admin/dashboard/')

urlpatterns = [
    path('', home_redirect, name='home'),
    path('django-admin/', admin.site.urls),
    path('admin/', include('apps.admin.urls')),  # 后台管理系统
    
    # 健康检查端点
    path('health/', health_check, name='health_check'),
    path('health/ready/', readiness_check, name='readiness_check'),
    path('health/live/', liveness_check, name='liveness_check'),
    
    # Chrome开发者工具端点
    path('.well-known/appspecific/com.chrome.devtools.json', chrome_devtools_config),
    path('.well-known/devtools/status/', devtools_status),
    path('api/auth/', include('apps.authentication.urls')),
    path('api/user/', include('apps.users.urls')),
    path('api/permissions/', include('apps.permissions.urls')),
    path('api/sports/', include('apps.sports.urls')),
    path('api/cache/', include('apps.cache.urls')),
    path('api/betting/', include('apps.betting.urls')),
    path('api/lottery/', include('apps.api.urls')),  # 彩票API使用api应用
    path('api/payments/', include('apps.payments.urls')),
    path('api/agents/', include('apps.agents.urls')),
    path('api/chat/', include('apps.chat.urls')),
    path('api/group-buying/', include('apps.group_buying.urls')),
    path('api/stores/', include('apps.stores.urls')),
    path('api/', include('apps.api.urls')),
    path('api/security/', include('apps.security.urls')),
    path('api/monitoring/', include('apps.monitoring.urls')),
    path('api/scraper/', include('apps.scraper.urls')),
    path('api/system/', include('apps.system_management.urls')),
    path('api/sms/', include('apps.sms_management.urls')),
    path('api/members/', include('apps.members.urls')),
    # path('api/analytics/', include('apps.analytics.urls')),
    # path('api/recommendation/', include('apps.recommendation.urls')),
    
    # 量子计算和区块链技术相关API (暂时注释掉)
    # path('api/quantum/', include('apps.quantum_computing.urls')),
    # path('api/blockchain/', include('apps.blockchain_integration.urls')),
    # path('api/iot/', include('apps.iot_system.urls')),
    # path('api/edge/', include('apps.edge_computing.urls')),
    # path('api/ai/', include('apps.ai_system.urls')),
    
    # 高级功能API (暂时注释掉)
    # path('api/quantum-cryptography/', include('apps.quantum_cryptography.urls')),
    # path('api/quantum-network/', include('apps.quantum_network.urls')),
    # path('api/quantum-communication/', include('apps.quantum_communication.urls')),
    # path('api/sensor-management/', include('apps.sensor_management.urls')),
    # path('api/device-management/', include('apps.device_management.urls')),
]

# 开发环境静态文件服务
if settings.DEBUG:
    from django.conf.urls.static import static
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns
    
    # 使用staticfiles_urlpatterns来处理STATICFILES_DIRS
    urlpatterns += staticfiles_urlpatterns()
    
    # 媒体文件服务
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
