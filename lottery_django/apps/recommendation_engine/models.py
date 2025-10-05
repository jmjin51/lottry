"""
智能推荐引擎模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class RecommendationEngine(models.Model):
    """推荐引擎"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='推荐引擎名称')
    description = models.TextField(verbose_name='推荐引擎描述')
    
    # 引擎类型
    engine_type = models.CharField(max_length=50, verbose_name='引擎类型', choices=[
        ('collaborative_filtering', '协同过滤'),
        ('content_based', '基于内容'),
        ('hybrid', '混合推荐'),
        ('matrix_factorization', '矩阵分解'),
        ('deep_learning', '深度学习'),
        ('rule_based', '基于规则'),
    ])
    
    # 引擎配置
    config = models.JSONField(default=dict, verbose_name='引擎配置')
    parameters = models.JSONField(default=dict, verbose_name='引擎参数')
    
    # 引擎状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('training', '训练中'),
        ('ready', '就绪'),
        ('deployed', '已部署'),
        ('error', '错误'),
    ], default='draft')
    
    # 性能指标
    precision = models.FloatField(null=True, blank=True, verbose_name='精确率')
    recall = models.FloatField(null=True, blank=True, verbose_name='召回率')
    f1_score = models.FloatField(null=True, blank=True, verbose_name='F1分数')
    coverage = models.FloatField(null=True, blank=True, verbose_name='覆盖率')
    diversity = models.FloatField(null=True, blank=True, verbose_name='多样性')
    
    # 时间信息
    trained_at = models.DateTimeField(null=True, blank=True, verbose_name='训练时间')
    deployed_at = models.DateTimeField(null=True, blank=True, verbose_name='部署时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '推荐引擎'
        verbose_name_plural = '推荐引擎'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['engine_type', 'status']),
            models.Index(fields=['status', 'deployed_at']),
        ]


class RecommendationItem(models.Model):
    """推荐项目"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='项目名称')
    description = models.TextField(verbose_name='项目描述')
    
    # 项目信息
    item_type = models.CharField(max_length=50, verbose_name='项目类型', choices=[
        ('product', '产品'),
        ('service', '服务'),
        ('content', '内容'),
        ('event', '活动'),
        ('user', '用户'),
    ])
    
    # 项目属性
    attributes = models.JSONField(default=dict, verbose_name='项目属性')
    tags = models.JSONField(default=list, verbose_name='标签')
    categories = models.JSONField(default=list, verbose_name='分类')
    
    # 项目状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_featured = models.BooleanField(default=False, verbose_name='是否推荐')
    
    # 统计信息
    view_count = models.BigIntegerField(default=0, verbose_name='浏览次数')
    click_count = models.BigIntegerField(default=0, verbose_name='点击次数')
    purchase_count = models.BigIntegerField(default=0, verbose_name='购买次数')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '推荐项目'
        verbose_name_plural = '推荐项目'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['item_type', 'is_active']),
            models.Index(fields=['is_featured', 'is_active']),
        ]


class UserProfile(models.Model):
    """用户画像"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    
    # 用户画像
    demographics = models.JSONField(default=dict, verbose_name='人口统计信息')
    preferences = models.JSONField(default=dict, verbose_name='偏好设置')
    interests = models.JSONField(default=list, verbose_name='兴趣标签')
    behaviors = models.JSONField(default=dict, verbose_name='行为模式')
    
    # 用户特征
    features = models.JSONField(default=dict, verbose_name='用户特征')
    segments = models.JSONField(default=list, verbose_name='用户分段')
    
    # 画像状态
    is_complete = models.BooleanField(default=False, verbose_name='是否完整')
    confidence_score = models.FloatField(default=0, verbose_name='置信度分数')
    
    # 时间信息
    last_updated = models.DateTimeField(auto_now=True, verbose_name='最后更新时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '用户画像'
        verbose_name_plural = '用户画像'
        ordering = ['-last_updated']
        indexes = [
            models.Index(fields=['is_complete', 'confidence_score']),
            models.Index(fields=['last_updated']),
        ]


class UserInteraction(models.Model):
    """用户交互"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='interactions')
    item = models.ForeignKey(RecommendationItem, on_delete=models.CASCADE, related_name='interactions')
    
    # 交互信息
    interaction_type = models.CharField(max_length=50, verbose_name='交互类型', choices=[
        ('view', '浏览'),
        ('click', '点击'),
        ('like', '喜欢'),
        ('dislike', '不喜欢'),
        ('share', '分享'),
        ('purchase', '购买'),
        ('rating', '评分'),
        ('comment', '评论'),
    ])
    
    # 交互数据
    value = models.FloatField(null=True, blank=True, verbose_name='交互值')
    metadata = models.JSONField(default=dict, verbose_name='元数据')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '用户交互'
        verbose_name_plural = '用户交互'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'interaction_type']),
            models.Index(fields=['item', 'interaction_type']),
            models.Index(fields=['interaction_type', 'timestamp']),
        ]


class Recommendation(models.Model):
    """推荐结果"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recommendations')
    engine = models.ForeignKey(RecommendationEngine, on_delete=models.CASCADE, related_name='recommendations')
    
    # 推荐信息
    item = models.ForeignKey(RecommendationItem, on_delete=models.CASCADE, related_name='recommendations')
    score = models.FloatField(verbose_name='推荐分数')
    rank = models.IntegerField(verbose_name='推荐排名')
    
    # 推荐类型
    recommendation_type = models.CharField(max_length=50, verbose_name='推荐类型', choices=[
        ('personalized', '个性化推荐'),
        ('trending', '热门推荐'),
        ('similar', '相似推荐'),
        ('collaborative', '协同推荐'),
        ('content_based', '基于内容推荐'),
    ])
    
    # 推荐状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待处理'),
        ('delivered', '已送达'),
        ('viewed', '已查看'),
        ('clicked', '已点击'),
        ('dismissed', '已忽略'),
    ], default='pending')
    
    # 推荐效果
    is_clicked = models.BooleanField(default=False, verbose_name='是否点击')
    is_purchased = models.BooleanField(default=False, verbose_name='是否购买')
    feedback_score = models.FloatField(null=True, blank=True, verbose_name='反馈分数')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    delivered_at = models.DateTimeField(null=True, blank=True, verbose_name='送达时间')
    clicked_at = models.DateTimeField(null=True, blank=True, verbose_name='点击时间')
    
    class Meta:
        verbose_name = '推荐结果'
        verbose_name_plural = '推荐结果'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'engine']),
            models.Index(fields=['item', 'status']),
            models.Index(fields=['recommendation_type', 'score']),
        ]


