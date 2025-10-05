"""
支付通知相关模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()


class PaymentNotification(models.Model):
    """支付通知模型"""
    
    NOTIFICATION_TYPES = [
        ('payment_success', '支付成功'),
        ('payment_failed', '支付失败'),
        ('payment_pending', '支付待处理'),
        ('withdraw_success', '提现成功'),
        ('withdraw_failed', '提现失败'),
        ('withdraw_pending', '提现待处理'),
        ('balance_change', '余额变动'),
        ('system_announcement', '系统公告'),
    ]
    
    NOTIFICATION_CHANNELS = [
        ('websocket', 'WebSocket实时通知'),
        ('email', '邮件通知'),
        ('sms', '短信通知'),
        ('push', '推送通知'),
        ('in_app', '应用内通知'),
    ]
    
    NOTIFICATION_PRIORITIES = [
        ('low', '低优先级'),
        ('normal', '普通优先级'),
        ('high', '高优先级'),
        ('urgent', '紧急'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payment_notifications')
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES, verbose_name='通知类型')
    title = models.CharField(max_length=200, verbose_name='通知标题')
    content = models.TextField(verbose_name='通知内容')
    channel = models.CharField(max_length=20, choices=NOTIFICATION_CHANNELS, default='websocket', verbose_name='通知渠道')
    priority = models.CharField(max_length=10, choices=NOTIFICATION_PRIORITIES, default='normal', verbose_name='优先级')
    
    # 关联数据
    payment_id = models.UUIDField(null=True, blank=True, verbose_name='关联支付ID')
    withdraw_id = models.UUIDField(null=True, blank=True, verbose_name='关联提现ID')
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='金额')
    
    # 状态字段
    is_read = models.BooleanField(default=False, verbose_name='是否已读')
    is_sent = models.BooleanField(default=False, verbose_name='是否已发送')
    is_archived = models.BooleanField(default=False, verbose_name='是否已归档')
    
    # 时间字段
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    read_at = models.DateTimeField(null=True, blank=True, verbose_name='阅读时间')
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='发送时间')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='过期时间')
    
    # 额外数据
    extra_data = models.JSONField(default=dict, blank=True, verbose_name='额外数据')
    
    class Meta:
        db_table = 'payments_notification'
        verbose_name = '支付通知'
        verbose_name_plural = '支付通知'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'notification_type']),
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['created_at']),
            models.Index(fields=['is_sent']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"
    
    def mark_as_read(self):
        """标记为已读"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
    
    def mark_as_sent(self):
        """标记为已发送"""
        if not self.is_sent:
            self.is_sent = True
            self.sent_at = timezone.now()
            self.save(update_fields=['is_sent', 'sent_at'])
    
    def is_expired(self):
        """检查是否过期"""
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False


class NotificationTemplate(models.Model):
    """通知模板模型"""
    
    TEMPLATE_TYPES = [
        ('payment_success', '支付成功模板'),
        ('payment_failed', '支付失败模板'),
        ('withdraw_success', '提现成功模板'),
        ('withdraw_failed', '提现失败模板'),
        ('balance_change', '余额变动模板'),
        ('system_announcement', '系统公告模板'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='模板名称')
    template_type = models.CharField(max_length=50, choices=TEMPLATE_TYPES, verbose_name='模板类型')
    title_template = models.CharField(max_length=200, verbose_name='标题模板')
    content_template = models.TextField(verbose_name='内容模板')
    
    # 渠道配置
    websocket_enabled = models.BooleanField(default=True, verbose_name='启用WebSocket')
    email_enabled = models.BooleanField(default=False, verbose_name='启用邮件')
    sms_enabled = models.BooleanField(default=False, verbose_name='启用短信')
    push_enabled = models.BooleanField(default=False, verbose_name='启用推送')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'payments_notification_template'
        verbose_name = '通知模板'
        verbose_name_plural = '通知模板'
        unique_together = ['template_type', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.get_template_type_display()})"


class NotificationSettings(models.Model):
    """用户通知设置模型"""
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_settings')
    
    # 支付通知设置
    payment_success_notify = models.BooleanField(default=True, verbose_name='支付成功通知')
    payment_failed_notify = models.BooleanField(default=True, verbose_name='支付失败通知')
    payment_pending_notify = models.BooleanField(default=False, verbose_name='支付待处理通知')
    
    # 提现通知设置
    withdraw_success_notify = models.BooleanField(default=True, verbose_name='提现成功通知')
    withdraw_failed_notify = models.BooleanField(default=True, verbose_name='提现失败通知')
    withdraw_pending_notify = models.BooleanField(default=False, verbose_name='提现待处理通知')
    
    # 余额变动通知
    balance_change_notify = models.BooleanField(default=True, verbose_name='余额变动通知')
    balance_threshold = models.DecimalField(max_digits=10, decimal_places=2, default=100.00, verbose_name='余额变动阈值')
    
    # 系统公告
    system_announcement_notify = models.BooleanField(default=True, verbose_name='系统公告通知')
    
    # 渠道设置
    websocket_enabled = models.BooleanField(default=True, verbose_name='启用WebSocket通知')
    email_enabled = models.BooleanField(default=False, verbose_name='启用邮件通知')
    sms_enabled = models.BooleanField(default=False, verbose_name='启用短信通知')
    push_enabled = models.BooleanField(default=False, verbose_name='启用推送通知')
    
    # 时间设置
    quiet_hours_start = models.TimeField(null=True, blank=True, verbose_name='免打扰开始时间')
    quiet_hours_end = models.TimeField(null=True, blank=True, verbose_name='免打扰结束时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'payments_notification_settings'
        verbose_name = '通知设置'
        verbose_name_plural = '通知设置'
    
    def __str__(self):
        return f"{self.user.username} 的通知设置"
    
    def is_quiet_time(self):
        """检查是否在免打扰时间"""
        if not self.quiet_hours_start or not self.quiet_hours_end:
            return False
        
        now = timezone.now().time()
        if self.quiet_hours_start <= self.quiet_hours_end:
            return self.quiet_hours_start <= now <= self.quiet_hours_end
        else:  # 跨天情况
            return now >= self.quiet_hours_start or now <= self.quiet_hours_end
