"""
余额管理模型
"""
import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.db.models import F, Sum, ExpressionWrapper, DecimalField, Q

User = get_user_model()


class UserBalance(models.Model):
    """
    用户余额模型
    """
    BALANCE_TYPE_CHOICES = [
        ('available', '可用余额'),
        ('frozen', '冻结余额'),
        ('total', '总余额'),
    ]
    
    balance_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='余额ID')
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name='用户')
    
    # 余额信息
    available_balance = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='可用余额')
    frozen_balance = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='冻结余额')
    total_balance = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总余额')
    
    # 统计信息
    total_deposit = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总充值')
    total_withdraw = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总提现')
    total_bet = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总投注')
    total_win = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总中奖')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    last_transaction_time = models.DateTimeField(null=True, blank=True, verbose_name='最后交易时间')
    
    class Meta:
        db_table = 'payments_user_balance'
        verbose_name = '用户余额'
        verbose_name_plural = '用户余额'
        ordering = ['-update_time']
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['available_balance']),
            models.Index(fields=['total_balance']),
            models.Index(fields=['last_transaction_time']),
        ]
    
    def __str__(self):
        return f"Balance {self.balance_id} - {self.user.username} - {self.total_balance}"
    
    def clean(self):
        if self.available_balance < 0:
            raise ValidationError("可用余额不能为负数")
        
        if self.frozen_balance < 0:
            raise ValidationError("冻结余额不能为负数")
        
        if self.total_balance < 0:
            raise ValidationError("总余额不能为负数")
        
        # 验证总余额 = 可用余额 + 冻结余额
        if self.total_balance != self.available_balance + self.frozen_balance:
            raise ValidationError("总余额必须等于可用余额加冻结余额")
    
    def add_balance(self, amount: Decimal, balance_type: str = 'available') -> bool:
        """
        增加余额
        
        Args:
            amount: 增加金额
            balance_type: 余额类型 (available, frozen, total)
            
        Returns:
            是否成功
        """
        if amount <= 0:
            return False
        
        try:
            with models.transaction.atomic():
                if balance_type == 'available':
                    self.available_balance += amount
                elif balance_type == 'frozen':
                    self.frozen_balance += amount
                elif balance_type == 'total':
                    self.total_balance += amount
                
                # 更新总余额
                self.total_balance = self.available_balance + self.frozen_balance
                self.last_transaction_time = timezone.now()
                self.save(update_fields=['available_balance', 'frozen_balance', 'total_balance', 'last_transaction_time'])
                
                return True
        except Exception:
            return False
    
    def subtract_balance(self, amount: Decimal, balance_type: str = 'available') -> bool:
        """
        减少余额
        
        Args:
            amount: 减少金额
            balance_type: 余额类型 (available, frozen, total)
            
        Returns:
            是否成功
        """
        if amount <= 0:
            return False
        
        try:
            with models.transaction.atomic():
                if balance_type == 'available':
                    if self.available_balance < amount:
                        return False
                    self.available_balance -= amount
                elif balance_type == 'frozen':
                    if self.frozen_balance < amount:
                        return False
                    self.frozen_balance -= amount
                elif balance_type == 'total':
                    if self.total_balance < amount:
                        return False
                    self.total_balance -= amount
                
                # 更新总余额
                self.total_balance = self.available_balance + self.frozen_balance
                self.last_transaction_time = timezone.now()
                self.save(update_fields=['available_balance', 'frozen_balance', 'total_balance', 'last_transaction_time'])
                
                return True
        except Exception:
            return False
    
    def freeze_balance(self, amount: Decimal) -> bool:
        """
        冻结余额
        
        Args:
            amount: 冻结金额
            
        Returns:
            是否成功
        """
        if amount <= 0 or self.available_balance < amount:
            return False
        
        try:
            with models.transaction.atomic():
                self.available_balance -= amount
                self.frozen_balance += amount
                self.last_transaction_time = timezone.now()
                self.save(update_fields=['available_balance', 'frozen_balance', 'last_transaction_time'])
                
                return True
        except Exception:
            return False
    
    def unfreeze_balance(self, amount: Decimal) -> bool:
        """
        解冻余额
        
        Args:
            amount: 解冻金额
            
        Returns:
            是否成功
        """
        if amount <= 0 or self.frozen_balance < amount:
            return False
        
        try:
            with models.transaction.atomic():
                self.frozen_balance -= amount
                self.available_balance += amount
                self.last_transaction_time = timezone.now()
                self.save(update_fields=['available_balance', 'frozen_balance', 'last_transaction_time'])
                
                return True
        except Exception:
            return False
    
    def transfer_balance(self, to_user, amount: Decimal, balance_type: str = 'available') -> bool:
        """
        转账余额
        
        Args:
            to_user: 目标用户
            amount: 转账金额
            balance_type: 余额类型
            
        Returns:
            是否成功
        """
        if amount <= 0 or self.available_balance < amount:
            return False
        
        try:
            with models.transaction.atomic():
                # 减少当前用户余额
                if not self.subtract_balance(amount, balance_type):
                    return False
                
                # 增加目标用户余额
                to_balance, created = UserBalance.objects.get_or_create(user=to_user)
                if not to_balance.add_balance(amount, balance_type):
                    return False
                
                return True
        except Exception:
            return False
    
    def get_balance_info(self) -> dict:
        """
        获取余额信息
        
        Returns:
            余额信息字典
        """
        return {
            'available_balance': float(self.available_balance),
            'frozen_balance': float(self.frozen_balance),
            'total_balance': float(self.total_balance),
            'total_deposit': float(self.total_deposit),
            'total_withdraw': float(self.total_withdraw),
            'total_bet': float(self.total_bet),
            'total_win': float(self.total_win),
            'last_transaction_time': self.last_transaction_time.isoformat() if self.last_transaction_time else None,
        }


