"""
智能决策引擎模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class DecisionEngine(models.Model):
    """决策引擎"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='决策引擎名称')
    description = models.TextField(verbose_name='决策引擎描述')
    
    # 引擎配置
    engine_type = models.CharField(max_length=50, verbose_name='引擎类型', choices=[
        ('rule_based', '基于规则'),
        ('machine_learning', '机器学习'),
        ('expert_system', '专家系统'),
        ('fuzzy_logic', '模糊逻辑'),
        ('neural_network', '神经网络'),
        ('genetic_algorithm', '遗传算法'),
        ('swarm_intelligence', '群体智能'),
        ('hybrid', '混合决策'),
    ])
    
    # 引擎配置
    config = models.JSONField(default=dict, verbose_name='引擎配置')
    parameters = models.JSONField(default=dict, verbose_name='引擎参数')
    
    # 引擎状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('training', '训练中'),
        ('error', '错误'),
    ], default='active')
    
    # 性能指标
    accuracy = models.FloatField(null=True, blank=True, verbose_name='准确率')
    precision = models.FloatField(null=True, blank=True, verbose_name='精确率')
    recall = models.FloatField(null=True, blank=True, verbose_name='召回率')
    f1_score = models.FloatField(null=True, blank=True, verbose_name='F1分数')
    
    # 时间信息
    trained_at = models.DateTimeField(null=True, blank=True, verbose_name='训练时间')
    deployed_at = models.DateTimeField(null=True, blank=True, verbose_name='部署时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '决策引擎'
        verbose_name_plural = '决策引擎'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['engine_type', 'status']),
            models.Index(fields=['status', 'accuracy']),
        ]


