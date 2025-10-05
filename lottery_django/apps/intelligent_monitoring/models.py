"""
智能监控系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class MonitoringSystem(models.Model):
    """监控系统"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='监控系统名称')
    description = models.TextField(verbose_name='监控系统描述')
    
    # 系统配置
    system_type = models.CharField(max_length=50, verbose_name='系统类型', choices=[
        ('infrastructure', '基础设施监控'),
        ('application', '应用监控'),
        ('business', '业务监控'),
        ('security', '安全监控'),
        ('performance', '性能监控'),
        ('log', '日志监控'),
        ('comprehensive', '综合监控'),
    ])
    
    # 监控配置
    config = models.JSONField(default=dict, verbose_name='监控配置')
    metrics = models.JSONField(default=list, verbose_name='监控指标')
    alerts = models.JSONField(default=list, verbose_name='告警配置')
    
    # 系统状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 监控统计
    uptime = models.FloatField(default=0, verbose_name='运行时间(小时)')
    data_points = models.BigIntegerField(default=0, verbose_name='数据点数量')
    alert_count = models.IntegerField(default=0, verbose_name='告警数量')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '监控系统'
        verbose_name_plural = '监控系统'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system_type', 'status']),
            models.Index(fields=['status', 'uptime']),
        ]


class MonitoringMetric(models.Model):
    """监控指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(MonitoringSystem, on_delete=models.CASCADE, related_name='system_metrics')
    
    # 指标信息
    name = models.CharField(max_length=200, verbose_name='指标名称')
    description = models.TextField(verbose_name='指标描述')
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('counter', '计数器'),
        ('gauge', '仪表盘'),
        ('histogram', '直方图'),
        ('summary', '摘要'),
        ('rate', '速率'),
        ('ratio', '比率'),
    ])
    
    # 指标配置
    unit = models.CharField(max_length=20, verbose_name='单位')
    precision = models.IntegerField(default=2, verbose_name='精度')
    aggregation = models.CharField(max_length=20, verbose_name='聚合方式', choices=[
        ('sum', '求和'),
        ('avg', '平均值'),
        ('min', '最小值'),
        ('max', '最大值'),
        ('count', '计数'),
        ('last', '最新值'),
    ], default='avg')
    
    # 指标状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    
    # 指标值
    current_value = models.FloatField(default=0, verbose_name='当前值')
    last_updated = models.DateTimeField(auto_now=True, verbose_name='最后更新时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '监控指标'
        verbose_name_plural = '监控指标'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system', 'metric_type']),
            models.Index(fields=['is_active', 'is_public']),
            models.Index(fields=['last_updated']),
        ]


class MonitoringDataPoint(models.Model):
    """监控数据点"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    metric = models.ForeignKey(MonitoringMetric, on_delete=models.CASCADE, related_name='data_points')
    
    # 数据点信息
    value = models.FloatField(verbose_name='指标值')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    # 数据点标签
    tags = models.JSONField(default=dict, verbose_name='标签')
    
    # 数据点质量
    quality = models.CharField(max_length=20, verbose_name='数据质量', choices=[
        ('good', '良好'),
        ('warning', '警告'),
        ('bad', '不良'),
        ('unknown', '未知'),
    ], default='good')
    
    class Meta:
        verbose_name = '监控数据点'
        verbose_name_plural = '监控数据点'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['metric', 'timestamp']),
            models.Index(fields=['timestamp']),
            models.Index(fields=['quality', 'timestamp']),
        ]


