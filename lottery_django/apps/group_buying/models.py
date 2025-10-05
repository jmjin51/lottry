"""
合买系统数据模型
"""
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
import uuid


class GroupBuying(models.Model):
    """合买模型"""
    
    STATUS_CHOICES = [
        ('recruiting', '招募中'),
        ('recruited', '已满员'),
        ('closed', '已关闭'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
    ]
    
    LOTTERY_TYPES = [
        ('ssc', '时时彩'),
        ('pk10', 'PK10'),
        ('fc3d', '福彩3D'),
        ('pl3', '排列3'),
        ('pl5', '排列5'),
        ('dlt', '大乐透'),
        ('ssq', '双色球'),
        ('qlc', '七乐彩'),
    ]
    
    # 基本信息
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200, verbose_name='合买标题')
    description = models.TextField(blank=True, verbose_name='合买描述')
    
    # 发起人信息
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
                               related_name='created_group_buyings', verbose_name='发起人')
    
    # 彩票信息
    lottery_type = models.CharField(max_length=20, choices=LOTTERY_TYPES, verbose_name='彩票类型')
    lottery_period = models.CharField(max_length=50, verbose_name='彩票期号')
    lottery_date = models.DateTimeField(verbose_name='开奖时间')
    
    # 合买设置
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='总金额')
    min_join_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='最小参与金额')
    max_join_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='最大参与金额')
    max_members = models.PositiveIntegerField(default=10, verbose_name='最大参与人数')
    
    # 佣金设置
    commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0500'), 
                                        validators=[MinValueValidator(Decimal('0.01')), MaxValueValidator(Decimal('0.10'))],
                                        verbose_name='发起者佣金比例')
    
    # 合买状态
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='recruiting', verbose_name='状态')
    current_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='当前金额')
    current_members = models.PositiveIntegerField(default=0, verbose_name='当前参与人数')
    
    # 中奖信息
    winning_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='中奖金额')
    creator_winning = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='发起人中奖金额')
    members_winning = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='参与人中奖金额')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    closed_at = models.DateTimeField(null=True, blank=True, verbose_name='关闭时间')
    
    # 其他设置
    is_public = models.BooleanField(default=True, verbose_name='是否公开')
    auto_close = models.BooleanField(default=True, verbose_name='自动关闭')
    close_before_minutes = models.PositiveIntegerField(default=5, verbose_name='开奖前几分钟关闭')
    
    class Meta:
        db_table = 'group_buyings'
        verbose_name = '合买'
        verbose_name_plural = '合买'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['lottery_type', 'lottery_period']),
            models.Index(fields=['creator', 'status']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['lottery_date']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.get_lottery_type_display()}"
    
    def can_join(self, user, amount):
        """检查用户是否可以参与合买"""
        if self.status != 'recruiting':
            return False, "合买已关闭或已完成"
        
        if user == self.creator:
            return False, "发起人不能参与自己的合买"
        
        if amount < self.min_join_amount:
            return False, f"参与金额不能少于{self.min_join_amount}元"
        
        if amount > self.max_join_amount:
            return False, f"参与金额不能超过{self.max_join_amount}元"
        
        if self.current_amount + amount > self.total_amount:
            return False, "参与金额超过剩余金额"
        
        if self.current_members >= self.max_members:
            return False, "合买人数已满"
        
        return True, "可以参与"
    
    def is_full(self):
        """检查合买是否已满员"""
        return self.current_amount >= self.total_amount or self.current_members >= self.max_members
    
    def get_remaining_amount(self):
        """获取剩余金额"""
        return self.total_amount - self.current_amount
    
    def get_remaining_members(self):
        """获取剩余参与人数"""
        return self.max_members - self.current_members
    
    def get_creator_share(self):
        """获取发起人份额"""
        if self.current_amount > 0:
            return (self.total_amount - self.current_amount) / self.total_amount
        return 0
    
    def get_member_share(self, amount):
        """获取参与人份额"""
        if self.total_amount > 0:
            return amount / self.total_amount
        return 0


