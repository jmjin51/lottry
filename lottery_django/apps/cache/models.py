"""
缓存相关模型
"""
from django.db import models
from django.utils import timezone
import uuid
import json


class CacheEntry(models.Model):
    """缓存条目模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=255, unique=True, verbose_name='缓存键')
    value = models.TextField(verbose_name='缓存值')
    expires_at = models.DateTimeField(verbose_name='过期时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    hit_count = models.PositiveIntegerField(default=0, verbose_name='命中次数')
    last_accessed = models.DateTimeField(null=True, blank=True, verbose_name='最后访问时间')
    
    class Meta:
        verbose_name = '缓存条目'
        verbose_name_plural = '缓存条目'
        ordering = ['-last_accessed']
        indexes = [
            models.Index(fields=['key']),
            models.Index(fields=['expires_at']),
            models.Index(fields=['last_accessed']),
        ]
    
    def __str__(self):
        return f"{self.key} (expires: {self.expires_at})"
    
    def is_expired(self):
        """检查是否过期"""
        return timezone.now() > self.expires_at
    
    def increment_hit_count(self):
        """增加命中次数"""
        self.hit_count += 1
        self.last_accessed = timezone.now()
        self.save(update_fields=['hit_count', 'last_accessed'])


class CacheMetrics(models.Model):
    """缓存指标模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    date = models.DateField(verbose_name='日期')
    cache_type = models.CharField(max_length=50, verbose_name='缓存类型')
    hits = models.PositiveIntegerField(default=0, verbose_name='命中次数')
    misses = models.PositiveIntegerField(default=0, verbose_name='未命中次数')
    sets = models.PositiveIntegerField(default=0, verbose_name='设置次数')
    deletes = models.PositiveIntegerField(default=0, verbose_name='删除次数')
    total_operations = models.PositiveIntegerField(default=0, verbose_name='总操作次数')
    hit_rate = models.FloatField(default=0.0, verbose_name='命中率')
    avg_response_time = models.FloatField(default=0.0, verbose_name='平均响应时间')
    memory_usage = models.BigIntegerField(default=0, verbose_name='内存使用量')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '缓存指标'
        verbose_name_plural = '缓存指标'
        unique_together = ['date', 'cache_type']
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['date', 'cache_type']),
            models.Index(fields=['hit_rate']),
        ]
    
    def __str__(self):
        return f"{self.cache_type} - {self.date} (hit_rate: {self.hit_rate}%)"
    
    def calculate_hit_rate(self):
        """计算命中率"""
        if self.total_operations > 0:
            self.hit_rate = (self.hits / self.total_operations) * 100
        else:
            self.hit_rate = 0.0
        return self.hit_rate


class CacheInvalidationLog(models.Model):
    """缓存失效日志模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=255, verbose_name='缓存键')
    pattern = models.CharField(max_length=255, null=True, blank=True, verbose_name='失效模式')
    invalidation_type = models.CharField(max_length=50, verbose_name='失效类型', choices=[
        ('manual', '手动失效'),
        ('automatic', '自动失效'),
        ('ttl', 'TTL过期'),
        ('version', '版本失效'),
    ])
    reason = models.TextField(null=True, blank=True, verbose_name='失效原因')
    affected_keys_count = models.PositiveIntegerField(default=1, verbose_name='影响键数量')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '缓存失效日志'
        verbose_name_plural = '缓存失效日志'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['key']),
            models.Index(fields=['created_at']),
            models.Index(fields=['invalidation_type']),
        ]
    
    def __str__(self):
        return f"{self.invalidation_type} - {self.key} ({self.created_at})"


class CacheWarmupLog(models.Model):
    """缓存预热日志模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    warmup_type = models.CharField(max_length=50, verbose_name='预热类型')
    strategy = models.CharField(max_length=100, verbose_name='预热策略')
    total_keys = models.PositiveIntegerField(default=0, verbose_name='总键数')
    successful_keys = models.PositiveIntegerField(default=0, verbose_name='成功键数')
    failed_keys = models.PositiveIntegerField(default=0, verbose_name='失败键数')
    duration = models.FloatField(default=0.0, verbose_name='持续时间(秒)')
    success_rate = models.FloatField(default=0.0, verbose_name='成功率')
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('running', '运行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ])
    error_message = models.TextField(null=True, blank=True, verbose_name='错误信息')
    started_at = models.DateTimeField(verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    class Meta:
        verbose_name = '缓存预热日志'
        verbose_name_plural = '缓存预热日志'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['warmup_type']),
            models.Index(fields=['status']),
            models.Index(fields=['started_at']),
        ]
    
    def __str__(self):
        return f"{self.warmup_type} - {self.strategy} ({self.status})"
    
    def calculate_success_rate(self):
        """计算成功率"""
        if self.total_keys > 0:
            self.success_rate = (self.successful_keys / self.total_keys) * 100
        else:
            self.success_rate = 0.0
        return self.success_rate


class CacheConfiguration(models.Model):
    """缓存配置模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True, verbose_name='配置名称')
    cache_type = models.CharField(max_length=50, verbose_name='缓存类型', choices=[
        ('local', '本地缓存'),
        ('redis', 'Redis缓存'),
        ('database', '数据库缓存'),
    ])
    timeout = models.PositiveIntegerField(default=300, verbose_name='超时时间(秒)')
    max_size = models.PositiveIntegerField(default=1000, verbose_name='最大大小')
    compression = models.BooleanField(default=False, verbose_name='是否压缩')
    serialization = models.CharField(max_length=50, default='json', verbose_name='序列化方式')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    description = models.TextField(null=True, blank=True, verbose_name='描述')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '缓存配置'
        verbose_name_plural = '缓存配置'
        ordering = ['name']
        indexes = [
            models.Index(fields=['cache_type']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.cache_type})"


class CacheAlert(models.Model):
    """缓存告警模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    alert_type = models.CharField(max_length=50, verbose_name='告警类型', choices=[
        ('hit_rate_low', '命中率过低'),
        ('response_time_high', '响应时间过长'),
        ('memory_usage_high', '内存使用率过高'),
        ('error_rate_high', '错误率过高'),
        ('connection_failed', '连接失败'),
    ])
    level = models.CharField(max_length=20, verbose_name='告警级别', choices=[
        ('info', '信息'),
        ('warning', '警告'),
        ('critical', '严重'),
    ])
    message = models.TextField(verbose_name='告警消息')
    threshold = models.FloatField(verbose_name='阈值')
    current_value = models.FloatField(verbose_name='当前值')
    is_resolved = models.BooleanField(default=False, verbose_name='是否已解决')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '缓存告警'
        verbose_name_plural = '缓存告警'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['alert_type']),
            models.Index(fields=['level']),
            models.Index(fields=['is_resolved']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.alert_type} - {self.level} ({self.created_at})"
    
    def resolve(self):
        """解决告警"""
        self.is_resolved = True
        self.resolved_at = timezone.now()
        self.save(update_fields=['is_resolved', 'resolved_at'])
