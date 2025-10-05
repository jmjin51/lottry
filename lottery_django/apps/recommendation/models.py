"""
智能推荐系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()


class RecommendationProfile(models.Model):
    """用户推荐画像"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='recommendation_profile')
    
    # 偏好设置
    preferred_lottery_types = models.JSONField(default=list, verbose_name='偏好彩票类型')
    preferred_bet_amounts = models.JSONField(default=list, verbose_name='偏好投注金额')
    preferred_bet_times = models.JSONField(default=list, verbose_name='偏好投注时间')
    
    # 行为特征
    risk_tolerance = models.CharField(max_length=20, verbose_name='风险承受能力', choices=[
        ('low', '低风险'),
        ('medium', '中等风险'),
        ('high', '高风险'),
    ], default='medium')
    
    activity_level = models.CharField(max_length=20, verbose_name='活跃程度', choices=[
        ('low', '低活跃'),
        ('medium', '中等活跃'),
        ('high', '高活跃'),
    ], default='medium')
    
    # 统计信息
    total_bets = models.IntegerField(default=0, verbose_name='总投注次数')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='总投注金额')
    win_rate = models.FloatField(default=0, verbose_name='胜率')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '推荐画像'
        verbose_name_plural = '推荐画像'


class RecommendationRule(models.Model):
    """推荐规则"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='规则名称')
    description = models.TextField(verbose_name='规则描述')
    
    # 规则条件
    user_conditions = models.JSONField(default=dict, verbose_name='用户条件')
    lottery_conditions = models.JSONField(default=dict, verbose_name='彩票条件')
    
    # 推荐内容
    recommendation_type = models.CharField(max_length=50, verbose_name='推荐类型', choices=[
        ('lottery', '彩票推荐'),
        ('bet_amount', '投注金额推荐'),
        ('bet_time', '投注时间推荐'),
        ('strategy', '策略推荐'),
    ])
    
    recommendation_content = models.JSONField(default=dict, verbose_name='推荐内容')
    priority = models.IntegerField(default=0, verbose_name='优先级')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '推荐规则'
        verbose_name_plural = '推荐规则'
        ordering = ['-priority', '-created_at']


class Recommendation(models.Model):
    """推荐记录"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recommendations')
    rule = models.ForeignKey(RecommendationRule, on_delete=models.CASCADE, related_name='recommendations')
    
    # 推荐内容
    recommendation_type = models.CharField(max_length=50, verbose_name='推荐类型')
    title = models.CharField(max_length=200, verbose_name='推荐标题')
    content = models.TextField(verbose_name='推荐内容')
    data = models.JSONField(default=dict, verbose_name='推荐数据')
    
    # 用户反馈
    is_viewed = models.BooleanField(default=False, verbose_name='是否已查看')
    is_clicked = models.BooleanField(default=False, verbose_name='是否已点击')
    is_accepted = models.BooleanField(default=False, verbose_name='是否已接受')
    feedback_score = models.IntegerField(null=True, blank=True, verbose_name='反馈评分')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    viewed_at = models.DateTimeField(null=True, blank=True, verbose_name='查看时间')
    clicked_at = models.DateTimeField(null=True, blank=True, verbose_name='点击时间')
    
    class Meta:
        verbose_name = '推荐记录'
        verbose_name_plural = '推荐记录'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'recommendation_type']),
            models.Index(fields=['created_at']),
        ]


class UserSimilarity(models.Model):
    """用户相似度"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user1 = models.ForeignKey(User, on_delete=models.CASCADE, related_name='similarities_as_user1')
    user2 = models.ForeignKey(User, on_delete=models.CASCADE, related_name='similarities_as_user2')
    similarity_score = models.FloatField(verbose_name='相似度分数')
    similarity_type = models.CharField(max_length=50, verbose_name='相似度类型', choices=[
        ('behavior', '行为相似度'),
        ('preference', '偏好相似度'),
        ('demographic', '人口统计学相似度'),
    ])
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '用户相似度'
        verbose_name_plural = '用户相似度'
        unique_together = ['user1', 'user2', 'similarity_type']
        indexes = [
            models.Index(fields=['user1', 'similarity_type']),
            models.Index(fields=['similarity_score']),
        ]


class RecommendationFeedback(models.Model):
    """推荐反馈"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recommendation_feedbacks')
    recommendation = models.ForeignKey(Recommendation, on_delete=models.CASCADE, related_name='feedbacks')
    
    # 反馈内容
    feedback_type = models.CharField(max_length=50, verbose_name='反馈类型', choices=[
        ('positive', '正面反馈'),
        ('negative', '负面反馈'),
        ('neutral', '中性反馈'),
    ])
    feedback_content = models.TextField(verbose_name='反馈内容')
    rating = models.IntegerField(verbose_name='评分', choices=[
        (1, '1星'),
        (2, '2星'),
        (3, '3星'),
        (4, '4星'),
        (5, '5星'),
    ])
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '推荐反馈'
        verbose_name_plural = '推荐反馈'
        ordering = ['-created_at']
