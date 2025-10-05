"""
人工智能系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class AISystem(models.Model):
    """AI系统"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='AI系统名称')
    description = models.TextField(verbose_name='AI系统描述')
    
    # 系统配置
    system_type = models.CharField(max_length=50, verbose_name='系统类型', choices=[
        ('nlp', '自然语言处理'),
        ('computer_vision', '计算机视觉'),
        ('speech_recognition', '语音识别'),
        ('machine_learning', '机器学习'),
        ('deep_learning', '深度学习'),
        ('reinforcement_learning', '强化学习'),
        ('expert_system', '专家系统'),
        ('neural_network', '神经网络'),
    ])
    
    # AI配置
    model_name = models.CharField(max_length=200, verbose_name='模型名称')
    model_version = models.CharField(max_length=50, verbose_name='模型版本')
    model_config = models.JSONField(default=dict, verbose_name='模型配置')
    parameters = models.JSONField(default=dict, verbose_name='模型参数')
    
    # 系统状态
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
        verbose_name = 'AI系统'
        verbose_name_plural = 'AI系统'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system_type', 'status']),
            models.Index(fields=['model_name', 'model_version']),
        ]


class AITask(models.Model):
    """AI任务"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(AISystem, on_delete=models.CASCADE, related_name='ai_tasks')
    
    # 任务信息
    name = models.CharField(max_length=200, verbose_name='任务名称')
    description = models.TextField(verbose_name='任务描述')
    task_type = models.CharField(max_length=50, verbose_name='任务类型', choices=[
        ('classification', '分类'),
        ('regression', '回归'),
        ('clustering', '聚类'),
        ('anomaly_detection', '异常检测'),
        ('recommendation', '推荐'),
        ('prediction', '预测'),
        ('optimization', '优化'),
        ('generation', '生成'),
    ])
    
    # 任务配置
    input_data = models.JSONField(default=dict, verbose_name='输入数据')
    output_format = models.JSONField(default=dict, verbose_name='输出格式')
    task_config = models.JSONField(default=dict, verbose_name='任务配置')
    
    # 任务状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ], default='pending')
    
    # 任务结果
    result = models.JSONField(default=dict, verbose_name='任务结果')
    confidence = models.FloatField(null=True, blank=True, verbose_name='置信度')
    processing_time = models.FloatField(null=True, blank=True, verbose_name='处理时间(秒)')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'AI任务'
        verbose_name_plural = 'AI任务'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system', 'task_type']),
            models.Index(fields=['status', 'started_at']),
        ]


class AIDataset(models.Model):
    """AI数据集"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='数据集名称')
    description = models.TextField(verbose_name='数据集描述')
    
    # 数据集信息
    dataset_type = models.CharField(max_length=50, verbose_name='数据集类型', choices=[
        ('training', '训练集'),
        ('validation', '验证集'),
        ('test', '测试集'),
        ('production', '生产集'),
    ])
    
    # 数据集配置
    data_format = models.CharField(max_length=20, verbose_name='数据格式', choices=[
        ('json', 'JSON'),
        ('csv', 'CSV'),
        ('xml', 'XML'),
        ('text', '文本'),
        ('image', '图像'),
        ('audio', '音频'),
        ('video', '视频'),
    ])
    
    # 数据集文件
    file_path = models.CharField(max_length=500, verbose_name='文件路径')
    file_size = models.BigIntegerField(verbose_name='文件大小(字节)')
    
    # 数据集统计
    sample_count = models.IntegerField(default=0, verbose_name='样本数量')
    feature_count = models.IntegerField(default=0, verbose_name='特征数量')
    label_count = models.IntegerField(default=0, verbose_name='标签数量')
    
    # 数据集状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('uploading', '上传中'),
        ('processing', '处理中'),
        ('ready', '就绪'),
        ('error', '错误'),
    ], default='uploading')
    
    # 时间信息
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='处理时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'AI数据集'
        verbose_name_plural = 'AI数据集'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['dataset_type', 'status']),
            models.Index(fields=['data_format', 'status']),
        ]


