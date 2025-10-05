"""
数据分析模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()


class UserBehavior(models.Model):
    """用户行为分析"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='behaviors')
    action_type = models.CharField(max_length=50, verbose_name='行为类型', choices=[
        ('login', '登录'),
        ('logout', '登出'),
        ('bet', '投注'),
        ('recharge', '充值'),
        ('withdraw', '提现'),
        ('chat', '聊天'),
        ('view_page', '浏览页面'),
        ('click_button', '点击按钮'),
    ])
    action_detail = models.JSONField(default=dict, verbose_name='行为详情')
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    user_agent = models.TextField(verbose_name='用户代理')
    session_id = models.CharField(max_length=255, verbose_name='会话ID')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '用户行为'
        verbose_name_plural = '用户行为'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'action_type']),
            models.Index(fields=['timestamp']),
            models.Index(fields=['action_type', 'timestamp']),
        ]


class SystemMetrics(models.Model):
    """系统指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('cpu', 'CPU使用率'),
        ('memory', '内存使用率'),
        ('disk', '磁盘使用率'),
        ('network', '网络流量'),
        ('database', '数据库性能'),
        ('cache', '缓存性能'),
        ('api', 'API性能'),
    ])
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    tags = models.JSONField(default=dict, verbose_name='标签')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '系统指标'
        verbose_name_plural = '系统指标'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class BusinessMetrics(models.Model):
    """业务指标"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('user', '用户指标'),
        ('revenue', '收入指标'),
        ('betting', '投注指标'),
        ('payment', '支付指标'),
        ('retention', '留存指标'),
    ])
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_unit = models.CharField(max_length=20, verbose_name='单位')
    dimensions = models.JSONField(default=dict, verbose_name='维度')
    date = models.DateField(verbose_name='日期')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '业务指标'
        verbose_name_plural = '业务指标'
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['metric_type', 'date']),
            models.Index(fields=['date']),
        ]


class AlertRule(models.Model):
    """告警规则"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='规则名称')
    description = models.TextField(verbose_name='规则描述')
    metric_type = models.CharField(max_length=50, verbose_name='指标类型')
    condition = models.CharField(max_length=20, verbose_name='条件', choices=[
        ('gt', '大于'),
        ('lt', '小于'),
        ('eq', '等于'),
        ('gte', '大于等于'),
        ('lte', '小于等于'),
    ])
    threshold = models.FloatField(verbose_name='阈值')
    severity = models.CharField(max_length=20, verbose_name='严重程度', choices=[
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('critical', '严重'),
    ])
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '告警规则'
        verbose_name_plural = '告警规则'
        ordering = ['-created_at']


class Alert(models.Model):
    """告警记录"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    rule = models.ForeignKey(AlertRule, on_delete=models.CASCADE, related_name='alerts')
    title = models.CharField(max_length=200, verbose_name='告警标题')
    message = models.TextField(verbose_name='告警消息')
    severity = models.CharField(max_length=20, verbose_name='严重程度')
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('acknowledged', '已确认'),
        ('resolved', '已解决'),
    ], default='active')
    triggered_at = models.DateTimeField(auto_now_add=True, verbose_name='触发时间')
    acknowledged_at = models.DateTimeField(null=True, blank=True, verbose_name='确认时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='确认人')
    
    class Meta:
        verbose_name = '告警记录'
        verbose_name_plural = '告警记录'
        ordering = ['-triggered_at']
        indexes = [
            models.Index(fields=['status', 'severity']),
            models.Index(fields=['triggered_at']),
        ]
