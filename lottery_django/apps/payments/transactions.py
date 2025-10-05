"""
资金流水管理模型
"""
import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.db.models import F, Sum, ExpressionWrapper, DecimalField, Q

User = get_user_model()


class MoneyFlow(models.Model):
    """
    资金流水模型
    """
    FLOW_TYPE_CHOICES = [
        ('deposit', '充值'),
        ('withdraw', '提现'),
        ('bet', '投注'),
        ('win', '中奖'),
        ('refund', '退款'),
        ('commission', '佣金'),
        ('bonus', '奖金'),
        ('penalty', '罚金'),
        ('freeze', '冻结'),
        ('unfreeze', '解冻'),
        ('transfer_in', '转入'),
        ('transfer_out', '转出'),
        ('adjustment', '调整'),
        ('other', '其他'),
    ]
    
    FLOW_STATUS_CHOICES = [
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('success', '成功'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ]
    
    flow_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='流水ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    
    # 流水信息
    flow_type = models.CharField(max_length=20, choices=FLOW_TYPE_CHOICES, verbose_name='流水类型')
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='流水金额')
    balance_before = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='流水前余额')
    balance_after = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='流水后余额')
    
    # 流水状态
    status = models.CharField(max_length=20, choices=FLOW_STATUS_CHOICES, default='pending', verbose_name='流水状态')
    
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
        db_table = 'payments_money_flow'
        verbose_name = '资金流水'
        verbose_name_plural = '资金流水'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'flow_type']),
            models.Index(fields=['flow_type', 'status']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['related_id', 'related_type']),
            models.Index(fields=['create_time']),
            models.Index(fields=['success_time']),
        ]
    
    def __str__(self):
        return f"MoneyFlow {self.flow_id} - {self.user.username} - {self.flow_type}"
    
    def clean(self):
        if self.amount <= 0:
            raise ValidationError("流水金额必须大于0")
        
        if self.balance_before < 0:
            raise ValidationError("流水前余额不能为负数")
        
        if self.balance_after < 0:
            raise ValidationError("流水后余额不能为负数")
    
    def is_successful(self):
        """判断流水是否成功"""
        return self.status == 'success'
    
    def is_failed(self):
        """判断流水是否失败"""
        return self.status == 'failed'
    
    def is_pending(self):
        """判断流水是否待处理"""
        return self.status == 'pending'
    
    def can_cancel(self):
        """判断是否可以取消"""
        return self.status in ['pending', 'processing']
    
    def calculate_balance_change(self):
        """计算余额变化"""
        return self.balance_after - self.balance_before


class DepositRecord(models.Model):
    """
    充值记录模型
    """
    DEPOSIT_STATUS_CHOICES = [
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('success', '成功'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ]
    
    DEPOSIT_TYPE_CHOICES = [
        ('online', '在线充值'),
        ('offline', '线下充值'),
        ('bonus', '奖金充值'),
        ('adjustment', '调整充值'),
        ('other', '其他'),
    ]
    
    deposit_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='充值ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    
    # 充值信息
    deposit_type = models.CharField(max_length=20, choices=DEPOSIT_TYPE_CHOICES, verbose_name='充值类型')
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='充值金额')
    actual_amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='实际到账金额')
    commission = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='手续费')
    
    # 充值状态
    status = models.CharField(max_length=20, choices=DEPOSIT_STATUS_CHOICES, default='pending', verbose_name='充值状态')
    
    # 支付信息
    payment_method = models.CharField(max_length=50, blank=True, verbose_name='支付方式')
    payment_id = models.CharField(max_length=200, blank=True, verbose_name='支付ID')
    third_party_id = models.CharField(max_length=200, blank=True, verbose_name='第三方ID')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    failure_reason = models.TextField(blank=True, verbose_name='失败原因')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    success_time = models.DateTimeField(null=True, blank=True, verbose_name='成功时间')
    failure_time = models.DateTimeField(null=True, blank=True, verbose_name='失败时间')
    
    class Meta:
        db_table = 'payments_deposit_record'
        verbose_name = '充值记录'
        verbose_name_plural = '充值记录'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'deposit_type']),
            models.Index(fields=['deposit_type', 'status']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['payment_id']),
            models.Index(fields=['third_party_id']),
            models.Index(fields=['create_time']),
            models.Index(fields=['success_time']),
        ]
    
    def __str__(self):
        return f"DepositRecord {self.deposit_id} - {self.user.username} - {self.amount}"
    
    def clean(self):
        if self.amount <= 0:
            raise ValidationError("充值金额必须大于0")
        
        if self.actual_amount <= 0:
            raise ValidationError("实际到账金额必须大于0")
        
        if self.commission < 0:
            raise ValidationError("手续费不能为负数")
    
    def is_successful(self):
        """判断充值是否成功"""
        return self.status == 'success'
    
    def is_failed(self):
        """判断充值是否失败"""
        return self.status == 'failed'
    
    def is_pending(self):
        """判断充值是否待处理"""
        return self.status == 'pending'
    
    def can_cancel(self):
        """判断是否可以取消"""
        return self.status in ['pending', 'processing']


