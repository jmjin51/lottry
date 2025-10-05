"""
机器学习预测模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class MLModel(models.Model):
    """机器学习模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='模型名称')
    description = models.TextField(verbose_name='模型描述')
    
    # 模型信息
    model_type = models.CharField(max_length=50, verbose_name='模型类型', choices=[
        ('classification', '分类'),
        ('regression', '回归'),
        ('clustering', '聚类'),
        ('anomaly_detection', '异常检测'),
        ('recommendation', '推荐'),
        ('time_series', '时间序列'),
        ('nlp', '自然语言处理'),
        ('computer_vision', '计算机视觉'),
    ])
    
    # 模型配置
    algorithm = models.CharField(max_length=100, verbose_name='算法')
    parameters = models.JSONField(default=dict, verbose_name='模型参数')
    config = models.JSONField(default=dict, verbose_name='模型配置')
    
    # 模型状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('training', '训练中'),
        ('trained', '已训练'),
        ('deployed', '已部署'),
        ('archived', '已归档'),
        ('error', '错误'),
    ], default='draft')
    
    # 模型文件
    model_file = models.FileField(upload_to='ml_models/', null=True, blank=True, verbose_name='模型文件')
    model_size = models.BigIntegerField(null=True, blank=True, verbose_name='模型大小(字节)')
    
    # 性能指标
    accuracy = models.FloatField(null=True, blank=True, verbose_name='准确率')
    precision = models.FloatField(null=True, blank=True, verbose_name='精确率')
    recall = models.FloatField(null=True, blank=True, verbose_name='召回率')
    f1_score = models.FloatField(null=True, blank=True, verbose_name='F1分数')
    mse = models.FloatField(null=True, blank=True, verbose_name='均方误差')
    mae = models.FloatField(null=True, blank=True, verbose_name='平均绝对误差')
    
    # 时间信息
    trained_at = models.DateTimeField(null=True, blank=True, verbose_name='训练时间')
    deployed_at = models.DateTimeField(null=True, blank=True, verbose_name='部署时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '机器学习模型'
        verbose_name_plural = '机器学习模型'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['model_type', 'status']),
            models.Index(fields=['algorithm', 'status']),
        ]


class MLDataset(models.Model):
    """机器学习数据集"""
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
    schema = models.JSONField(default=dict, verbose_name='数据模式')
    features = models.JSONField(default=list, verbose_name='特征列表')
    target = models.CharField(max_length=100, null=True, blank=True, verbose_name='目标变量')
    
    # 数据集文件
    data_file = models.FileField(upload_to='ml_datasets/', null=True, blank=True, verbose_name='数据文件')
    file_size = models.BigIntegerField(null=True, blank=True, verbose_name='文件大小(字节)')
    file_format = models.CharField(max_length=20, verbose_name='文件格式', choices=[
        ('csv', 'CSV'),
        ('json', 'JSON'),
        ('parquet', 'Parquet'),
        ('hdf5', 'HDF5'),
        ('pickle', 'Pickle'),
    ])
    
    # 数据集统计
    row_count = models.BigIntegerField(default=0, verbose_name='行数')
    column_count = models.IntegerField(default=0, verbose_name='列数')
    missing_values = models.JSONField(default=dict, verbose_name='缺失值统计')
    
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
        verbose_name = '机器学习数据集'
        verbose_name_plural = '机器学习数据集'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['dataset_type', 'status']),
            models.Index(fields=['file_format', 'status']),
        ]


class MLTrainingJob(models.Model):
    """机器学习训练任务"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='训练任务名称')
    description = models.TextField(verbose_name='训练任务描述')
    
    # 训练配置
    model = models.ForeignKey(MLModel, on_delete=models.CASCADE, related_name='training_jobs')
    training_dataset = models.ForeignKey(MLDataset, on_delete=models.CASCADE, related_name='training_jobs')
    validation_dataset = models.ForeignKey(MLDataset, on_delete=models.SET_NULL, null=True, blank=True, related_name='validation_jobs')
    
    # 训练参数
    hyperparameters = models.JSONField(default=dict, verbose_name='超参数')
    training_config = models.JSONField(default=dict, verbose_name='训练配置')
    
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
        verbose_name = '机器学习训练任务'
        verbose_name_plural = '机器学习训练任务'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['model', 'status']),
            models.Index(fields=['status', 'started_at']),
        ]


class MLPrediction(models.Model):
    """机器学习预测"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model = models.ForeignKey(MLModel, on_delete=models.CASCADE, related_name='predictions')
    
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
        verbose_name = '机器学习预测'
        verbose_name_plural = '机器学习预测'
        ordering = ['-requested_at']
        indexes = [
            models.Index(fields=['model', 'status']),
            models.Index(fields=['status', 'requested_at']),
        ]


