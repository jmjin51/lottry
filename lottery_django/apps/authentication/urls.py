"""
认证URL配置
"""
from django.urls import path
from rest_framework_simplejwt.views import TokenBlacklistView
from . import views

app_name = 'authentication'

urlpatterns = [
    # JWT Token相关
    path('token/', views.CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', views.CustomTokenRefreshView.as_view(), name='token_refresh'),
    path('token/blacklist/', TokenBlacklistView.as_view(), name='token_blacklist'),
    path('token/verify/', views.verify_token, name='token_verify'),
    
    # 用户认证相关
    path('register/', views.register, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.UserProfileView.as_view(), name='profile'),
    path('change-password/', views.change_password, name='change_password'),
    path('user-info/', views.user_info, name='user_info'),
]