class DecisionRule(models.Model):
    """决策规则"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    engine = models.ForeignKey(DecisionEngine, on_delete=models.CASCADE, related_name='decision_rules')
    
    # 规则信息
    name = models.CharField(max_length=200, verbose_name='规则名称')
    description = models.TextField(verbose_name='规则描述')
    rule_type = models.CharField(max_length=50, verbose_name='规则类型', choices=[
        ('if_then', 'IF-THEN规则'),
        ('fuzzy', '模糊规则'),
        ('probabilistic', '概率规则'),
        ('temporal', '时间规则'),
        ('spatial', '空间规则'),
        ('constraint', '约束规则'),
        ('optimization', '优化规则'),
        ('custom', '自定义规则'),
    ])
    
    # 规则配置
    conditions = models.JSONField(default=dict, verbose_name='规则条件')
    actions = models.JSONField(default=list, verbose_name='执行动作')
    priority = models.IntegerField(default=0, verbose_name='优先级')
    
    # 规则状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_automatic = models.BooleanField(default=True, verbose_name='是否自动执行')
    
    # 规则统计
    execution_count = models.IntegerField(default=0, verbose_name='执行次数')
    success_count = models.IntegerField(default=0, verbose_name='成功次数')
    failure_count = models.IntegerField(default=0, verbose_name='失败次数')
    success_rate = models.FloatField(default=0, verbose_name='成功率')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '决策规则'
        verbose_name_plural = '决策规则'
        ordering = ['-priority', '-created_at']
        indexes = [
            models.Index(fields=['engine', 'rule_type']),
            models.Index(fields=['is_active', 'priority']),
        ]


class DecisionContext(models.Model):
    """决策上下文"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='上下文名称')
    description = models.TextField(verbose_name='上下文描述')
    
    # 上下文信息
    context_type = models.CharField(max_length=50, verbose_name='上下文类型', choices=[
        ('user', '用户上下文'),
        ('system', '系统上下文'),
        ('environment', '环境上下文'),
        ('business', '业务上下文'),
        ('temporal', '时间上下文'),
        ('spatial', '空间上下文'),
        ('social', '社交上下文'),
        ('custom', '自定义上下文'),
    ])
    
    # 上下文数据
    data = models.JSONField(default=dict, verbose_name='上下文数据')
    metadata = models.JSONField(default=dict, verbose_name='元数据')
    
    # 上下文状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    
    # 时间信息
    last_updated = models.DateTimeField(auto_now=True, verbose_name='最后更新时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '决策上下文'
        verbose_name_plural = '决策上下文'
        ordering = ['-last_updated']
        indexes = [
            models.Index(fields=['context_type', 'is_active']),
            models.Index(fields=['is_public', 'last_updated']),
        ]


class DecisionRequest(models.Model):
    """决策请求"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    engine = models.ForeignKey(DecisionEngine, on_delete=models.CASCADE, related_name='decision_requests')
    context = models.ForeignKey(DecisionContext, on_delete=models.CASCADE, related_name='decision_requests')
    
    # 请求信息
    request_type = models.CharField(max_length=50, verbose_name='请求类型', choices=[
        ('classification', '分类决策'),
        ('regression', '回归决策'),
        ('optimization', '优化决策'),
        ('recommendation', '推荐决策'),
        ('prediction', '预测决策'),
        ('anomaly_detection', '异常检测'),
        ('risk_assessment', '风险评估'),
        ('custom', '自定义决策'),
    ])
    
    # 请求数据
    input_data = models.JSONField(default=dict, verbose_name='输入数据')
    parameters = models.JSONField(default=dict, verbose_name='请求参数')
    
    # 请求状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ], default='pending')
    
    # 请求结果
    result = models.JSONField(default=dict, verbose_name='决策结果')
    confidence = models.FloatField(null=True, blank=True, verbose_name='置信度')
    reasoning = models.TextField(null=True, blank=True, verbose_name='推理过程')
    
    # 时间信息
    requested_at = models.DateTimeField(auto_now_add=True, verbose_name='请求时间')
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='处理时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    processing_time = models.FloatField(null=True, blank=True, verbose_name='处理时长(秒)')
    
    # 请求人
    requested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='decision_requests', verbose_name='请求人')
    
    class Meta:
        verbose_name = '决策请求'
        verbose_name_plural = '决策请求'
        ordering = ['-requested_at']
        indexes = [
            models.Index(fields=['engine', 'context']),
            models.Index(fields=['request_type', 'status']),
            models.Index(fields=['requested_by', 'requested_at']),
        ]


class DecisionOutcome(models.Model):
    """决策结果"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.OneToOneField(DecisionRequest, on_delete=models.CASCADE, related_name='decision_outcome')
    
    # 结果信息
    outcome_type = models.CharField(max_length=50, verbose_name='结果类型', choices=[
        ('approved', '批准'),
        ('rejected', '拒绝'),
        ('pending', '待定'),
        ('conditional', '有条件'),
        ('escalated', '已升级'),
        ('custom', '自定义'),
    ])
    
    # 结果数据
    decision = models.JSONField(default=dict, verbose_name='决策结果')
    alternatives = models.JSONField(default=list, verbose_name='备选方案')
    rationale = models.TextField(verbose_name='决策理由')
    
    # 结果质量
    confidence = models.FloatField(verbose_name='置信度')
    uncertainty = models.FloatField(null=True, blank=True, verbose_name='不确定性')
    risk_level = models.CharField(max_length=20, verbose_name='风险等级', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 结果状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('final', '最终'),
        ('reviewed', '已审核'),
        ('implemented', '已实施'),
        ('cancelled', '已取消'),
    ], default='draft')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '决策结果'
        verbose_name_plural = '决策结果'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['outcome_type', 'status']),
            models.Index(fields=['confidence', 'risk_level']),
        ]