class WithdrawRecord(models.Model):
    """
    提现记录模型
    """
    WITHDRAW_STATUS_CHOICES = [
        ('pending', '待审核'),
        ('approved', '已通过'),
        ('processing', '处理中'),
        ('success', '成功'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
        ('rejected', '已拒绝'),
    ]
    
    WITHDRAW_TYPE_CHOICES = [
        ('bank_card', '银行卡'),
        ('alipay', '支付宝'),
        ('wechat', '微信'),
        ('other', '其他'),
    ]
    
    withdraw_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='提现ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    
    # 提现信息
    withdraw_type = models.CharField(max_length=20, choices=WITHDRAW_TYPE_CHOICES, verbose_name='提现类型')
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='提现金额')
    actual_amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='实际到账金额')
    commission = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='手续费')
    
    # 提现状态
    status = models.CharField(max_length=20, choices=WITHDRAW_STATUS_CHOICES, default='pending', verbose_name='提现状态')
    
    # 收款信息
    account_name = models.CharField(max_length=100, verbose_name='收款人姓名')
    account_number = models.CharField(max_length=100, verbose_name='收款账号')
    bank_name = models.CharField(max_length=100, blank=True, verbose_name='银行名称')
    bank_branch = models.CharField(max_length=100, blank=True, verbose_name='开户支行')
    
    # 审核信息
    auditor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audited_withdraws', verbose_name='审核人员')
    audit_comment = models.TextField(blank=True, verbose_name='审核意见')
    audit_time = models.DateTimeField(null=True, blank=True, verbose_name='审核时间')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    failure_reason = models.TextField(blank=True, verbose_name='失败原因')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    success_time = models.DateTimeField(null=True, blank=True, verbose_name='成功时间')
    failure_time = models.DateTimeField(null=True, blank=True, verbose_name='失败时间')
    
    class Meta:
        db_table = 'payments_withdraw_record'
        verbose_name = '提现记录'
        verbose_name_plural = '提现记录'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'withdraw_type']),
            models.Index(fields=['withdraw_type', 'status']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['auditor']),
            models.Index(fields=['create_time']),
            models.Index(fields=['success_time']),
        ]
    
    def __str__(self):
        return f"WithdrawRecord {self.withdraw_id} - {self.user.username} - {self.amount}"
    
    def clean(self):
        if self.amount <= 0:
            raise ValidationError("提现金额必须大于0")
        
        if self.actual_amount <= 0:
            raise ValidationError("实际到账金额必须大于0")
        
        if self.commission < 0:
            raise ValidationError("手续费不能为负数")
    
    def is_successful(self):
        """判断提现是否成功"""
        return self.status == 'success'
    
    def is_failed(self):
        """判断提现是否失败"""
        return self.status == 'failed'
    
    def is_pending(self):
        """判断提现是否待审核"""
        return self.status == 'pending'
    
    def is_approved(self):
        """判断提现是否已通过"""
        return self.status == 'approved'
    
    def is_rejected(self):
        """判断提现是否已拒绝"""
        return self.status == 'rejected'
    
    def can_cancel(self):
        """判断是否可以取消"""
        return self.status in ['pending', 'approved', 'processing']
    
    def can_approve(self):
        """判断是否可以审核通过"""
        return self.status == 'pending'
    
    def can_reject(self):
        """判断是否可以审核拒绝"""
        return self.status == 'pending'
    
    def approve(self, auditor, comment: str = ''):
        """
        审核通过
        
        Args:
            auditor: 审核人员
            comment: 审核意见
            
        Returns:
            是否成功
        """
        if not self.can_approve():
            return False
        
        try:
            self.auditor = auditor
            self.status = 'approved'
            self.audit_comment = comment
            self.audit_time = timezone.now()
            self.save(update_fields=['auditor', 'status', 'audit_comment', 'audit_time'])
            
            return True
        except Exception:
            return False
    
    def reject(self, auditor, comment: str = ''):
        """
        审核拒绝
        
        Args:
            auditor: 审核人员
            comment: 审核意见
            
        Returns:
            是否成功
        """
        if not self.can_reject():
            return False
        
        try:
            self.auditor = auditor
            self.status = 'rejected'
            self.audit_comment = comment
            self.audit_time = timezone.now()
            self.save(update_fields=['auditor', 'status', 'audit_comment', 'audit_time'])
            
            return True
        except Exception:
            return False


