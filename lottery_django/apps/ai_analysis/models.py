"""
AI智能分析模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class AIAnalysisTask(models.Model):
    """AI分析任务"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='任务名称')
    description = models.TextField(verbose_name='任务描述')
    
    # 任务类型
    task_type = models.CharField(max_length=50, verbose_name='任务类型', choices=[
        ('prediction', '预测分析'),
        ('classification', '分类分析'),
        ('clustering', '聚类分析'),
        ('anomaly_detection', '异常检测'),
        ('recommendation', '推荐分析'),
        ('sentiment_analysis', '情感分析'),
    ])
    
    # 数据源
    data_source = models.CharField(max_length=100, verbose_name='数据源')
    data_config = models.JSONField(default=dict, verbose_name='数据配置')
    
    # 模型配置
    model_type = models.CharField(max_length=50, verbose_name='模型类型', choices=[
        ('neural_network', '神经网络'),
        ('random_forest', '随机森林'),
        ('svm', '支持向量机'),
        ('linear_regression', '线性回归'),
        ('logistic_regression', '逻辑回归'),
        ('kmeans', 'K均值聚类'),
        ('dbscan', 'DBSCAN聚类'),
    ])
    
    model_config = models.JSONField(default=dict, verbose_name='模型配置')
    hyperparameters = models.JSONField(default=dict, verbose_name='超参数')
    
    # 任务状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待处理'),
        ('running', '运行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ], default='pending')
    
    # 执行信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    execution_time = models.FloatField(null=True, blank=True, verbose_name='执行时间(秒)')
    
    # 结果
    results = models.JSONField(default=dict, verbose_name='分析结果')
    accuracy = models.FloatField(null=True, blank=True, verbose_name='准确率')
    precision = models.FloatField(null=True, blank=True, verbose_name='精确率')
    recall = models.FloatField(null=True, blank=True, verbose_name='召回率')
    f1_score = models.FloatField(null=True, blank=True, verbose_name='F1分数')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ai_tasks')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'AI分析任务'
        verbose_name_plural = 'AI分析任务'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['task_type', 'status']),
            models.Index(fields=['created_by', 'status']),
            models.Index(fields=['created_at']),
        ]


class AIModel(models.Model):
    """AI模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='模型名称')
    description = models.TextField(verbose_name='模型描述')
    
    # 模型信息
    model_type = models.CharField(max_length=50, verbose_name='模型类型')
    version = models.CharField(max_length=20, verbose_name='版本')
    framework = models.CharField(max_length=50, verbose_name='框架', choices=[
        ('tensorflow', 'TensorFlow'),
        ('pytorch', 'PyTorch'),
        ('scikit-learn', 'Scikit-learn'),
        ('xgboost', 'XGBoost'),
        ('lightgbm', 'LightGBM'),
    ])
    
    # 模型文件
    model_file = models.FileField(upload_to='ai_models/', verbose_name='模型文件')
    config_file = models.FileField(upload_to='ai_models/', verbose_name='配置文件')
    
    # 性能指标
    accuracy = models.FloatField(verbose_name='准确率')
    precision = models.FloatField(verbose_name='精确率')
    recall = models.FloatField(verbose_name='召回率')
    f1_score = models.FloatField(verbose_name='F1分数')
    
    # 训练信息
    training_data_size = models.IntegerField(verbose_name='训练数据量')
    training_time = models.FloatField(verbose_name='训练时间(秒)')
    features = models.JSONField(default=list, verbose_name='特征列表')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ai_models')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'AI模型'
        verbose_name_plural = 'AI模型'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['model_type', 'is_active']),
            models.Index(fields=['created_by']),
        ]


class AIPrediction(models.Model):
    """AI预测结果"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(AIAnalysisTask, on_delete=models.CASCADE, related_name='predictions')
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE, related_name='predictions')
    
    # 输入数据
    input_data = models.JSONField(verbose_name='输入数据')
    
    # 预测结果
    prediction = models.JSONField(verbose_name='预测结果')
    confidence = models.FloatField(verbose_name='置信度')
    probability = models.JSONField(default=dict, verbose_name='概率分布')
    
    # 元数据
    processing_time = models.FloatField(verbose_name='处理时间(毫秒)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = 'AI预测'
        verbose_name_plural = 'AI预测'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['task', 'model']),
            models.Index(fields=['created_at']),
        ]


class AITrainingData(models.Model):
    """AI训练数据"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='数据集名称')
    description = models.TextField(verbose_name='数据集描述')
    
    # 数据信息
    data_type = models.CharField(max_length=50, verbose_name='数据类型', choices=[
        ('user_behavior', '用户行为'),
        ('betting_history', '投注历史'),
        ('payment_data', '支付数据'),
        ('chat_messages', '聊天消息'),
        ('system_logs', '系统日志'),
    ])
    
    data_size = models.IntegerField(verbose_name='数据量')
    features = models.JSONField(default=list, verbose_name='特征列表')
    labels = models.JSONField(default=list, verbose_name='标签列表')
    
    # 数据文件
    data_file = models.FileField(upload_to='training_data/', verbose_name='数据文件')
    metadata_file = models.FileField(upload_to='training_data/', verbose_name='元数据文件')
    
    # 质量指标
    completeness = models.FloatField(verbose_name='完整性')
    accuracy = models.FloatField(verbose_name='准确性')
    consistency = models.FloatField(verbose_name='一致性')
    
    # 状态
    is_processed = models.BooleanField(default=False, verbose_name='是否已处理')
    is_validated = models.BooleanField(default=False, verbose_name='是否已验证')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='training_data')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'AI训练数据'
        verbose_name_plural = 'AI训练数据'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['data_type', 'is_processed']),
            models.Index(fields=['created_by']),
        ]


class AIInsight(models.Model):
    """AI洞察"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200, verbose_name='洞察标题')
    content = models.TextField(verbose_name='洞察内容')
    
    # 洞察类型
    insight_type = models.CharField(max_length=50, verbose_name='洞察类型', choices=[
        ('trend', '趋势分析'),
        ('pattern', '模式识别'),
        ('anomaly', '异常发现'),
        ('prediction', '预测结果'),
        ('recommendation', '建议'),
    ])
    
    # 数据源
    data_source = models.CharField(max_length=100, verbose_name='数据源')
    analysis_period = models.CharField(max_length=50, verbose_name='分析周期')
    
    # 洞察数据
    insights_data = models.JSONField(default=dict, verbose_name='洞察数据')
    visualizations = models.JSONField(default=list, verbose_name='可视化配置')
    
    # 重要性
    importance_score = models.FloatField(verbose_name='重要性评分')
    confidence_level = models.FloatField(verbose_name='置信度')
    
    # 状态
    is_verified = models.BooleanField(default=False, verbose_name='是否已验证')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ai_insights')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'AI洞察'
        verbose_name_plural = 'AI洞察'
        ordering = ['-importance_score', '-created_at']
        indexes = [
            models.Index(fields=['insight_type', 'is_verified']),
            models.Index(fields=['created_by']),
            models.Index(fields=['importance_score']),
        ]
