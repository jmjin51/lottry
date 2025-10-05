"""
系统监控和告警模型
"""
from django.db import models
from django.conf import settings
from django.contrib.auth import get_user_model
import uuid
import json

User = get_user_model()


class SystemMetric(models.Model):
    """系统指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_type = models.CharField(
        max_length=50,
        choices=[
            ('cpu', 'CPU使用率'),
            ('memory', '内存使用率'),
            ('disk', '磁盘使用率'),
            ('network', '网络流量'),
            ('database', '数据库连接'),
            ('response_time', '响应时间'),
            ('error_rate', '错误率'),
            ('custom', '自定义指标'),
        ],
        verbose_name='指标类型'
    )
    value = models.FloatField(verbose_name='指标值')
    unit = models.CharField(max_length=20, default='%', verbose_name='单位')
    tags = models.JSONField(default=dict, verbose_name='标签')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    server_name = models.CharField(max_length=100, blank=True, verbose_name='服务器名称')
    
    class Meta:
        verbose_name = '系统指标'
        verbose_name_plural = '系统指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['metric_name', 'timestamp']),
            models.Index(fields=['metric_type', 'timestamp']),
        ]

    def __str__(self):
        return f"{self.metric_name}: {self.value}{self.unit}"


class AlertRule(models.Model):
    """告警规则"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='规则名称')
    description = models.TextField(blank=True, verbose_name='规则描述')
    metric_name = models.CharField(max_length=100, verbose_name='监控指标')
    condition = models.CharField(
        max_length=20,
        choices=[
            ('gt', '大于'),
            ('gte', '大于等于'),
            ('lt', '小于'),
            ('lte', '小于等于'),
            ('eq', '等于'),
            ('ne', '不等于'),
        ],
        verbose_name='条件'
    )
    threshold = models.FloatField(verbose_name='阈值')
    duration = models.IntegerField(default=0, verbose_name='持续时间(秒)')
    severity = models.CharField(
        max_length=20,
        choices=[
            ('low', '低'),
            ('medium', '中'),
            ('high', '高'),
            ('critical', '严重'),
        ],
        default='medium',
        verbose_name='严重程度'
    )
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_alert_rules',
        verbose_name='创建者'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '告警规则'
        verbose_name_plural = '告警规则'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.metric_name} {self.condition} {self.threshold}"


class Alert(models.Model):
    """告警记录"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    rule = models.ForeignKey(
        AlertRule,
        on_delete=models.CASCADE,
        related_name='alerts',
        verbose_name='告警规则'
    )
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    current_value = models.FloatField(verbose_name='当前值')
    threshold = models.FloatField(verbose_name='阈值')
    severity = models.CharField(max_length=20, verbose_name='严重程度')
    status = models.CharField(
        max_length=20,
        choices=[
            ('firing', '触发中'),
            ('resolved', '已解决'),
            ('acknowledged', '已确认'),
            ('suppressed', '已抑制'),
        ],
        default='firing',
        verbose_name='状态'
    )
    message = models.TextField(verbose_name='告警消息')
    labels = models.JSONField(default=dict, verbose_name='标签')
    annotations = models.JSONField(default=dict, verbose_name='注释')
    started_at = models.DateTimeField(verbose_name='开始时间')
    resolved_at = models.DateTimeField(blank=True, null=True, verbose_name='解决时间')
    acknowledged_at = models.DateTimeField(blank=True, null=True, verbose_name='确认时间')
    acknowledged_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='acknowledged_alerts',
        verbose_name='确认者'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '告警记录'
        verbose_name_plural = '告警记录'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['status', 'severity']),
            models.Index(fields=['started_at']),
        ]

    def __str__(self):
        return f"{self.rule.name} - {self.status}"

    def acknowledge(self, user):
        """确认告警"""
        self.status = 'acknowledged'
        self.acknowledged_at = timezone.now()
        self.acknowledged_by = user
        self.save()

    def resolve(self):
        """解决告警"""
        self.status = 'resolved'
        self.resolved_at = timezone.now()
        self.save()


class NotificationChannel(models.Model):
    """通知渠道"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='渠道名称')
    channel_type = models.CharField(
        max_length=50,
        choices=[
            ('email', '邮件'),
            ('sms', '短信'),
            ('webhook', 'Webhook'),
            ('slack', 'Slack'),
            ('dingtalk', '钉钉'),
            ('wechat', '微信'),
        ],
        verbose_name='渠道类型'
    )
    config = models.JSONField(default=dict, verbose_name='配置信息')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '通知渠道'
        verbose_name_plural = '通知渠道'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.channel_type}"


class AlertNotification(models.Model):
    """告警通知"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    alert = models.ForeignKey(
        Alert,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='告警'
    )
    channel = models.ForeignKey(
        NotificationChannel,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='通知渠道'
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', '待发送'),
            ('sent', '已发送'),
            ('failed', '发送失败'),
        ],
        default='pending',
        verbose_name='状态'
    )
    message = models.TextField(verbose_name='通知消息')
    sent_at = models.DateTimeField(blank=True, null=True, verbose_name='发送时间')
    error_message = models.TextField(blank=True, verbose_name='错误信息')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '告警通知'
        verbose_name_plural = '告警通知'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.alert.rule.name} - {self.channel.name}"


class SystemHealth(models.Model):
    """系统健康状态"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service_name = models.CharField(max_length=100, verbose_name='服务名称')
    status = models.CharField(
        max_length=20,
        choices=[
            ('healthy', '健康'),
            ('degraded', '降级'),
            ('unhealthy', '不健康'),
            ('unknown', '未知'),
        ],
        verbose_name='状态'
    )
    response_time = models.FloatField(blank=True, null=True, verbose_name='响应时间(ms)')
    error_rate = models.FloatField(default=0.0, verbose_name='错误率')
    last_check = models.DateTimeField(verbose_name='最后检查时间')
    details = models.JSONField(default=dict, verbose_name='详细信息')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '系统健康状态'
        verbose_name_plural = '系统健康状态'
        ordering = ['-last_check']
        unique_together = ['service_name']

    def __str__(self):
        return f"{self.service_name} - {self.status}"


class PerformanceLog(models.Model):
    """性能日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request_id = models.CharField(max_length=100, blank=True, verbose_name='请求ID')
    endpoint = models.CharField(max_length=200, verbose_name='端点')
    method = models.CharField(max_length=10, verbose_name='HTTP方法')
    response_time = models.FloatField(verbose_name='响应时间(ms)')
    status_code = models.IntegerField(verbose_name='状态码')
    user_id = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='performance_logs',
        verbose_name='用户'
    )
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    user_agent = models.TextField(blank=True, verbose_name='用户代理')
    request_size = models.IntegerField(default=0, verbose_name='请求大小(bytes)')
    response_size = models.IntegerField(default=0, verbose_name='响应大小(bytes)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '性能日志'
        verbose_name_plural = '性能日志'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['endpoint', 'created_at']),
            models.Index(fields=['status_code', 'created_at']),
            models.Index(fields=['response_time']),
        ]

    def __str__(self):
        return f"{self.method} {self.endpoint} - {self.response_time}ms"
