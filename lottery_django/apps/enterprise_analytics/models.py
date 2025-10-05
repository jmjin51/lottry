"""
企业级分析系统模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class AnalyticsDashboard(models.Model):
    """分析仪表板"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='仪表板名称')
    description = models.TextField(verbose_name='仪表板描述')
    
    # 仪表板配置
    layout = models.JSONField(default=dict, verbose_name='布局配置')
    widgets = models.JSONField(default=list, verbose_name='组件列表')
    filters = models.JSONField(default=dict, verbose_name='过滤器配置')
    
    # 权限设置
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
        verbose_name = '分析仪表板'
        verbose_name_plural = '分析仪表板'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['created_by', 'is_active']),
            models.Index(fields=['is_public', 'is_shared']),
        ]


class AnalyticsWidget(models.Model):
    """分析组件"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dashboard = models.ForeignKey(AnalyticsDashboard, on_delete=models.CASCADE, related_name='dashboard_widgets')
    
    # 组件信息
    name = models.CharField(max_length=200, verbose_name='组件名称')
    widget_type = models.CharField(max_length=50, verbose_name='组件类型', choices=[
        ('chart', '图表'),
        ('table', '表格'),
        ('metric', '指标'),
        ('gauge', '仪表盘'),
        ('map', '地图'),
        ('text', '文本'),
        ('image', '图片'),
        ('video', '视频'),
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
        verbose_name = '分析组件'
        verbose_name_plural = '分析组件'
        ordering = ['position']
        indexes = [
            models.Index(fields=['dashboard', 'widget_type']),
            models.Index(fields=['is_visible', 'is_refreshable']),
        ]


class DataSource(models.Model):
    """数据源"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='数据源名称')
    description = models.TextField(verbose_name='数据源描述')
    
    # 数据源类型
    source_type = models.CharField(max_length=50, verbose_name='数据源类型', choices=[
        ('database', '数据库'),
        ('api', 'API接口'),
        ('file', '文件'),
        ('stream', '数据流'),
        ('cache', '缓存'),
        ('external', '外部系统'),
    ])
    
    # 连接配置
    connection_config = models.JSONField(default=dict, verbose_name='连接配置')
    authentication = models.JSONField(default=dict, verbose_name='认证配置')
    
    # 数据源状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('error', '错误'),
        ('maintenance', '维护中'),
    ], default='active')
    
    # 性能配置
    timeout = models.IntegerField(default=30, verbose_name='超时时间(秒)')
    retry_count = models.IntegerField(default=3, verbose_name='重试次数')
    cache_ttl = models.IntegerField(default=300, verbose_name='缓存TTL(秒)')
    
    # 时间信息
    last_connected = models.DateTimeField(null=True, blank=True, verbose_name='最后连接时间')
    last_error = models.DateTimeField(null=True, blank=True, verbose_name='最后错误时间')
    error_message = models.TextField(null=True, blank=True, verbose_name='错误消息')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '数据源'
        verbose_name_plural = '数据源'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['source_type', 'status']),
            models.Index(fields=['last_connected']),
        ]


class AnalyticsQuery(models.Model):
    """分析查询"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='查询名称')
    description = models.TextField(verbose_name='查询描述')
    
    # 查询配置
    data_source = models.ForeignKey(DataSource, on_delete=models.CASCADE, related_name='queries')
    query_sql = models.TextField(verbose_name='SQL查询')
    query_params = models.JSONField(default=dict, verbose_name='查询参数')
    
    # 查询类型
    query_type = models.CharField(max_length=50, verbose_name='查询类型', choices=[
        ('select', '选择查询'),
        ('aggregate', '聚合查询'),
        ('join', '连接查询'),
        ('subquery', '子查询'),
        ('cte', '公用表表达式'),
        ('window', '窗口函数'),
    ])
    
    # 查询配置
    cache_enabled = models.BooleanField(default=True, verbose_name='是否启用缓存')
    cache_ttl = models.IntegerField(default=300, verbose_name='缓存TTL(秒)')
    timeout = models.IntegerField(default=30, verbose_name='超时时间(秒)')
    
    # 查询状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    
    # 统计信息
    execution_count = models.IntegerField(default=0, verbose_name='执行次数')
    avg_execution_time = models.FloatField(default=0, verbose_name='平均执行时间(毫秒)')
    last_executed = models.DateTimeField(null=True, blank=True, verbose_name='最后执行时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '分析查询'
        verbose_name_plural = '分析查询'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['data_source', 'query_type']),
            models.Index(fields=['is_active', 'is_public']),
        ]


class AnalyticsMetric(models.Model):
    """分析指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='指标名称')
    description = models.TextField(verbose_name='指标描述')
    
    # 指标配置
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('counter', '计数器'),
        ('gauge', '仪表盘'),
        ('histogram', '直方图'),
        ('summary', '摘要'),
        ('rate', '速率'),
        ('ratio', '比率'),
    ])
    
    # 指标计算
    calculation_method = models.CharField(max_length=50, verbose_name='计算方法', choices=[
        ('sum', '求和'),
        ('avg', '平均值'),
        ('min', '最小值'),
        ('max', '最大值'),
        ('count', '计数'),
        ('distinct', '去重计数'),
        ('percentile', '百分位数'),
        ('custom', '自定义'),
    ])
    
    # 指标配置
    formula = models.TextField(verbose_name='计算公式')
    unit = models.CharField(max_length=20, verbose_name='单位')
    precision = models.IntegerField(default=2, verbose_name='精度')
    
    # 指标状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    
    # 统计信息
    value = models.FloatField(default=0, verbose_name='当前值')
    last_updated = models.DateTimeField(auto_now=True, verbose_name='最后更新时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '分析指标'
        verbose_name_plural = '分析指标'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['metric_type', 'is_active']),
            models.Index(fields=['last_updated']),
        ]