class RecommendationRule(models.Model):
    """推荐规则"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='规则名称')
    description = models.TextField(verbose_name='规则描述')
    
    # 规则配置
    rule_type = models.CharField(max_length=50, verbose_name='规则类型', choices=[
        ('filter', '过滤规则'),
        ('boost', '提升规则'),
        ('exclude', '排除规则'),
        ('weight', '权重规则'),
        ('constraint', '约束规则'),
    ])
    
    # 规则条件
    conditions = models.JSONField(default=dict, verbose_name='规则条件')
    actions = models.JSONField(default=dict, verbose_name='规则动作')
    
    # 规则状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    priority = models.IntegerField(default=0, verbose_name='优先级')
    
    # 规则效果
    hit_count = models.BigIntegerField(default=0, verbose_name='命中次数')
    success_count = models.BigIntegerField(default=0, verbose_name='成功次数')
    success_rate = models.FloatField(default=0, verbose_name='成功率')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '推荐规则'
        verbose_name_plural = '推荐规则'
        ordering = ['-priority', '-created_at']
        indexes = [
            models.Index(fields=['rule_type', 'is_active']),
            models.Index(fields=['priority', 'is_active']),
        ]


class RecommendationFeedback(models.Model):
    """推荐反馈"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recommendation = models.ForeignKey(Recommendation, on_delete=models.CASCADE, related_name='feedbacks')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recommendation_feedbacks')
    
    # 反馈信息
    feedback_type = models.CharField(max_length=50, verbose_name='反馈类型', choices=[
        ('positive', '正面反馈'),
        ('negative', '负面反馈'),
        ('neutral', '中性反馈'),
        ('explicit', '显式反馈'),
        ('implicit', '隐式反馈'),
    ])
    
    # 反馈内容
    rating = models.FloatField(null=True, blank=True, verbose_name='评分')
    comment = models.TextField(null=True, blank=True, verbose_name='评论')
    reason = models.CharField(max_length=200, null=True, blank=True, verbose_name='反馈原因')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '推荐反馈'
        verbose_name_plural = '推荐反馈'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['recommendation', 'feedback_type']),
            models.Index(fields=['user', 'feedback_type']),
            models.Index(fields=['feedback_type', 'timestamp']),
        ]


class RecommendationExperiment(models.Model):
    """推荐实验"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='实验名称')
    description = models.TextField(verbose_name='实验描述')
    
    # 实验配置
    engines = models.JSONField(default=list, verbose_name='推荐引擎')
    traffic_split = models.JSONField(default=dict, verbose_name='流量分配')
    target_metrics = models.JSONField(default=list, verbose_name='目标指标')
    
    # 实验状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('running', '运行中'),
        ('completed', '已完成'),
        ('paused', '已暂停'),
        ('cancelled', '已取消'),
    ], default='draft')
    
    # 实验时间
    start_date = models.DateTimeField(verbose_name='开始时间')
    end_date = models.DateTimeField(verbose_name='结束时间')
    
    # 实验结果
    results = models.JSONField(default=dict, verbose_name='实验结果')
    winner = models.CharField(max_length=100, null=True, blank=True, verbose_name='获胜者')
    confidence_level = models.FloatField(null=True, blank=True, verbose_name='置信水平')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '推荐实验'
        verbose_name_plural = '推荐实验'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'start_date']),
            models.Index(fields=['start_date', 'end_date']),
        ]


class RecommendationAnalytics(models.Model):
    """推荐分析"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    engine = models.ForeignKey(RecommendationEngine, on_delete=models.CASCADE, related_name='analytics')
    
    # 分析指标
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('precision', '精确率'),
        ('recall', '召回率'),
        ('f1_score', 'F1分数'),
        ('coverage', '覆盖率'),
        ('diversity', '多样性'),
        ('novelty', '新颖性'),
        ('serendipity', '意外性'),
    ])
    
    # 分析维度
    dimensions = models.JSONField(default=dict, verbose_name='分析维度')
    
    # 时间信息
    date = models.DateField(verbose_name='日期')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '推荐分析'
        verbose_name_plural = '推荐分析'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['engine', 'metric_name']),
            models.Index(fields=['metric_type', 'date']),
            models.Index(fields=['date', 'timestamp']),
        ]
