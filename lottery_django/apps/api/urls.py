"""
API接口兼容性URL配置
"""
from django.urls import path, include
from .compatibility import urlpatterns
from . import lottery_views, test_views

app_name = 'lottery_api'

urlpatterns = [
    # 包含兼容性URL配置
    path('', include(urlpatterns)),
    
    # 测试API
    path('test/lottery-types/', test_views.test_lottery_types, name='test_lottery_types'),
    
    # 彩票类型API
    path('lottery/types/', lottery_views.get_lottery_types, name='get_lottery_types'),
    path('lottery/types/<str:lottery_code>/', lottery_views.get_lottery_type_detail, name='get_lottery_type_detail'),
    
    # API版本管理
    path('v1/', include(urlpatterns)),
    path('v2/', include(urlpatterns)),
]
