"""
智能推荐系统视图
"""
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import datetime, timedelta
import json

from .models import (
    RecommendationProfile, RecommendationRule, Recommendation,
    UserSimilarity, RecommendationFeedback
)
from .engine import RecommendationEngine

User = get_user_model()


class RecommendationView(View):
    """推荐视图"""
    
    def get(self, request, user_id):
        """获取用户推荐"""
        try:
            engine = RecommendationEngine()
            recommendations = engine.get_user_recommendations(user_id)
            
            return JsonResponse({
                'code': 200,
                'message': '推荐获取成功',
                'data': recommendations
            })
            
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'message': f'推荐获取失败: {str(e)}',
                'data': None
            }, status=500)


@require_http_methods(["GET"])
def get_user_recommendations(request, user_id):
    """获取用户推荐"""
    try:
        engine = RecommendationEngine()
        recommendations = engine.get_user_recommendations(user_id)
        
        return JsonResponse({
            'code': 200,
            'message': '推荐获取成功',
            'data': recommendations
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'推荐获取失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["GET"])
def get_user_profile(request, user_id):
    """获取用户画像"""
    try:
        user = User.objects.get(id=user_id)
        profile, created = RecommendationProfile.objects.get_or_create(user=user)
        
        return JsonResponse({
            'code': 200,
            'message': '用户画像获取成功',
            'data': {
                'user_id': user.id,
                'username': user.username,
                'preferred_lottery_types': profile.preferred_lottery_types,
                'preferred_bet_amounts': profile.preferred_bet_amounts,
                'preferred_bet_times': profile.preferred_bet_times,
                'risk_tolerance': profile.risk_tolerance,
                'activity_level': profile.activity_level,
                'total_bets': profile.total_bets,
                'total_amount': float(profile.total_amount),
                'win_rate': profile.win_rate,
                'created_at': profile.created_at.isoformat(),
                'updated_at': profile.updated_at.isoformat()
            }
        })
        
    except User.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '用户不存在',
            'data': None
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'用户画像获取失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["POST"])
@csrf_exempt
def update_user_profile(request, user_id):
    """更新用户画像"""
    try:
        data = json.loads(request.body)
        user = User.objects.get(id=user_id)
        
        engine = RecommendationEngine()
        engine.update_user_profile(user_id, data)
        
        return JsonResponse({
            'code': 200,
            'message': '用户画像更新成功',
            'data': None
        })
        
    except User.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '用户不存在',
            'data': None
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'用户画像更新失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["GET"])
def get_recommendation_rules(request):
    """获取推荐规则列表"""
    try:
        rules = RecommendationRule.objects.filter(is_active=True).order_by('-priority')
        
        return JsonResponse({
            'code': 200,
            'message': '推荐规则获取成功',
            'data': [
                {
                    'id': str(rule.id),
                    'name': rule.name,
                    'description': rule.description,
                    'recommendation_type': rule.recommendation_type,
                    'priority': rule.priority,
                    'created_at': rule.created_at.isoformat()
                } for rule in rules
            ]
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'推荐规则获取失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["GET"])
def get_recommendation_rule(request, rule_id):
    """获取推荐规则详情"""
    try:
        rule = RecommendationRule.objects.get(id=rule_id)
        
        return JsonResponse({
            'code': 200,
            'message': '推荐规则获取成功',
            'data': {
                'id': str(rule.id),
                'name': rule.name,
                'description': rule.description,
                'user_conditions': rule.user_conditions,
                'lottery_conditions': rule.lottery_conditions,
                'recommendation_type': rule.recommendation_type,
                'recommendation_content': rule.recommendation_content,
                'priority': rule.priority,
                'is_active': rule.is_active,
                'created_at': rule.created_at.isoformat(),
                'updated_at': rule.updated_at.isoformat()
            }
        })
        
    except RecommendationRule.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '推荐规则不存在',
            'data': None
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'推荐规则获取失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["POST"])
@csrf_exempt
def submit_recommendation_feedback(request):
    """提交推荐反馈"""
    try:
        data = json.loads(request.body)
        
        feedback = RecommendationFeedback.objects.create(
            user_id=data.get('user_id'),
            recommendation_id=data.get('recommendation_id'),
            feedback_type=data.get('feedback_type'),
            feedback_content=data.get('feedback_content', ''),
            rating=data.get('rating', 3)
        )
        
        return JsonResponse({
            'code': 200,
            'message': '推荐反馈提交成功',
            'data': {'feedback_id': str(feedback.id)}
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'推荐反馈提交失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["GET"])
def get_recommendation_feedback(request, recommendation_id):
    """获取推荐反馈"""
    try:
        feedbacks = RecommendationFeedback.objects.filter(
            recommendation_id=recommendation_id
        ).order_by('-created_at')
        
        return JsonResponse({
            'code': 200,
            'message': '推荐反馈获取成功',
            'data': [
                {
                    'id': str(f.id),
                    'user_id': f.user_id,
                    'feedback_type': f.feedback_type,
                    'feedback_content': f.feedback_content,
                    'rating': f.rating,
                    'created_at': f.created_at.isoformat()
                } for f in feedbacks
            ]
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'推荐反馈获取失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["GET"])
def get_similar_users(request, user_id):
    """获取相似用户"""
    try:
        similarities = UserSimilarity.objects.filter(
            user1_id=user_id
        ).order_by('-similarity_score')[:10]
        
        return JsonResponse({
            'code': 200,
            'message': '相似用户获取成功',
            'data': [
                {
                    'user_id': s.user2_id,
                    'username': s.user2.username,
                    'similarity_score': s.similarity_score,
                    'similarity_type': s.similarity_type,
                    'created_at': s.created_at.isoformat()
                } for s in similarities
            ]
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'相似用户获取失败: {str(e)}',
            'data': None
        }, status=500)


@require_http_methods(["POST"])
@csrf_exempt
def calculate_user_similarity(request):
    """计算用户相似度"""
    try:
        data = json.loads(request.body)
        user1_id = data.get('user1_id')
        user2_id = data.get('user2_id')
        
        engine = RecommendationEngine()
        similarity_score = engine.calculate_user_similarity(user1_id, user2_id)
        
        # 保存相似度记录
        user1 = User.objects.get(id=user1_id)
        user2 = User.objects.get(id=user2_id)
        
        similarity, created = UserSimilarity.objects.get_or_create(
            user1=user1,
            user2=user2,
            similarity_type='behavior',
            defaults={'similarity_score': similarity_score}
        )
        
        if not created:
            similarity.similarity_score = similarity_score
            similarity.save()
        
        return JsonResponse({
            'code': 200,
            'message': '用户相似度计算成功',
            'data': {
                'user1_id': user1_id,
                'user2_id': user2_id,
                'similarity_score': similarity_score,
                'created': created
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'用户相似度计算失败: {str(e)}',
            'data': None
        }, status=500)