class MonitoringAlert(models.Model):
    """监控告警"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(MonitoringSystem, on_delete=models.CASCADE, related_name='system_alerts')
    metric = models.ForeignKey(MonitoringMetric, on_delete=models.CASCADE, related_name='metric_alerts')
    
    # 告警信息
    alert_name = models.CharField(max_length=200, verbose_name='告警名称')
    description = models.TextField(verbose_name='告警描述')
    
    # 告警条件
    condition = models.CharField(max_length=20, verbose_name='告警条件', choices=[
        ('gt', '大于'),
        ('gte', '大于等于'),
        ('lt', '小于'),
        ('lte', '小于等于'),
        ('eq', '等于'),
        ('ne', '不等于'),
    ])
    threshold = models.FloatField(verbose_name='阈值')
    duration = models.IntegerField(default=0, verbose_name='持续时间(秒)')
    
    # 告警设置
    severity = models.CharField(max_length=20, verbose_name='严重程度', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 通知配置
    notification_channels = models.JSONField(default=list, verbose_name='通知渠道')
    recipients = models.JSONField(default=list, verbose_name='接收人')
    
    # 告警状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_triggered = models.BooleanField(default=False, verbose_name='是否触发')
    
    # 触发信息
    triggered_at = models.DateTimeField(null=True, blank=True, verbose_name='触发时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    trigger_count = models.IntegerField(default=0, verbose_name='触发次数')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '监控告警'
        verbose_name_plural = '监控告警'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system', 'metric']),
            models.Index(fields=['severity', 'is_triggered']),
            models.Index(fields=['triggered_at', 'resolved_at']),
        ]


class MonitoringDashboard(models.Model):
    """监控仪表板"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='仪表板名称')
    description = models.TextField(verbose_name='仪表板描述')
    
    # 仪表板配置
    layout = models.JSONField(default=dict, verbose_name='布局配置')
    widgets = models.JSONField(default=list, verbose_name='组件列表')
    filters = models.JSONField(default=dict, verbose_name='过滤器配置')
    
    # 仪表板设置
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    is_shared = models.BooleanField(default=False, verbose_name='是否共享')
    shared_users = models.JSONField(default=list, verbose_name='共享用户')
    
    # 仪表板状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_default = models.BooleanField(default=False, verbose_name='是否默认')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_dashboards')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '监控仪表板'
        verbose_name_plural = '监控仪表板'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['created_by', 'is_active']),
            models.Index(fields=['is_public', 'is_shared']),
        ]


class MonitoringWidget(models.Model):
    """监控组件"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dashboard = models.ForeignKey(MonitoringDashboard, on_delete=models.CASCADE, related_name='dashboard_widgets')
    
    # 组件信息
    name = models.CharField(max_length=200, verbose_name='组件名称')
    widget_type = models.CharField(max_length=50, verbose_name='组件类型', choices=[
        ('line_chart', '折线图'),
        ('bar_chart', '柱状图'),
        ('pie_chart', '饼图'),
        ('gauge', '仪表盘'),
        ('table', '表格'),
        ('metric', '指标'),
        ('map', '地图'),
        ('text', '文本'),
    ])
    
    # 组件配置
    config = models.JSONField(default=dict, verbose_name='组件配置')
    data_source = models.JSONField(default=dict, verbose_name='数据源配置')
    query = models.TextField(verbose_name='查询语句')
    
    # 位置和大小
    position = models.JSONField(default=dict, verbose_name='位置配置')
    size = models.JSONField(default=dict, verbose_name='大小配置')
    
    # 组件状态
    is_visible = models.BooleanField(default=True, verbose_name='是否可见')
    is_refreshable = models.BooleanField(default=True, verbose_name='是否可刷新')
    refresh_interval = models.IntegerField(default=300, verbose_name='刷新间隔(秒)')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '监控组件'
        verbose_name_plural = '监控组件'
        ordering = ['position']
        indexes = [
            models.Index(fields=['dashboard', 'widget_type']),
            models.Index(fields=['is_visible', 'is_refreshable']),
        ]


class MonitoringReport(models.Model):
    """监控报告"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(MonitoringSystem, on_delete=models.CASCADE, related_name='reports')
    
    # 报告信息
    name = models.CharField(max_length=200, verbose_name='报告名称')
    description = models.TextField(verbose_name='报告描述')
    report_type = models.CharField(max_length=50, verbose_name='报告类型', choices=[
        ('daily', '日报'),
        ('weekly', '周报'),
        ('monthly', '月报'),
        ('quarterly', '季报'),
        ('yearly', '年报'),
        ('custom', '自定义'),
    ])
    
    # 报告内容
    content = models.JSONField(default=dict, verbose_name='报告内容')
    charts = models.JSONField(default=list, verbose_name='图表配置')
    metrics = models.JSONField(default=list, verbose_name='指标配置')
    
    # 报告设置
    is_scheduled = models.BooleanField(default=False, verbose_name='是否定时生成')
    schedule_config = models.JSONField(default=dict, verbose_name='定时配置')
    recipients = models.JSONField(default=list, verbose_name='接收人')
    
    # 报告状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('draft', '草稿'),
        ('published', '已发布'),
        ('archived', '已归档'),
    ], default='draft')
    
    # 生成信息
    generated_at = models.DateTimeField(null=True, blank=True, verbose_name='生成时间')
    file_path = models.CharField(max_length=500, null=True, blank=True, verbose_name='文件路径')
    file_size = models.BigIntegerField(null=True, blank=True, verbose_name='文件大小')
    
    # 创建者
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_reports')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '监控报告'
        verbose_name_plural = '监控报告'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['system', 'status']),
            models.Index(fields=['report_type', 'is_scheduled']),
        ]


