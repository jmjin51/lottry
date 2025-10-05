"""
支付相关模型
"""
import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.db.models import F, Sum, ExpressionWrapper, DecimalField, Q

from .managers import PaymentManager, PaymentMethodManager, PaymentRecordManager, TransactionManager
from .balance import UserBalance, BalanceTransaction, BalanceFreeze, BalanceAudit
from .transactions import MoneyFlow, DepositRecord, WithdrawRecord, MoneyFlowManager

User = get_user_model()


class PaymentMethod(models.Model):
    """
    支付方式模型
    """
    PAYMENT_TYPE_CHOICES = [
        ('alipay', '支付宝'),
        ('wechat', '微信支付'),
        ('bank_card', '银行卡'),
        ('paypal', 'PayPal'),
        ('stripe', 'Stripe'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('active', '启用'),
        ('inactive', '禁用'),
        ('maintenance', '维护中'),
    ]
    
    payment_method_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='支付方式ID')
    name = models.CharField(max_length=100, verbose_name='支付方式名称', unique=True)
    name_en = models.CharField(max_length=100, verbose_name='英文名称', blank=True)
    payment_type = models.CharField(max_length=50, choices=PAYMENT_TYPE_CHOICES, verbose_name='支付类型')
    description = models.TextField(blank=True, verbose_name='描述')
    icon = models.CharField(max_length=200, blank=True, verbose_name='图标')
    
    # 支付配置
    min_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('1.00'), verbose_name='最小支付金额')
    max_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('100000.00'), verbose_name='最大支付金额')
    commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0000'), verbose_name='手续费率')
    fixed_commission = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='固定手续费')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    is_default = models.BooleanField(default=False, verbose_name='是否默认')
    sort_order = models.PositiveIntegerField(default=0, verbose_name='排序')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    objects = PaymentMethodManager()
    
    class Meta:
        db_table = 'payments_payment_method'
        verbose_name = '支付方式'
        verbose_name_plural = '支付方式'
        ordering = ['sort_order', 'name']
        indexes = [
            models.Index(fields=['payment_type', 'status']),
            models.Index(fields=['status', 'is_default']),
            models.Index(fields=['sort_order']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.payment_type})"
    
    def clean(self):
        if self.min_amount > self.max_amount:
            raise ValidationError("最小支付金额不能大于最大支付金额。")
        
        if self.commission_rate < 0 or self.commission_rate > 1:
            raise ValidationError("手续费率必须在0-1之间。")
        
        if self.fixed_commission < 0:
            raise ValidationError("固定手续费不能为负数。")


class Payment(models.Model):
    """
    支付模型
    """
    PAYMENT_STATUS_CHOICES = [
        ('pending', '待支付'),
        ('processing', '处理中'),
        ('success', '支付成功'),
        ('failed', '支付失败'),
        ('cancelled', '已取消'),
        ('refunded', '已退款'),
        ('partial_refunded', '部分退款'),
    ]
    
    PAYMENT_PURPOSE_CHOICES = [
        ('deposit', '充值'),
        ('withdraw', '提现'),
        ('bet', '投注'),
        ('refund', '退款'),
        ('commission', '佣金'),
        ('bonus', '奖金'),
        ('other', '其他'),
    ]
    
    payment_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='支付ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.CASCADE, verbose_name='支付方式')
    
    # 支付信息
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='支付金额')
    commission = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='手续费')
    actual_amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='实际金额')
    
    # 支付状态
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending', verbose_name='支付状态')
    purpose = models.CharField(max_length=20, choices=PAYMENT_PURPOSE_CHOICES, verbose_name='支付目的')
    
    # 第三方支付信息
    third_party_id = models.CharField(max_length=200, blank=True, verbose_name='第三方支付ID')
    third_party_order_id = models.CharField(max_length=200, blank=True, verbose_name='第三方订单ID')
    third_party_transaction_id = models.CharField(max_length=200, blank=True, verbose_name='第三方交易ID')
    
    # 支付时间
    payment_time = models.DateTimeField(null=True, blank=True, verbose_name='支付时间')
    success_time = models.DateTimeField(null=True, blank=True, verbose_name='成功时间')
    failure_time = models.DateTimeField(null=True, blank=True, verbose_name='失败时间')
    cancel_time = models.DateTimeField(null=True, blank=True, verbose_name='取消时间')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    failure_reason = models.TextField(blank=True, verbose_name='失败原因')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    objects = PaymentManager()
    
    class Meta:
        db_table = 'payments_payment'
        verbose_name = '支付'
        verbose_name_plural = '支付'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['payment_method', 'status']),
            models.Index(fields=['status', 'purpose']),
            models.Index(fields=['third_party_id']),
            models.Index(fields=['third_party_order_id']),
            models.Index(fields=['create_time']),
            models.Index(fields=['payment_time']),
        ]
    
    def __str__(self):
        return f"Payment {self.payment_id} - {self.user.username} - {self.amount}"
    
    def clean(self):
        if self.amount <= 0:
            raise ValidationError("支付金额必须大于0。")
        
        if self.commission < 0:
            raise ValidationError("手续费不能为负数。")
        
        if self.actual_amount <= 0:
            raise ValidationError("实际金额必须大于0。")
        
        # 验证支付方式状态
        if self.payment_method.status != 'active':
            raise ValidationError("支付方式未启用。")
        
        # 验证支付金额范围
        if self.amount < self.payment_method.min_amount:
            raise ValidationError(f"支付金额不能少于{self.payment_method.min_amount}元。")
        
        if self.amount > self.payment_method.max_amount:
            raise ValidationError(f"支付金额不能超过{self.payment_method.max_amount}元。")
    
    def calculate_commission(self):
        """计算手续费"""
        commission = self.amount * self.payment_method.commission_rate + self.payment_method.fixed_commission
        return commission
    
    def calculate_actual_amount(self):
        """计算实际金额"""
        if self.purpose == 'deposit':
            # 充值时，实际金额 = 支付金额 + 手续费
            return self.amount + self.commission
        else:
            # 其他情况，实际金额 = 支付金额 - 手续费
            return self.amount - self.commission
    
    def is_successful(self):
        """判断支付是否成功"""
        return self.status == 'success'
    
    def is_failed(self):
        """判断支付是否失败"""
        return self.status == 'failed'
    
    def is_pending(self):
        """判断支付是否待处理"""
        return self.status == 'pending'
    
    def can_cancel(self):
        """判断是否可以取消"""
        return self.status in ['pending', 'processing']
    
    def can_refund(self):
        """判断是否可以退款"""
        return self.status == 'success'