class AIModel(models.Model):
    """AI模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(AISystem, on_delete=models.CASCADE, related_name='ai_models')
    
    # 模型信息
    name = models.CharField(max_length=200, verbose_name='模型名称')
    description = models.TextField(verbose_name='模型描述')
    model_type = models.CharField(max_length=50, verbose_name='模型类型', choices=[
        ('linear', '线性模型'),
        ('tree', '树模型'),
        ('neural_network', '神经网络'),
        ('svm', '支持向量机'),
        ('naive_bayes', '朴素贝叶斯'),
        ('random_forest', '随机森林'),
        ('gradient_boosting', '梯度提升'),
        ('deep_learning', '深度学习'),
    ])
    
    # 模型配置
    architecture = models.JSONField(default=dict, verbose_name='模型架构')
    hyperparameters = models.JSONField(default=dict, verbose_name='超参数')
    training_config = models.JSONField(default=dict, verbose_name='训练配置')
    
    # 模型状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('training', '训练中'),
        ('trained', '已训练'),
        ('deployed', '已部署'),
        ('archived', '已归档'),
    ], default='draft')
    
    # 模型文件
    model_file = models.FileField(upload_to='ai_models/', null=True, blank=True, verbose_name='模型文件')
    model_size = models.BigIntegerField(null=True, blank=True, verbose_name='模型大小(字节)')
    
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
        verbose_name = 'AI模型'
        verbose_name_plural = 'AI模型'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system', 'model_type']),
            models.Index(fields=['status', 'trained_at']),
        ]


class AIPrediction(models.Model):
    """AI预测"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE, related_name='ai_predictions')
    
    # 预测信息
    input_data = models.JSONField(default=dict, verbose_name='输入数据')
    prediction = models.JSONField(default=dict, verbose_name='预测结果')
    confidence = models.FloatField(null=True, blank=True, verbose_name='置信度')
    probability = models.JSONField(default=dict, verbose_name='概率分布')
    
    # 预测状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ], default='pending')
    
    # 处理信息
    processing_time = models.FloatField(null=True, blank=True, verbose_name='处理时间(毫秒)')
    error_message = models.TextField(null=True, blank=True, verbose_name='错误消息')
    
    # 时间信息
    requested_at = models.DateTimeField(auto_now_add=True, verbose_name='请求时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    class Meta:
        verbose_name = 'AI预测'
        verbose_name_plural = 'AI预测'
        ordering = ['-requested_at']
        indexes = [
            models.Index(fields=['model', 'status']),
            models.Index(fields=['status', 'requested_at']),
        ]


class AITraining(models.Model):
    """AI训练"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE, related_name='ai_trainings')
    dataset = models.ForeignKey(AIDataset, on_delete=models.CASCADE, related_name='ai_trainings')
    
    # 训练信息
    training_type = models.CharField(max_length=50, verbose_name='训练类型', choices=[
        ('supervised', '监督学习'),
        ('unsupervised', '无监督学习'),
        ('semi_supervised', '半监督学习'),
        ('reinforcement', '强化学习'),
        ('transfer', '迁移学习'),
    ])
    
    # 训练配置
    training_config = models.JSONField(default=dict, verbose_name='训练配置')
    hyperparameters = models.JSONField(default=dict, verbose_name='超参数')
    
    # 训练状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待开始'),
        ('running', '运行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ], default='pending')
    
    # 训练进度
    progress = models.FloatField(default=0, verbose_name='训练进度(%)')
    current_epoch = models.IntegerField(default=0, verbose_name='当前轮次')
    total_epochs = models.IntegerField(default=0, verbose_name='总轮次')
    
    # 训练结果
    training_loss = models.FloatField(null=True, blank=True, verbose_name='训练损失')
    validation_loss = models.FloatField(null=True, blank=True, verbose_name='验证损失')
    training_accuracy = models.FloatField(null=True, blank=True, verbose_name='训练准确率')
    validation_accuracy = models.FloatField(null=True, blank=True, verbose_name='验证准确率')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='训练时长(秒)')
    
    # 错误信息
    error_message = models.TextField(null=True, blank=True, verbose_name='错误消息')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'AI训练'
        verbose_name_plural = 'AI训练'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['model', 'dataset']),
            models.Index(fields=['status', 'started_at']),
        ]


class AIEvaluation(models.Model):
    """AI评估"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE, related_name='ai_evaluations')
    dataset = models.ForeignKey(AIDataset, on_delete=models.CASCADE, related_name='ai_evaluations')
    
    # 评估信息
    evaluation_type = models.CharField(max_length=50, verbose_name='评估类型', choices=[
        ('accuracy', '准确率评估'),
        ('precision_recall', '精确率召回率'),
        ('f1_score', 'F1分数'),
        ('confusion_matrix', '混淆矩阵'),
        ('roc_auc', 'ROC AUC'),
        ('cross_validation', '交叉验证'),
        ('holdout', '留出法'),
        ('bootstrap', '自助法'),
    ])
    
    # 评估配置
    evaluation_config = models.JSONField(default=dict, verbose_name='评估配置')
    metrics = models.JSONField(default=list, verbose_name='评估指标')
    
    # 评估状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待评估'),
        ('running', '评估中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ], default='pending')
    
    # 评估结果
    results = models.JSONField(default=dict, verbose_name='评估结果')
    metrics_scores = models.JSONField(default=dict, verbose_name='指标分数')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='评估时长(秒)')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'AI评估'
        verbose_name_plural = 'AI评估'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['model', 'dataset']),
            models.Index(fields=['evaluation_type', 'status']),
        ]


