"""
智能推荐引擎
"""
from django.contrib.auth import get_user_model
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import datetime, timedelta
import math
import random
from typing import List, Dict, Any, Optional

from .models import (
    RecommendationProfile, RecommendationRule, Recommendation,
    UserSimilarity, RecommendationFeedback
)

User = get_user_model()


class RecommendationEngine:
    """推荐引擎"""
    
    def __init__(self):
        self.user_model = User
    
    def get_user_recommendations(self, user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """获取用户推荐"""
        try:
            user = self.user_model.objects.get(id=user_id)
            recommendations = []
            
            # 1. 基于规则的推荐
            rule_recommendations = self._get_rule_based_recommendations(user)
            recommendations.extend(rule_recommendations)
            
            # 2. 基于协同过滤的推荐
            cf_recommendations = self._get_collaborative_filtering_recommendations(user)
            recommendations.extend(cf_recommendations)
            
            # 3. 基于内容的推荐
            content_recommendations = self._get_content_based_recommendations(user)
            recommendations.extend(content_recommendations)
            
            # 4. 去重和排序
            recommendations = self._deduplicate_and_rank_recommendations(recommendations)
            
            return recommendations[:limit]
            
        except Exception as e:
            print(f"获取用户推荐失败: {e}")
            return []
    
    def _get_rule_based_recommendations(self, user: User) -> List[Dict[str, Any]]:
        """基于规则的推荐"""
        recommendations = []
        
        try:
            # 获取用户画像
            profile, created = RecommendationProfile.objects.get_or_create(user=user)
            
            # 获取活跃的推荐规则
            rules = RecommendationRule.objects.filter(is_active=True).order_by('-priority')
            
            for rule in rules:
                # 检查用户是否满足规则条件
                if self._check_user_conditions(user, profile, rule.user_conditions):
                    recommendation = {
                        'type': 'rule_based',
                        'rule_id': str(rule.id),
                        'recommendation_type': rule.recommendation_type,
                        'title': rule.name,
                        'content': rule.description,
                        'data': rule.recommendation_content,
                        'priority': rule.priority,
                        'score': self._calculate_rule_score(user, profile, rule)
                    }
                    recommendations.append(recommendation)
                    
        except Exception as e:
            print(f"基于规则的推荐失败: {e}")
        
        return recommendations
    
    def _get_collaborative_filtering_recommendations(self, user: User) -> List[Dict[str, Any]]:
        """基于协同过滤的推荐"""
        recommendations = []
        
        try:
            # 获取相似用户
            similar_users = self._get_similar_users(user, limit=5)
            
            for similar_user, similarity_score in similar_users:
                # 获取相似用户的偏好
                similar_profile = getattr(similar_user, 'recommendation_profile', None)
                if similar_profile:
                    recommendation = {
                        'type': 'collaborative_filtering',
                        'similar_user_id': similar_user.id,
                        'similarity_score': similarity_score,
                        'recommendation_type': 'lottery',
                        'title': f'与您相似的用户喜欢',
                        'content': f'基于相似用户 {similar_user.username} 的偏好推荐',
                        'data': {
                            'preferred_lottery_types': similar_profile.preferred_lottery_types,
                            'similarity_score': similarity_score
                        },
                        'score': similarity_score * 0.8
                    }
                    recommendations.append(recommendation)
                    
        except Exception as e:
            print(f"协同过滤推荐失败: {e}")
        
        return recommendations
    
    def _get_content_based_recommendations(self, user: User) -> List[Dict[str, Any]]:
        """基于内容的推荐"""
        recommendations = []
        
        try:
            # 获取用户画像
            profile, created = RecommendationProfile.objects.get_or_create(user=user)
            
            # 基于用户历史行为推荐
            if profile.preferred_lottery_types:
                recommendation = {
                    'type': 'content_based',
                    'recommendation_type': 'lottery',
                    'title': '基于您的偏好推荐',
                    'content': '根据您的历史投注偏好为您推荐',
                    'data': {
                        'preferred_types': profile.preferred_lottery_types,
                        'risk_tolerance': profile.risk_tolerance
                    },
                    'score': 0.7
                }
                recommendations.append(recommendation)
            
            # 基于投注金额推荐
            if profile.preferred_bet_amounts:
                recommendation = {
                    'type': 'content_based',
                    'recommendation_type': 'bet_amount',
                    'title': '推荐投注金额',
                    'content': '根据您的历史投注金额为您推荐',
                    'data': {
                        'recommended_amounts': profile.preferred_bet_amounts,
                        'total_amount': float(profile.total_amount)
                    },
                    'score': 0.6
                }
                recommendations.append(recommendation)
                
        except Exception as e:
            print(f"基于内容的推荐失败: {e}")
        
        return recommendations
    
    def _get_similar_users(self, user: User, limit: int = 5) -> List[tuple]:
        """获取相似用户"""
        try:
            # 获取用户相似度记录
            similarities = UserSimilarity.objects.filter(
                Q(user1=user) | Q(user2=user)
            ).order_by('-similarity_score')[:limit]
            
            similar_users = []
            for sim in similarities:
                similar_user = sim.user2 if sim.user1 == user else sim.user1
                similar_users.append((similar_user, sim.similarity_score))
            
            return similar_users
            
        except Exception as e:
            print(f"获取相似用户失败: {e}")
            return []
    
    def _check_user_conditions(self, user: User, profile: RecommendationProfile, conditions: Dict[str, Any]) -> bool:
        """检查用户是否满足条件"""
        try:
            # 检查用户属性条件
            if 'min_total_bets' in conditions:
                if profile.total_bets < conditions['min_total_bets']:
                    return False
            
            if 'min_total_amount' in conditions:
                if profile.total_amount < conditions['min_total_amount']:
                    return False
            
            if 'risk_tolerance' in conditions:
                if profile.risk_tolerance not in conditions['risk_tolerance']:
                    return False
            
            if 'activity_level' in conditions:
                if profile.activity_level not in conditions['activity_level']:
                    return False
            
            return True
            
        except Exception as e:
            print(f"检查用户条件失败: {e}")
            return False
    
    def _calculate_rule_score(self, user: User, profile: RecommendationProfile, rule: RecommendationRule) -> float:
        """计算规则分数"""
        try:
            base_score = rule.priority / 100.0
            
            # 根据用户画像调整分数
            if profile.activity_level == 'high':
                base_score += 0.1
            elif profile.activity_level == 'low':
                base_score -= 0.1
            
            if profile.risk_tolerance == 'high':
                base_score += 0.05
            
            return min(1.0, max(0.0, base_score))
            
        except Exception as e:
            print(f"计算规则分数失败: {e}")
            return 0.5
    
    def _deduplicate_and_rank_recommendations(self, recommendations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """去重和排序推荐"""
        try:
            # 去重
            seen = set()
            unique_recommendations = []
            
            for rec in recommendations:
                key = (rec.get('recommendation_type'), rec.get('title'))
                if key not in seen:
                    seen.add(key)
                    unique_recommendations.append(rec)
            
            # 按分数排序
            unique_recommendations.sort(key=lambda x: x.get('score', 0), reverse=True)
            
            return unique_recommendations
            
        except Exception as e:
            print(f"去重和排序推荐失败: {e}")
            return recommendations
    
    def update_user_profile(self, user_id: int, behavior_data: Dict[str, Any]):
        """更新用户画像"""
        try:
            user = self.user_model.objects.get(id=user_id)
            profile, created = RecommendationProfile.objects.get_or_create(user=user)
            
            # 更新统计信息
            if 'bet_amount' in behavior_data:
                profile.total_bets += 1
                profile.total_amount += behavior_data['bet_amount']
            
            if 'win' in behavior_data:
                # 更新胜率
                if profile.total_bets > 0:
                    profile.win_rate = (profile.win_rate * (profile.total_bets - 1) + (1 if behavior_data['win'] else 0)) / profile.total_bets
            
            # 更新偏好
            if 'lottery_type' in behavior_data:
                if behavior_data['lottery_type'] not in profile.preferred_lottery_types:
                    profile.preferred_lottery_types.append(behavior_data['lottery_type'])
            
            if 'bet_amount' in behavior_data:
                if behavior_data['bet_amount'] not in profile.preferred_bet_amounts:
                    profile.preferred_bet_amounts.append(behavior_data['bet_amount'])
            
            # 更新活跃程度
            recent_behaviors = profile.user.behaviors.filter(
                timestamp__gte=timezone.now() - timedelta(days=7)
            ).count()
            
            if recent_behaviors > 20:
                profile.activity_level = 'high'
            elif recent_behaviors > 5:
                profile.activity_level = 'medium'
            else:
                profile.activity_level = 'low'
            
            profile.save()
            
        except Exception as e:
            print(f"更新用户画像失败: {e}")
    
    def calculate_user_similarity(self, user1_id: int, user2_id: int) -> float:
        """计算用户相似度"""
        try:
            user1 = self.user_model.objects.get(id=user1_id)
            user2 = self.user_model.objects.get(id=user2_id)
            
            profile1, _ = RecommendationProfile.objects.get_or_create(user=user1)
            profile2, _ = RecommendationProfile.objects.get_or_create(user=user2)
            
            # 计算偏好相似度
            preference_similarity = self._calculate_preference_similarity(profile1, profile2)
            
            # 计算行为相似度
            behavior_similarity = self._calculate_behavior_similarity(user1, user2)
            
            # 综合相似度
            overall_similarity = (preference_similarity + behavior_similarity) / 2
            
            return overall_similarity
            
        except Exception as e:
            print(f"计算用户相似度失败: {e}")
            return 0.0
    
    def _calculate_preference_similarity(self, profile1: RecommendationProfile, profile2: RecommendationProfile) -> float:
        """计算偏好相似度"""
        try:
            # 彩票类型相似度
            types1 = set(profile1.preferred_lottery_types)
            types2 = set(profile2.preferred_lottery_types)
            
            if not types1 and not types2:
                return 0.5
            
            type_similarity = len(types1 & types2) / len(types1 | types2) if types1 | types2 else 0
            
            # 风险承受能力相似度
            risk_similarity = 1.0 if profile1.risk_tolerance == profile2.risk_tolerance else 0.0
            
            # 活跃程度相似度
            activity_similarity = 1.0 if profile1.activity_level == profile2.activity_level else 0.0
            
            return (type_similarity + risk_similarity + activity_similarity) / 3
            
        except Exception as e:
            print(f"计算偏好相似度失败: {e}")
            return 0.0
    
    def _calculate_behavior_similarity(self, user1: User, user2: User) -> float:
        """计算行为相似度"""
        try:
            # 获取用户行为统计
            behaviors1 = user1.behaviors.values('action_type').annotate(count=Count('id'))
            behaviors2 = user2.behaviors.values('action_type').annotate(count=Count('id'))
            
            # 构建行为向量
            all_actions = set()
            for behavior in behaviors1:
                all_actions.add(behavior['action_type'])
            for behavior in behaviors2:
                all_actions.add(behavior['action_type'])
            
            if not all_actions:
                return 0.5
            
            # 计算余弦相似度
            vector1 = []
            vector2 = []
            
            for action in all_actions:
                count1 = next((b['count'] for b in behaviors1 if b['action_type'] == action), 0)
                count2 = next((b['count'] for b in behaviors2 if b['action_type'] == action), 0)
                vector1.append(count1)
                vector2.append(count2)
            
            return self._cosine_similarity(vector1, vector2)
            
        except Exception as e:
            print(f"计算行为相似度失败: {e}")
            return 0.0
    
    def _cosine_similarity(self, vector1: List[float], vector2: List[float]) -> float:
        """计算余弦相似度"""
        try:
            if len(vector1) != len(vector2):
                return 0.0
            
            dot_product = sum(a * b for a, b in zip(vector1, vector2))
            magnitude1 = math.sqrt(sum(a * a for a in vector1))
            magnitude2 = math.sqrt(sum(b * b for b in vector2))
            
            if magnitude1 == 0 or magnitude2 == 0:
                return 0.0
            
            return dot_product / (magnitude1 * magnitude2)
            
        except Exception as e:
            print(f"计算余弦相似度失败: {e}")
            return 0.0