class PaymentRecord(models.Model):
    """
    支付记录模型
    """
    RECORD_TYPE_CHOICES = [
        ('create', '创建'),
        ('update', '更新'),
        ('status_change', '状态变更'),
        ('refund', '退款'),
        ('cancel', '取消'),
        ('other', '其他'),
    ]
    
    record_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='记录ID')
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, verbose_name='支付')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    
    # 记录信息
    record_type = models.CharField(max_length=20, choices=RECORD_TYPE_CHOICES, verbose_name='记录类型')
    old_status = models.CharField(max_length=20, blank=True, verbose_name='原状态')
    new_status = models.CharField(max_length=20, blank=True, verbose_name='新状态')
    
    # 金额信息
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='金额')
    balance = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='余额')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP地址')
    user_agent = models.TextField(blank=True, verbose_name='用户代理')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    objects = PaymentRecordManager()
    
    class Meta:
        db_table = 'payments_payment_record'
        verbose_name = '支付记录'
        verbose_name_plural = '支付记录'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['payment', 'record_type']),
            models.Index(fields=['user', 'record_type']),
            models.Index(fields=['record_type', 'create_time']),
            models.Index(fields=['create_time']),
        ]
    
    def __str__(self):
        return f"Record {self.record_id} - {self.payment.payment_id} - {self.record_type}"


class Transaction(models.Model):
    """
    交易模型
    """
    TRANSACTION_TYPE_CHOICES = [
        ('deposit', '充值'),
        ('withdraw', '提现'),
        ('bet', '投注'),
        ('win', '中奖'),
        ('refund', '退款'),
        ('commission', '佣金'),
        ('bonus', '奖金'),
        ('penalty', '罚金'),
        ('other', '其他'),
    ]
    
    TRANSACTION_STATUS_CHOICES = [
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('success', '成功'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ]
    
    transaction_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='交易ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, null=True, blank=True, verbose_name='支付')
    
    # 交易信息
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES, verbose_name='交易类型')
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='交易金额')
    balance_before = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='交易前余额')
    balance_after = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='交易后余额')
    
    # 交易状态
    status = models.CharField(max_length=20, choices=TRANSACTION_STATUS_CHOICES, default='pending', verbose_name='交易状态')
    
    # 关联信息
    related_id = models.CharField(max_length=200, blank=True, verbose_name='关联ID')
    related_type = models.CharField(max_length=50, blank=True, verbose_name='关联类型')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    failure_reason = models.TextField(blank=True, verbose_name='失败原因')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    success_time = models.DateTimeField(null=True, blank=True, verbose_name='成功时间')
    failure_time = models.DateTimeField(null=True, blank=True, verbose_name='失败时间')
    
    objects = TransactionManager()
    
    class Meta:
        db_table = 'payments_transaction'
        verbose_name = '交易'
        verbose_name_plural = '交易'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'transaction_type']),
            models.Index(fields=['transaction_type', 'status']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['related_id', 'related_type']),
            models.Index(fields=['create_time']),
            models.Index(fields=['success_time']),
        ]
    
    def __str__(self):
        return f"Transaction {self.transaction_id} - {self.user.username} - {self.transaction_type}"
    
    def clean(self):
        if self.amount <= 0:
            raise ValidationError("交易金额必须大于0。")
        
        if self.balance_before < 0:
            raise ValidationError("交易前余额不能为负数。")
        
        if self.balance_after < 0:
            raise ValidationError("交易后余额不能为负数。")
    
    def is_successful(self):
        """判断交易是否成功"""
        return self.status == 'success'
    
    def is_failed(self):
        """判断交易是否失败"""
        return self.status == 'failed'
    
    def is_pending(self):
        """判断交易是否待处理"""
        return self.status == 'pending'
    
    def can_cancel(self):
        """判断是否可以取消"""
        return self.status in ['pending', 'processing']
    
    def calculate_balance_change(self):
        """计算余额变化"""
        return self.balance_after - self.balance_before