class DecisionFeedback(models.Model):
    """决策反馈"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    outcome = models.ForeignKey(DecisionOutcome, on_delete=models.CASCADE, related_name='decision_feedbacks')
    
    # 反馈信息
    feedback_type = models.CharField(max_length=50, verbose_name='反馈类型', choices=[
        ('positive', '正面反馈'),
        ('negative', '负面反馈'),
        ('neutral', '中性反馈'),
        ('suggestion', '建议'),
        ('complaint', '投诉'),
        ('praise', '表扬'),
        ('correction', '纠正'),
        ('improvement', '改进'),
    ])
    
    # 反馈内容
    rating = models.FloatField(null=True, blank=True, verbose_name='评分')
    comment = models.TextField(null=True, blank=True, verbose_name='评论')
    suggestion = models.TextField(null=True, blank=True, verbose_name='建议')
    
    # 反馈状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待处理'),
        ('reviewed', '已审核'),
        ('implemented', '已实施'),
        ('rejected', '已拒绝'),
    ], default='pending')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 反馈人
    feedback_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='decision_feedbacks', verbose_name='反馈人')
    
    class Meta:
        verbose_name = '决策反馈'
        verbose_name_plural = '决策反馈'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['outcome', 'feedback_type']),
            models.Index(fields=['status', 'created_at']),
        ]


class DecisionMetric(models.Model):
    """决策指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    engine = models.ForeignKey(DecisionEngine, on_delete=models.CASCADE, related_name='decision_metrics')
    
    # 指标信息
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    
    # 指标类型
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('accuracy', '准确率'),
        ('precision', '精确率'),
        ('recall', '召回率'),
        ('f1_score', 'F1分数'),
        ('response_time', '响应时间'),
        ('throughput', '吞吐量'),
        ('error_rate', '错误率'),
        ('satisfaction', '满意度'),
    ])
    
    # 指标标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '决策指标'
        verbose_name_plural = '决策指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['engine', 'metric_name']),
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class DecisionLog(models.Model):
    """决策日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    engine = models.ForeignKey(DecisionEngine, on_delete=models.CASCADE, related_name='decision_logs')
    request = models.ForeignKey(DecisionRequest, on_delete=models.CASCADE, related_name='decision_logs', null=True, blank=True)
    
    # 日志信息
    level = models.CharField(max_length=20, verbose_name='日志级别', choices=[
        ('debug', '调试'),
        ('info', '信息'),
        ('warning', '警告'),
        ('error', '错误'),
        ('critical', '严重'),
    ])
    
    # 日志内容
    message = models.TextField(verbose_name='日志消息')
    details = models.JSONField(default=dict, verbose_name='日志详情')
    
    # 日志来源
    source = models.CharField(max_length=100, verbose_name='日志来源')
    component = models.CharField(max_length=100, verbose_name='组件')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '决策日志'
        verbose_name_plural = '决策日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['engine', 'level']),
            models.Index(fields=['source', 'component']),
            models.Index(fields=['timestamp']),
        ]


class DecisionKnowledge(models.Model):
    """决策知识库"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200, verbose_name='知识标题')
    description = models.TextField(verbose_name='知识描述')
    
    # 知识分类
    category = models.CharField(max_length=50, verbose_name='知识分类', choices=[
        ('decision_rules', '决策规则'),
        ('best_practices', '最佳实践'),
        ('case_studies', '案例研究'),
        ('guidelines', '指导原则'),
        ('policies', '政策'),
        ('procedures', '程序'),
        ('lessons_learned', '经验教训'),
        ('troubleshooting', '故障排除'),
    ])
    
    # 知识内容
    content = models.TextField(verbose_name='知识内容')
    tags = models.JSONField(default=list, verbose_name='标签')
    
    # 知识状态
    is_public = models.BooleanField(default=True, verbose_name='是否公开')
    is_verified = models.BooleanField(default=False, verbose_name='是否验证')
    
    # 使用统计
    view_count = models.IntegerField(default=0, verbose_name='浏览次数')
    helpful_count = models.IntegerField(default=0, verbose_name='有用次数')
    not_helpful_count = models.IntegerField(default=0, verbose_name='无用次数')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_decision_knowledge')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '决策知识库'
        verbose_name_plural = '决策知识库'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category', 'is_public']),
            models.Index(fields=['created_by', 'is_verified']),
            models.Index(fields=['view_count']),
        ]