class BalanceTransaction(models.Model):
    """
    余额交易模型
    """
    TRANSACTION_TYPE_CHOICES = [
        ('deposit', '充值'),
        ('withdraw', '提现'),
        ('bet', '投注'),
        ('win', '中奖'),
        ('refund', '退款'),
        ('commission', '佣金'),
        ('bonus', '奖金'),
        ('freeze', '冻结'),
        ('unfreeze', '解冻'),
        ('transfer_in', '转入'),
        ('transfer_out', '转出'),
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
    user_balance = models.ForeignKey(UserBalance, on_delete=models.CASCADE, verbose_name='用户余额')
    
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
    
    class Meta:
        db_table = 'payments_balance_transaction'
        verbose_name = '余额交易'
        verbose_name_plural = '余额交易'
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
        return f"BalanceTransaction {self.transaction_id} - {self.user.username} - {self.transaction_type}"
    
    def clean(self):
        if self.amount <= 0:
            raise ValidationError("交易金额必须大于0")
        
        if self.balance_before < 0:
            raise ValidationError("交易前余额不能为负数")
        
        if self.balance_after < 0:
            raise ValidationError("交易后余额不能为负数")
    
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


class BalanceFreeze(models.Model):
    """
    余额冻结模型
    """
    FREEZE_TYPE_CHOICES = [
        ('bet', '投注冻结'),
        ('withdraw', '提现冻结'),
        ('penalty', '罚金冻结'),
        ('other', '其他'),
    ]
    
    FREEZE_STATUS_CHOICES = [
        ('active', '冻结中'),
        ('released', '已释放'),
        ('expired', '已过期'),
    ]
    
    freeze_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='冻结ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    user_balance = models.ForeignKey(UserBalance, on_delete=models.CASCADE, verbose_name='用户余额')
    
    # 冻结信息
    freeze_type = models.CharField(max_length=20, choices=FREEZE_TYPE_CHOICES, verbose_name='冻结类型')
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='冻结金额')
    reason = models.TextField(blank=True, verbose_name='冻结原因')
    
    # 冻结状态
    status = models.CharField(max_length=20, choices=FREEZE_STATUS_CHOICES, default='active', verbose_name='冻结状态')
    
    # 关联信息
    related_id = models.CharField(max_length=200, blank=True, verbose_name='关联ID')
    related_type = models.CharField(max_length=50, blank=True, verbose_name='关联类型')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    release_time = models.DateTimeField(null=True, blank=True, verbose_name='释放时间')
    expire_time = models.DateTimeField(null=True, blank=True, verbose_name='过期时间')
    
    class Meta:
        db_table = 'payments_balance_freeze'
        verbose_name = '余额冻结'
        verbose_name_plural = '余额冻结'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'freeze_type']),
            models.Index(fields=['freeze_type', 'status']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['related_id', 'related_type']),
            models.Index(fields=['create_time']),
            models.Index(fields=['expire_time']),
        ]
    
    def __str__(self):
        return f"BalanceFreeze {self.freeze_id} - {self.user.username} - {self.amount}"
    
    def clean(self):
        if self.amount <= 0:
            raise ValidationError("冻结金额必须大于0")
    
    def is_active(self):
        """判断是否处于冻结状态"""
        return self.status == 'active'
    
    def is_released(self):
        """判断是否已释放"""
        return self.status == 'released'
    
    def is_expired(self):
        """判断是否已过期"""
        return self.status == 'expired'
    
    def can_release(self):
        """判断是否可以释放"""
        return self.status == 'active'
    
    def release(self):
        """释放冻结"""
        if not self.can_release():
            return False
        
        try:
            with models.transaction.atomic():
                # 解冻余额
                if not self.user_balance.unfreeze_balance(self.amount):
                    return False
                
                # 更新冻结状态
                self.status = 'released'
                self.release_time = timezone.now()
                self.save(update_fields=['status', 'release_time'])
                
                return True
        except Exception:
            return False