class AnalyticsReport(models.Model):
    """分析报告"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='报告名称')
    description = models.TextField(verbose_name='报告描述')
    
    # 报告配置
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
        verbose_name = '分析报告'
        verbose_name_plural = '分析报告'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['created_by', 'status']),
            models.Index(fields=['report_type', 'is_scheduled']),
        ]


class AnalyticsAlert(models.Model):
    """分析告警"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='告警名称')
    description = models.TextField(verbose_name='告警描述')
    
    # 告警配置
    metric = models.ForeignKey(AnalyticsMetric, on_delete=models.CASCADE, related_name='alerts')
    condition = models.CharField(max_length=20, verbose_name='告警条件', choices=[
        ('gt', '大于'),
        ('gte', '大于等于'),
        ('lt', '小于'),
        ('lte', '小于等于'),
        ('eq', '等于'),
        ('ne', '不等于'),
    ])
    threshold = models.FloatField(verbose_name='阈值')
    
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
        verbose_name = '分析告警'
        verbose_name_plural = '分析告警'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['metric', 'is_active']),
            models.Index(fields=['severity', 'is_triggered']),
        ]


class AnalyticsEvent(models.Model):
    """分析事件"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_type = models.CharField(max_length=100, verbose_name='事件类型')
    event_name = models.CharField(max_length=200, verbose_name='事件名称')
    
    # 事件数据
    properties = models.JSONField(default=dict, verbose_name='事件属性')
    context = models.JSONField(default=dict, verbose_name='事件上下文')
    
    # 用户信息
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='analytics_events')
    session_id = models.CharField(max_length=100, null=True, blank=True, verbose_name='会话ID')
    
    # 时间信息
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '分析事件'
        verbose_name_plural = '分析事件'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['event_type', 'timestamp']),
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['session_id', 'timestamp']),
        ]


class AnalyticsSegment(models.Model):
    """分析分段"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='分段名称')
    description = models.TextField(verbose_name='分段描述')
    
    # 分段配置
    criteria = models.JSONField(default=dict, verbose_name='分段条件')
    filters = models.JSONField(default=list, verbose_name='过滤器')
    
    # 分段状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    
    # 统计信息
    user_count = models.IntegerField(default=0, verbose_name='用户数量')
    last_updated = models.DateTimeField(auto_now=True, verbose_name='最后更新时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '分析分段'
        verbose_name_plural = '分析分段'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active', 'is_public']),
            models.Index(fields=['last_updated']),
        ]


class AnalyticsFunnel(models.Model):
    """分析漏斗"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='漏斗名称')
    description = models.TextField(verbose_name='漏斗描述')
    
    # 漏斗配置
    steps = models.JSONField(default=list, verbose_name='漏斗步骤')
    conversion_window = models.IntegerField(default=30, verbose_name='转化窗口(天)')
    
    # 漏斗状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_public = models.BooleanField(default=False, verbose_name='是否公开')
    
    # 统计信息
    total_conversions = models.IntegerField(default=0, verbose_name='总转化数')
    conversion_rate = models.FloatField(default=0, verbose_name='转化率')
    last_updated = models.DateTimeField(auto_now=True, verbose_name='最后更新时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '分析漏斗'
        verbose_name_plural = '分析漏斗'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active', 'is_public']),
            models.Index(fields=['last_updated']),
        ]
