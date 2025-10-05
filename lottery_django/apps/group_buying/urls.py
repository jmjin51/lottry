"""
合买系统URL配置
"""
from django.urls import path
from . import views

app_name = 'group_buying'

urlpatterns = [
    # 合买列表和详情
    path('', views.group_buying_list, name='group_buying_list'),
    path('<uuid:group_buying_id>/', views.group_buying_detail, name='group_buying_detail'),
    
    # 合买操作
    path('create/', views.group_buying_create, name='group_buying_create'),
    path('<uuid:group_buying_id>/join/', views.group_buying_join, name='group_buying_join'),
    path('<uuid:group_buying_id>/cancel/', views.group_buying_cancel, name='group_buying_cancel'),
    path('<uuid:group_buying_id>/leave/', views.group_buying_leave, name='group_buying_leave'),
    
    # 用户相关
    path('my/', views.user_group_buyings, name='user_group_buyings'),
    path('participations/', views.user_participations, name='user_participations'),
    path('statistics/', views.user_statistics, name='user_statistics'),
    
    # 订单操作
    path('orders/<str:order_no>/pay/', views.order_pay, name='order_pay'),
    path('orders/<str:order_no>/cancel/', views.order_cancel, name='order_cancel'),
]