class PaymentLimit(models.Model):
    """
    支付限制模型
    """
    LIMIT_TYPE_CHOICES = [
        ('daily_amount', '每日金额限制'),
        ('daily_count', '每日次数限制'),
        ('monthly_amount', '每月金额限制'),
        ('monthly_count', '每月次数限制'),
        ('single_amount', '单次金额限制'),
        ('total_amount', '总金额限制'),
    ]
    
    limit_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='限制ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.CASCADE, verbose_name='支付方式')
    
    # 限制信息
    limit_type = models.CharField(max_length=20, choices=LIMIT_TYPE_CHOICES, verbose_name='限制类型')
    limit_value = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='限制值')
    current_value = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='当前值')
    
    # 时间信息
    period_start = models.DateTimeField(verbose_name='周期开始时间')
    period_end = models.DateTimeField(verbose_name='周期结束时间')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=[
        ('active', '启用'),
        ('inactive', '禁用'),
    ], default='active', verbose_name='状态')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'payments_payment_limit'
        verbose_name = '支付限制'
        verbose_name_plural = '支付限制'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'payment_method']),
            models.Index(fields=['limit_type', 'status']),
            models.Index(fields=['period_start', 'period_end']),
        ]
        unique_together = ['user', 'payment_method', 'limit_type', 'period_start']
    
    def __str__(self):
        return f"Limit {self.limit_id} - {self.user.username} - {self.limit_type}"
    
    def clean(self):
        if self.limit_value <= 0:
            raise ValidationError("限制值必须大于0。")
        
        if self.current_value < 0:
            raise ValidationError("当前值不能为负数。")
        
        if self.current_value > self.limit_value:
            raise ValidationError("当前值不能超过限制值。")
        
        if self.period_start >= self.period_end:
            raise ValidationError("周期开始时间必须早于结束时间。")
    
    def is_exceeded(self):
        """判断是否超出限制"""
        return self.current_value >= self.limit_value
    
    def get_remaining(self):
        """获取剩余额度"""
        return self.limit_value - self.current_value
    
    def add_current_value(self, amount):
        """增加当前值"""
        self.current_value += amount
        if self.current_value > self.limit_value:
            self.current_value = self.limit_value
        self.save()


class PaymentConfig(models.Model):
    """
    支付配置模型
    """
    config_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='配置ID')
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.CASCADE, verbose_name='支付方式')
    
    # 配置信息
    config_key = models.CharField(max_length=100, verbose_name='配置键')
    config_value = models.TextField(verbose_name='配置值')
    config_type = models.CharField(max_length=20, choices=[
        ('string', '字符串'),
        ('number', '数字'),
        ('boolean', '布尔值'),
        ('json', 'JSON'),
    ], default='string', verbose_name='配置类型')
    
    # 描述信息
    description = models.TextField(blank=True, verbose_name='描述')
    is_encrypted = models.BooleanField(default=False, verbose_name='是否加密')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'payments_payment_config'
        verbose_name = '支付配置'
        verbose_name_plural = '支付配置'
        ordering = ['payment_method', 'config_key']
        indexes = [
            models.Index(fields=['payment_method', 'config_key']),
            models.Index(fields=['config_key']),
        ]
        unique_together = ['payment_method', 'config_key']
    
    def __str__(self):
        return f"Config {self.config_id} - {self.payment_method.name} - {self.config_key}"
    
    def get_value(self):
        """获取配置值"""
        if self.config_type == 'number':
            try:
                return float(self.config_value)
            except ValueError:
                return 0
        elif self.config_type == 'boolean':
            return self.config_value.lower() in ['true', '1', 'yes', 'on']
        elif self.config_type == 'json':
            try:
                import json
                return json.loads(self.config_value)
            except (ValueError, TypeError):
                return {}
        else:
            return self.config_value