class BalanceAudit(models.Model):
    """
    余额审计模型
    """
    AUDIT_TYPE_CHOICES = [
        ('balance_check', '余额检查'),
        ('transaction_audit', '交易审计'),
        ('freeze_audit', '冻结审计'),
        ('transfer_audit', '转账审计'),
        ('other', '其他'),
    ]
    
    AUDIT_STATUS_CHOICES = [
        ('pending', '待审核'),
        ('approved', '已通过'),
        ('rejected', '已拒绝'),
        ('completed', '已完成'),
    ]
    
    audit_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='审计ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    user_balance = models.ForeignKey(UserBalance, on_delete=models.CASCADE, verbose_name='用户余额')
    
    # 审计信息
    audit_type = models.CharField(max_length=20, choices=AUDIT_TYPE_CHOICES, verbose_name='审计类型')
    audit_data = models.JSONField(verbose_name='审计数据')
    audit_result = models.JSONField(null=True, blank=True, verbose_name='审计结果')
    
    # 审计状态
    status = models.CharField(max_length=20, choices=AUDIT_STATUS_CHOICES, default='pending', verbose_name='审计状态')
    
    # 审计人员
    auditor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audited_balances', verbose_name='审计人员')
    audit_comment = models.TextField(blank=True, verbose_name='审计意见')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    audit_time = models.DateTimeField(null=True, blank=True, verbose_name='审计时间')
    
    class Meta:
        db_table = 'payments_balance_audit'
        verbose_name = '余额审计'
        verbose_name_plural = '余额审计'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'audit_type']),
            models.Index(fields=['audit_type', 'status']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['auditor']),
            models.Index(fields=['create_time']),
            models.Index(fields=['audit_time']),
        ]
    
    def __str__(self):
        return f"BalanceAudit {self.audit_id} - {self.user.username} - {self.audit_type}"
    
    def is_pending(self):
        """判断是否待审核"""
        return self.status == 'pending'
    
    def is_approved(self):
        """判断是否已通过"""
        return self.status == 'approved'
    
    def is_rejected(self):
        """判断是否已拒绝"""
        return self.status == 'rejected'
    
    def is_completed(self):
        """判断是否已完成"""
        return self.status == 'completed'
    
    def can_audit(self):
        """判断是否可以审计"""
        return self.status == 'pending'
    
    def audit(self, auditor, status: str, comment: str = ''):
        """
        执行审计
        
        Args:
            auditor: 审计人员
            status: 审计状态
            comment: 审计意见
            
        Returns:
            是否成功
        """
        if not self.can_audit():
            return False
        
        try:
            self.auditor = auditor
            self.status = status
            self.audit_comment = comment
            self.audit_time = timezone.now()
            self.save(update_fields=['auditor', 'status', 'audit_comment', 'audit_time'])
            
            return True
        except Exception:
            return False