class GroupBuyingMember(models.Model):
    """合买参与人模型"""
    
    STATUS_CHOICES = [
        ('pending', '待确认'),
        ('confirmed', '已确认'),
        ('cancelled', '已取消'),
        ('refunded', '已退款'),
    ]
    
    group_buying = models.ForeignKey(GroupBuying, on_delete=models.CASCADE, 
                                   related_name='members', verbose_name='合买')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
                            related_name='group_buying_participations', verbose_name='参与人')
    
    # 参与信息
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='参与金额')
    share_ratio = models.DecimalField(max_digits=5, decimal_places=4, verbose_name='份额比例')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 中奖信息
    winning_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='中奖金额')
    bonus_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='奖金金额')
    
    # 时间信息
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='参与时间')
    confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='确认时间')
    cancelled_at = models.DateTimeField(null=True, blank=True, verbose_name='取消时间')
    
    class Meta:
        db_table = 'group_buying_members'
        verbose_name = '合买参与人'
        verbose_name_plural = '合买参与人'
        unique_together = ['group_buying', 'user']
        indexes = [
            models.Index(fields=['group_buying', 'status']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['joined_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.group_buying.title} ({self.amount}元)"
    
    def confirm(self):
        """确认参与"""
        if self.status == 'pending':
            self.status = 'confirmed'
            self.confirmed_at = timezone.now()
            self.save()
            return True
        return False
    
    def cancel(self):
        """取消参与"""
        if self.status in ['pending', 'confirmed']:
            self.status = 'cancelled'
            self.cancelled_at = timezone.now()
            self.save()
            return True
        return False


class GroupBuyingOrder(models.Model):
    """合买订单模型"""
    
    STATUS_CHOICES = [
        ('pending', '待支付'),
        ('paid', '已支付'),
        ('cancelled', '已取消'),
        ('refunded', '已退款'),
        ('completed', '已完成'),
    ]
    
    group_buying = models.ForeignKey(GroupBuying, on_delete=models.CASCADE, 
                                   related_name='orders', verbose_name='合买')
    member = models.ForeignKey(GroupBuyingMember, on_delete=models.CASCADE, 
                              related_name='orders', verbose_name='参与人')
    
    # 订单信息
    order_no = models.CharField(max_length=50, unique=True, verbose_name='订单号')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='订单金额')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 支付信息
    payment_method = models.CharField(max_length=50, blank=True, verbose_name='支付方式')
    payment_time = models.DateTimeField(null=True, blank=True, verbose_name='支付时间')
    payment_no = models.CharField(max_length=100, blank=True, verbose_name='支付流水号')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'group_buying_orders'
        verbose_name = '合买订单'
        verbose_name_plural = '合买订单'
        indexes = [
            models.Index(fields=['order_no']),
            models.Index(fields=['group_buying', 'status']),
            models.Index(fields=['member', 'status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.order_no} - {self.amount}元"
    
    def generate_order_no(self):
        """生成订单号"""
        import time
        timestamp = str(int(time.time() * 1000))
        return f"GB{timestamp}{self.member.user.id:04d}"


class GroupBuyingTicket(models.Model):
    """合买彩票模型"""
    
    STATUS_CHOICES = [
        ('pending', '待开奖'),
        ('winning', '中奖'),
        ('losing', '未中奖'),
        ('cancelled', '已取消'),
    ]
    
    group_buying = models.ForeignKey(GroupBuying, on_delete=models.CASCADE, 
                                   related_name='tickets', verbose_name='合买')
    
    # 彩票信息
    ticket_no = models.CharField(max_length=50, verbose_name='彩票号码')
    ticket_type = models.CharField(max_length=50, verbose_name='彩票类型')
    ticket_content = models.TextField(verbose_name='彩票内容')
    ticket_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='彩票金额')
    
    # 中奖信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    winning_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='中奖金额')
    bonus_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='奖金金额')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'group_buying_tickets'
        verbose_name = '合买彩票'
        verbose_name_plural = '合买彩票'
        indexes = [
            models.Index(fields=['group_buying', 'status']),
            models.Index(fields=['ticket_no']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.ticket_no} - {self.ticket_amount}元"


class GroupBuyingStatistics(models.Model):
    """合买统计模型"""
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
                           related_name='group_buying_stats', verbose_name='用户')
    
    # 发起统计
    created_count = models.PositiveIntegerField(default=0, verbose_name='发起合买次数')
    created_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='发起合买总金额')
    created_winning = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='发起合买中奖金额')
    
    # 参与统计
    participated_count = models.PositiveIntegerField(default=0, verbose_name='参与合买次数')
    participated_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='参与合买总金额')
    participated_winning = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='参与合买中奖金额')
    
    # 总统计
    total_count = models.PositiveIntegerField(default=0, verbose_name='总合买次数')
    total_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='总合买金额')
    total_winning = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name='总中奖金额')
    
    # 时间信息
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'group_buying_statistics'
        verbose_name = '合买统计'
        verbose_name_plural = '合买统计'
        unique_together = ['user']
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['updated_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - 合买统计"
    
    def get_win_rate(self):
        """获取中奖率"""
        if self.total_count > 0:
            return (self.total_winning / self.total_amount) * 100
        return 0
    
    def get_profit_rate(self):
        """获取盈利率"""
        if self.total_amount > 0:
            return ((self.total_winning - self.total_amount) / self.total_amount) * 100
        return 0