class MonitoringAnomaly(models.Model):
    """监控异常"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(MonitoringSystem, on_delete=models.CASCADE, related_name='anomalies')
    metric = models.ForeignKey(MonitoringMetric, on_delete=models.CASCADE, related_name='anomalies')
    
    # 异常信息
    anomaly_type = models.CharField(max_length=50, verbose_name='异常类型', choices=[
        ('spike', '峰值异常'),
        ('drop', '下降异常'),
        ('trend', '趋势异常'),
        ('pattern', '模式异常'),
        ('outlier', '离群值'),
        ('seasonal', '季节性异常'),
    ])
    
    # 异常内容
    description = models.TextField(verbose_name='异常描述')
    severity = models.CharField(max_length=20, verbose_name='严重程度', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ], default='medium')
    
    # 异常数据
    expected_value = models.FloatField(null=True, blank=True, verbose_name='期望值')
    actual_value = models.FloatField(verbose_name='实际值')
    deviation = models.FloatField(verbose_name='偏差')
    confidence = models.FloatField(verbose_name='置信度')
    
    # 异常状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('detected', '已检测'),
        ('investigating', '调查中'),
        ('resolved', '已解决'),
        ('false_positive', '误报'),
    ], default='detected')
    
    # 时间信息
    detected_at = models.DateTimeField(auto_now_add=True, verbose_name='检测时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    
    class Meta:
        verbose_name = '监控异常'
        verbose_name_plural = '监控异常'
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['system', 'metric']),
            models.Index(fields=['anomaly_type', 'severity']),
            models.Index(fields=['status', 'detected_at']),
        ]


class MonitoringPrediction(models.Model):
    """监控预测"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    system = models.ForeignKey(MonitoringSystem, on_delete=models.CASCADE, related_name='predictions')
    metric = models.ForeignKey(MonitoringMetric, on_delete=models.CASCADE, related_name='predictions')
    
    # 预测信息
    prediction_type = models.CharField(max_length=50, verbose_name='预测类型', choices=[
        ('forecast', '预测'),
        ('trend', '趋势'),
        ('anomaly', '异常预测'),
        ('capacity', '容量预测'),
        ('performance', '性能预测'),
    ])
    
    # 预测数据
    predicted_value = models.FloatField(verbose_name='预测值')
    confidence_interval = models.JSONField(default=dict, verbose_name='置信区间')
    prediction_horizon = models.IntegerField(verbose_name='预测时间范围(小时)')
    
    # 预测模型
    model_name = models.CharField(max_length=100, verbose_name='模型名称')
    model_version = models.CharField(max_length=50, verbose_name='模型版本')
    model_accuracy = models.FloatField(verbose_name='模型准确率')
    
    # 预测状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待预测'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ], default='pending')
    
    # 时间信息
    predicted_at = models.DateTimeField(auto_now_add=True, verbose_name='预测时间')
    target_time = models.DateTimeField(verbose_name='目标时间')
    
    class Meta:
        verbose_name = '监控预测'
        verbose_name_plural = '监控预测'
        ordering = ['-predicted_at']
        indexes = [
            models.Index(fields=['system', 'metric']),
            models.Index(fields=['prediction_type', 'status']),
            models.Index(fields=['target_time']),
        ]