class AIExperiment(models.Model):
    """AI实验"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='实验名称')
    description = models.TextField(verbose_name='实验描述')
    
    # 实验配置
    experiment_type = models.CharField(max_length=50, verbose_name='实验类型', choices=[
        ('ab_test', 'A/B测试'),
        ('hyperparameter_tuning', '超参数调优'),
        ('feature_selection', '特征选择'),
        ('model_comparison', '模型比较'),
        ('cross_validation', '交叉验证'),
        ('ensemble', '集成学习'),
        ('custom', '自定义实验'),
    ])
    
    # 实验参数
    parameters = models.JSONField(default=dict, verbose_name='实验参数')
    config = models.JSONField(default=dict, verbose_name='实验配置')
    
    # 实验状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('running', '运行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ], default='draft')
    
    # 实验结果
    results = models.JSONField(default=dict, verbose_name='实验结果')
    best_model = models.CharField(max_length=200, null=True, blank=True, verbose_name='最佳模型')
    best_score = models.FloatField(null=True, blank=True, verbose_name='最佳分数')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='实验时长(秒)')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'AI实验'
        verbose_name_plural = 'AI实验'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['experiment_type', 'status']),
            models.Index(fields=['status', 'started_at']),
        ]


class AIDeployment(models.Model):
    """AI部署"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE, related_name='ai_deployments')
    
    # 部署信息
    name = models.CharField(max_length=200, verbose_name='部署名称')
    description = models.TextField(verbose_name='部署描述')
    deployment_type = models.CharField(max_length=50, verbose_name='部署类型', choices=[
        ('api', 'API服务'),
        ('batch', '批处理'),
        ('streaming', '流处理'),
        ('edge', '边缘计算'),
        ('mobile', '移动端'),
        ('web', 'Web端'),
    ])
    
    # 部署配置
    environment = models.CharField(max_length=50, verbose_name='部署环境', choices=[
        ('development', '开发环境'),
        ('staging', '测试环境'),
        ('production', '生产环境'),
    ])
    
    # 部署配置
    config = models.JSONField(default=dict, verbose_name='部署配置')
    resources = models.JSONField(default=dict, verbose_name='资源配置')
    
    # 部署状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待部署'),
        ('deploying', '部署中'),
        ('running', '运行中'),
        ('stopped', '已停止'),
        ('failed', '失败'),
    ], default='pending')
    
    # 部署信息
    endpoint = models.URLField(null=True, blank=True, verbose_name='端点')
    health_check_url = models.URLField(null=True, blank=True, verbose_name='健康检查URL')
    
    # 时间信息
    deployed_at = models.DateTimeField(null=True, blank=True, verbose_name='部署时间')
    stopped_at = models.DateTimeField(null=True, blank=True, verbose_name='停止时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'AI部署'
        verbose_name_plural = 'AI部署'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['model', 'deployment_type']),
            models.Index(fields=['environment', 'status']),
        ]