class MoneyFlowManager:
    """资金流水管理器"""
    
    def __init__(self):
        pass
    
    def create_flow(self, user, flow_type: str, amount: Decimal, balance_before: Decimal, 
                   balance_after: Decimal, related_id: str = '', related_type: str = '', 
                   remark: str = '') -> MoneyFlow:
        """
        创建资金流水
        
        Args:
            user: 用户对象
            flow_type: 流水类型
            amount: 流水金额
            balance_before: 流水前余额
            balance_after: 流水后余额
            related_id: 关联ID
            related_type: 关联类型
            remark: 备注
            
        Returns:
            资金流水对象
        """
        flow = MoneyFlow.objects.create(
            user=user,
            flow_type=flow_type,
            amount=amount,
            balance_before=balance_before,
            balance_after=balance_after,
            related_id=related_id,
            related_type=related_type,
            remark=remark,
            status='success',
            success_time=timezone.now()
        )
        
        return flow
    
    def get_user_flows(self, user, flow_type: str = None, status: str = None, 
                      start_date=None, end_date=None, page: int = 1, page_size: int = 20):
        """
        获取用户资金流水
        
        Args:
            user: 用户对象
            flow_type: 流水类型
            status: 流水状态
            start_date: 开始日期
            end_date: 结束日期
            page: 页码
            page_size: 每页数量
            
        Returns:
            资金流水列表
        """
        queryset = MoneyFlow.objects.filter(user=user)
        
        if flow_type:
            queryset = queryset.filter(flow_type=flow_type)
        if status:
            queryset = queryset.filter(status=status)
        if start_date:
            queryset = queryset.filter(create_time__gte=start_date)
        if end_date:
            queryset = queryset.filter(create_time__lte=end_date)
        
        # 分页
        total_count = queryset.count()
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        flows = queryset.order_by('-create_time')[start_index:end_index]
        
        return {
            'flows': flows,
            'total_count': total_count,
            'page': page,
            'page_size': page_size,
            'total_pages': (total_count + page_size - 1) // page_size
        }
    
    def get_user_statistics(self, user, start_date=None, end_date=None):
        """
        获取用户资金流水统计
        
        Args:
            user: 用户对象
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            统计信息
        """
        queryset = MoneyFlow.objects.filter(user=user, status='success')
        
        if start_date:
            queryset = queryset.filter(create_time__gte=start_date)
        if end_date:
            queryset = queryset.filter(create_time__lte=end_date)
        
        stats = queryset.aggregate(
            total_deposit=models.Sum('amount', filter=models.Q(flow_type='deposit')),
            total_withdraw=models.Sum('amount', filter=models.Q(flow_type='withdraw')),
            total_bet=models.Sum('amount', filter=models.Q(flow_type='bet')),
            total_win=models.Sum('amount', filter=models.Q(flow_type='win')),
            total_refund=models.Sum('amount', filter=models.Q(flow_type='refund')),
            total_commission=models.Sum('amount', filter=models.Q(flow_type='commission')),
            total_bonus=models.Sum('amount', filter=models.Q(flow_type='bonus')),
            total_penalty=models.Sum('amount', filter=models.Q(flow_type='penalty')),
        )
        
        return stats
