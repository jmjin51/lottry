"""
智能推荐系统URL配置
"""
from django.urls import path
from . import views

app_name = 'recommendation'

urlpatterns = [
    # 推荐相关
    path('user/<int:user_id>/', views.get_user_recommendations, name='user_recommendations'),
    path('profile/<int:user_id>/', views.get_user_profile, name='user_profile'),
    path('profile/<int:user_id>/update/', views.update_user_profile, name='update_user_profile'),
    
    # 推荐规则
    path('rules/', views.get_recommendation_rules, name='recommendation_rules'),
    path('rules/<uuid:rule_id>/', views.get_recommendation_rule, name='recommendation_rule'),
    
    # 推荐反馈
    path('feedback/', views.submit_recommendation_feedback, name='submit_feedback'),
    path('feedback/<uuid:recommendation_id>/', views.get_recommendation_feedback, name='get_feedback'),
    
    # 用户相似度
    path('similarity/<int:user_id>/', views.get_similar_users, name='similar_users'),
    path('similarity/calculate/', views.calculate_user_similarity, name='calculate_similarity'),
]
