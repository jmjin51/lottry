"""
实时数据流处理模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class StreamProcessor(models.Model):
    """流处理器"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='处理器名称')
    description = models.TextField(verbose_name='处理器描述')
    
    # 处理器类型
    processor_type = models.CharField(max_length=50, verbose_name='处理器类型', choices=[
        ('filter', '过滤器'),
        ('transform', '转换器'),
        ('aggregate', '聚合器'),
        ('join', '连接器'),
        ('window', '窗口处理器'),
        ('ml', '机器学习'),
        ('custom', '自定义'),
    ])
    
    # 处理器配置
    config = models.JSONField(default=dict, verbose_name='处理器配置')
    code = models.TextField(verbose_name='处理器代码')
    
    # 输入输出配置
    input_schema = models.JSONField(default=dict, verbose_name='输入模式')
    output_schema = models.JSONField(default=dict, verbose_name='输出模式')
    
    # 处理器状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('stopped', '已停止'),
        ('running', '运行中'),
        ('paused', '已暂停'),
        ('error', '错误'),
    ], default='stopped')
    
    # 性能配置
    parallelism = models.IntegerField(default=1, verbose_name='并行度')
    buffer_size = models.IntegerField(default=1000, verbose_name='缓冲区大小')
    timeout = models.IntegerField(default=30, verbose_name='超时时间(秒)')
    
    # 统计信息
    processed_count = models.BigIntegerField(default=0, verbose_name='处理数量')
    error_count = models.BigIntegerField(default=0, verbose_name='错误数量')
    last_processed = models.DateTimeField(null=True, blank=True, verbose_name='最后处理时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '流处理器'
        verbose_name_plural = '流处理器'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['processor_type', 'status']),
            models.Index(fields=['status', 'last_processed']),
        ]


class StreamPipeline(models.Model):
    """流管道"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='管道名称')
    description = models.TextField(verbose_name='管道描述')
    
    # 管道配置
    processors = models.JSONField(default=list, verbose_name='处理器列表')
    connections = models.JSONField(default=list, verbose_name='连接配置')
    
    # 管道状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('stopped', '已停止'),
        ('running', '运行中'),
        ('paused', '已暂停'),
        ('error', '错误'),
    ], default='stopped')
    
    # 管道设置
    is_auto_start = models.BooleanField(default=False, verbose_name='是否自动启动')
    is_auto_restart = models.BooleanField(default=True, verbose_name='是否自动重启')
    restart_delay = models.IntegerField(default=5, verbose_name='重启延迟(秒)')
    
    # 统计信息
    total_processed = models.BigIntegerField(default=0, verbose_name='总处理数量')
    total_errors = models.BigIntegerField(default=0, verbose_name='总错误数量')
    uptime = models.FloatField(default=0, verbose_name='运行时间(秒)')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='启动时间')
    stopped_at = models.DateTimeField(null=True, blank=True, verbose_name='停止时间')
    last_error = models.DateTimeField(null=True, blank=True, verbose_name='最后错误时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '流管道'
        verbose_name_plural = '流管道'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'is_auto_start']),
            models.Index(fields=['started_at', 'stopped_at']),
        ]


class StreamMessage(models.Model):
    """流消息"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pipeline = models.ForeignKey(StreamPipeline, on_delete=models.CASCADE, related_name='messages')
    
    # 消息信息
    message_type = models.CharField(max_length=100, verbose_name='消息类型')
    content = models.JSONField(default=dict, verbose_name='消息内容')
    headers = models.JSONField(default=dict, verbose_name='消息头')
    
    # 消息状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('processed', '已处理'),
        ('failed', '处理失败'),
        ('skipped', '已跳过'),
    ], default='pending')
    
    # 处理信息
    processor_id = models.CharField(max_length=100, null=True, blank=True, verbose_name='处理器ID')
    processing_time = models.FloatField(null=True, blank=True, verbose_name='处理时间(毫秒)')
    error_message = models.TextField(null=True, blank=True, verbose_name='错误消息')
    
    # 时间信息
    received_at = models.DateTimeField(auto_now_add=True, verbose_name='接收时间')
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='处理时间')
    
    class Meta:
        verbose_name = '流消息'
        verbose_name_plural = '流消息'
        ordering = ['-received_at']
        indexes = [
            models.Index(fields=['pipeline', 'status']),
            models.Index(fields=['message_type', 'received_at']),
            models.Index(fields=['status', 'processed_at']),
        ]