class MLFeature(models.Model):
    """机器学习特征"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='特征名称')
    description = models.TextField(verbose_name='特征描述')
    
    # 特征信息
    feature_type = models.CharField(max_length=50, verbose_name='特征类型', choices=[
        ('numerical', '数值型'),
        ('categorical', '分类型'),
        ('text', '文本型'),
        ('datetime', '日期时间型'),
        ('boolean', '布尔型'),
        ('array', '数组型'),
        ('object', '对象型'),
    ])
    
    # 特征配置
    data_type = models.CharField(max_length=20, verbose_name='数据类型')
    is_required = models.BooleanField(default=True, verbose_name='是否必需')
    default_value = models.TextField(null=True, blank=True, verbose_name='默认值')
    
    # 特征统计
    statistics = models.JSONField(default=dict, verbose_name='特征统计')
    missing_count = models.IntegerField(default=0, verbose_name='缺失值数量')
    unique_count = models.IntegerField(default=0, verbose_name='唯一值数量')
    
    # 特征状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '机器学习特征'
        verbose_name_plural = '机器学习特征'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['feature_type', 'is_active']),
            models.Index(fields=['is_required', 'is_active']),
        ]


class MLExperiment(models.Model):
    """机器学习实验"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='实验名称')
    description = models.TextField(verbose_name='实验描述')
    
    # 实验配置
    model_type = models.CharField(max_length=50, verbose_name='模型类型')
    algorithm = models.CharField(max_length=100, verbose_name='算法')
    hyperparameters = models.JSONField(default=dict, verbose_name='超参数')
    
    # 实验状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('running', '运行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ], default='draft')
    
    # 实验结果
    best_score = models.FloatField(null=True, blank=True, verbose_name='最佳分数')
    best_params = models.JSONField(default=dict, verbose_name='最佳参数')
    metrics = models.JSONField(default=dict, verbose_name='评估指标')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    duration = models.FloatField(null=True, blank=True, verbose_name='实验时长(秒)')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '机器学习实验'
        verbose_name_plural = '机器学习实验'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['model_type', 'status']),
            models.Index(fields=['status', 'started_at']),
        ]


class MLModelVersion(models.Model):
    """机器学习模型版本"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model = models.ForeignKey(MLModel, on_delete=models.CASCADE, related_name='versions')
    
    # 版本信息
    version = models.CharField(max_length=20, verbose_name='版本号')
    description = models.TextField(verbose_name='版本描述')
    
    # 版本配置
    model_file = models.FileField(upload_to='ml_model_versions/', verbose_name='模型文件')
    config = models.JSONField(default=dict, verbose_name='版本配置')
    
    # 版本状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('staging', '预发布'),
        ('production', '生产'),
        ('archived', '已归档'),
    ], default='draft')
    
    # 性能指标
    accuracy = models.FloatField(null=True, blank=True, verbose_name='准确率')
    precision = models.FloatField(null=True, blank=True, verbose_name='精确率')
    recall = models.FloatField(null=True, blank=True, verbose_name='召回率')
    f1_score = models.FloatField(null=True, blank=True, verbose_name='F1分数')
    
    # 部署信息
    is_deployed = models.BooleanField(default=False, verbose_name='是否已部署')
    deployed_at = models.DateTimeField(null=True, blank=True, verbose_name='部署时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '机器学习模型版本'
        verbose_name_plural = '机器学习模型版本'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['model', 'version']),
            models.Index(fields=['status', 'is_deployed']),
        ]


class MLModelDeployment(models.Model):
    """机器学习模型部署"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model_version = models.ForeignKey(MLModelVersion, on_delete=models.CASCADE, related_name='deployments')
    
    # 部署信息
    name = models.CharField(max_length=200, verbose_name='部署名称')
    description = models.TextField(verbose_name='部署描述')
    
    # 部署配置
    deployment_type = models.CharField(max_length=50, verbose_name='部署类型', choices=[
        ('api', 'API服务'),
        ('batch', '批处理'),
        ('streaming', '流处理'),
        ('edge', '边缘计算'),
    ])
    
    # 部署环境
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
        verbose_name = '机器学习模型部署'
        verbose_name_plural = '机器学习模型部署'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['model_version', 'status']),
            models.Index(fields=['deployment_type', 'environment']),
        ]