class StreamWindow(models.Model):
    """流窗口"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='窗口名称')
    description = models.TextField(verbose_name='窗口描述')
    
    # 窗口配置
    window_type = models.CharField(max_length=20, verbose_name='窗口类型', choices=[
        ('tumbling', '滚动窗口'),
        ('sliding', '滑动窗口'),
        ('session', '会话窗口'),
        ('global', '全局窗口'),
    ])
    
    # 窗口参数
    size = models.IntegerField(verbose_name='窗口大小(秒)')
    slide = models.IntegerField(verbose_name='滑动间隔(秒)')
    grace_period = models.IntegerField(default=0, verbose_name='宽限期(秒)')
    
    # 窗口状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    # 统计信息
    window_count = models.IntegerField(default=0, verbose_name='窗口数量')
    last_window = models.DateTimeField(null=True, blank=True, verbose_name='最后窗口时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '流窗口'
        verbose_name_plural = '流窗口'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['window_type', 'is_active']),
            models.Index(fields=['last_window']),
        ]


class StreamAggregation(models.Model):
    """流聚合"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='聚合名称')
    description = models.TextField(verbose_name='聚合描述')
    
    # 聚合配置
    aggregation_type = models.CharField(max_length=20, verbose_name='聚合类型', choices=[
        ('sum', '求和'),
        ('avg', '平均值'),
        ('min', '最小值'),
        ('max', '最大值'),
        ('count', '计数'),
        ('distinct', '去重计数'),
        ('percentile', '百分位数'),
        ('custom', '自定义'),
    ])
    
    # 聚合字段
    field_name = models.CharField(max_length=100, verbose_name='字段名')
    group_by = models.JSONField(default=list, verbose_name='分组字段')
    
    # 聚合配置
    config = models.JSONField(default=dict, verbose_name='聚合配置')
    
    # 聚合状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    # 统计信息
    result = models.JSONField(default=dict, verbose_name='聚合结果')
    last_updated = models.DateTimeField(auto_now=True, verbose_name='最后更新时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '流聚合'
        verbose_name_plural = '流聚合'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['aggregation_type', 'is_active']),
            models.Index(fields=['last_updated']),
        ]


class StreamAlert(models.Model):
    """流告警"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='告警名称')
    description = models.TextField(verbose_name='告警描述')
    
    # 告警配置
    condition = models.TextField(verbose_name='告警条件')
    threshold = models.FloatField(verbose_name='阈值')
    window_size = models.IntegerField(default=60, verbose_name='窗口大小(秒)')
    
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
        verbose_name = '流告警'
        verbose_name_plural = '流告警'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active', 'is_triggered']),
            models.Index(fields=['severity', 'triggered_at']),
        ]


class StreamMetric(models.Model):
    """流指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='指标名称')
    description = models.TextField(verbose_name='指标描述')
    
    # 指标配置
    metric_type = models.CharField(max_length=20, verbose_name='指标类型', choices=[
        ('counter', '计数器'),
        ('gauge', '仪表盘'),
        ('histogram', '直方图'),
        ('summary', '摘要'),
    ])
    
    # 指标值
    value = models.FloatField(verbose_name='指标值')
    labels = models.JSONField(default=dict, verbose_name='标签')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '流指标'
        verbose_name_plural = '流指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['name', 'timestamp']),
            models.Index(fields=['metric_type', 'timestamp']),
        ]


class StreamLog(models.Model):
    """流日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pipeline = models.ForeignKey(StreamPipeline, on_delete=models.CASCADE, related_name='logs')
    
    # 日志信息
    level = models.CharField(max_length=20, verbose_name='日志级别', choices=[
        ('debug', '调试'),
        ('info', '信息'),
        ('warning', '警告'),
        ('error', '错误'),
        ('critical', '严重'),
    ])
    
    message = models.TextField(verbose_name='日志消息')
    details = models.JSONField(default=dict, verbose_name='日志详情')
    
    # 时间戳
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '流日志'
        verbose_name_plural = '流日志'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['pipeline', 'level']),
            models.Index(fields=['level', 'timestamp']),
        ]