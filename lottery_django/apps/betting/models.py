"""
投注相关模型
"""
from django.db import models
from django.contrib.postgres.fields import JSONField
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from apps.users.models import User
from apps.sports.models import FootballMatch, BasketballMatch, Market, Bookmaker
import uuid


class BetType(models.Model):
    """投注类型模型"""
    BET_TYPE_CHOICES = [
        ('single', '单注'),
        ('multiple', '串注'),
        ('system', '系统注'),
        ('combo', '组合注'),
        ('parlay', '过关注'),
    ]
    
    SPORT_TYPE_CHOICES = [
        ('football', '足球'),
        ('basketball', '篮球'),
        ('tennis', '网球'),
        ('esports', '电竞'),
    ]
    
    bet_type_id = models.CharField(max_length=50, unique=True, verbose_name='投注类型ID')
    name = models.CharField(max_length=100, verbose_name='投注类型名称')
    name_en = models.CharField(max_length=100, verbose_name='英文名称')
    bet_type = models.CharField(max_length=20, choices=BET_TYPE_CHOICES, verbose_name='投注类型')
    sport_type = models.CharField(max_length=20, choices=SPORT_TYPE_CHOICES, verbose_name='运动类型')
    description = models.TextField(blank=True, verbose_name='描述')
    min_bet_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1.00'), verbose_name='最小投注金额')
    max_bet_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('10000.00'), verbose_name='最大投注金额')
    max_odds = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('100.00'), verbose_name='最大赔率')
    min_odds = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('1.01'), verbose_name='最小赔率')
    max_selections = models.IntegerField(default=1, verbose_name='最大选择数')
    min_selections = models.IntegerField(default=1, verbose_name='最小选择数')
    commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0000'), verbose_name='佣金率')
    is_active = models.BooleanField(default=True, verbose_name='是否激活')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'betting_bet_type'
        verbose_name = '投注类型'
        verbose_name_plural = '投注类型'
        ordering = ['sort_order', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.bet_type})"


class Bet(models.Model):
    """投注模型"""
    BET_STATUS_CHOICES = [
        ('pending', '待处理'),
        ('confirmed', '已确认'),
        ('won', '中奖'),
        ('lost', '未中奖'),
        ('cancelled', '已取消'),
        ('refunded', '已退款'),
    ]
    
    BET_TYPE_CHOICES = [
        ('single', '单注'),
        ('multiple', '串注'),
        ('system', '系统注'),
        ('combo', '组合注'),
        ('parlay', '过关注'),
    ]
    
    LOTTERY_TYPE_CHOICES = [
        ('ssc', '时时彩'),
        ('pk10', 'PK10'),
        ('3d', '3D'),
        ('p3p5', 'P3P5'),
        ('11x5', '11选5'),
        ('k3', '快3'),
        ('lhc', '六合彩'),
        ('fc3d', '福彩3D'),
        ('pl3', '排列3'),
        ('pl5', '排列5'),
    ]
    
    bet_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='投注ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    bet_type = models.ForeignKey(BetType, on_delete=models.CASCADE, verbose_name='投注类型')
    
    # 投注基本信息
    lottery_type = models.CharField(max_length=20, choices=LOTTERY_TYPE_CHOICES, default='ssc', verbose_name='彩票类型')
    draw_number = models.CharField(max_length=50, default='', blank=True, verbose_name='期号')
    bet_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='投注金额')
    potential_win = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='预期奖金')
    actual_win = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='实际奖金')
    
    # 投注状态
    status = models.CharField(max_length=20, choices=BET_STATUS_CHOICES, default='pending', verbose_name='投注状态')
    odds = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('1.00'), verbose_name='赔率')
    
    # 关联信息
    match = models.ForeignKey(FootballMatch, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='关联比赛')
    market = models.ForeignKey(Market, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='关联市场')
    bookmaker = models.ForeignKey(Bookmaker, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='关联博彩公司')
    
    # 投注数据
    bet_data = models.JSONField(default=dict, blank=True, verbose_name='投注数据')
    bet_numbers = models.TextField(blank=True, verbose_name='投注号码')
    bet_pattern = models.CharField(max_length=100, blank=True, verbose_name='投注模式')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    draw_time = models.DateTimeField(null=True, blank=True, verbose_name='开奖时间')
    result_time = models.DateTimeField(null=True, blank=True, verbose_name='结果时间')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'betting_bet'
        verbose_name = '投注'
        verbose_name_plural = '投注'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'create_time']),
            models.Index(fields=['lottery_type', 'draw_number']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['bet_type', 'status']),
        ]
    
    def __str__(self):
        return f"Bet {self.bet_id} - {self.user.username} - {self.bet_amount}"
    
    def calculate_potential_win(self):
        """计算预期奖金"""
        self.potential_win = self.bet_amount * self.odds
        return self.potential_win


class BetSelection(models.Model):
    """投注选择模型"""
    SELECTION_TYPE_CHOICES = [
        ('win', '胜'),
        ('draw', '平'),
        ('lose', '负'),
        ('over', '大'),
        ('under', '小'),
        ('home', '主队'),
        ('away', '客队'),
        ('both', '双方'),
        ('yes', '是'),
        ('no', '否'),
    ]
    
    selection_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='选择ID')
    bet = models.ForeignKey(Bet, on_delete=models.CASCADE, verbose_name='投注')
    bet_type = models.CharField(max_length=20, choices=SELECTION_TYPE_CHOICES, default='single', verbose_name='选择类型')
    selection_name = models.CharField(max_length=100, verbose_name='选择名称')
    selection_data = models.JSONField(default=dict, blank=True, verbose_name='选择数据')
    odds = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('1.00'), verbose_name='赔率')
    is_winner = models.BooleanField(default=False, verbose_name='是否中奖')
    result_data = models.JSONField(default=dict, blank=True, verbose_name='结果数据')
    
    # 关联信息
    match = models.ForeignKey(FootballMatch, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='关联比赛')
    market = models.ForeignKey(Market, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='关联市场')
    bookmaker = models.ForeignKey(Bookmaker, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='关联博彩公司')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'betting_bet_selection'
        verbose_name = '投注选择'
        verbose_name_plural = '投注选择'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['bet', 'create_time']),
            models.Index(fields=['bet_type', 'is_winner']),
        ]
    
    def __str__(self):
        return f"Selection {self.selection_id} - {self.selection_name}"


class Order(models.Model):
    """订单模型"""
    ORDER_STATUS_CHOICES = [
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
        ('failed', '失败'),
    ]
    
    ORDER_TYPE_CHOICES = [
        ('bet', '投注订单'),
        ('withdrawal', '提现订单'),
        ('deposit', '充值订单'),
        ('refund', '退款订单'),
    ]
    
    order_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='订单ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    order_type = models.CharField(max_length=20, choices=ORDER_TYPE_CHOICES, verbose_name='订单类型')
    order_status = models.CharField(max_length=20, choices=ORDER_STATUS_CHOICES, default='pending', verbose_name='订单状态')
    
    # 金额信息
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='订单金额')
    fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='手续费')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='总金额')
    
    # 关联信息
    bet = models.ForeignKey(Bet, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='关联投注')
    payment_method = models.CharField(max_length=50, blank=True, verbose_name='支付方式')
    payment_reference = models.CharField(max_length=100, blank=True, verbose_name='支付参考号')
    
    # 订单数据
    order_data = models.JSONField(default=dict, blank=True, verbose_name='订单数据')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    complete_time = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'betting_order'
        verbose_name = '订单'
        verbose_name_plural = '订单'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'create_time']),
            models.Index(fields=['order_type', 'order_status']),
            models.Index(fields=['order_status', 'create_time']),
        ]
    
    def __str__(self):
        return f"Order {self.order_id} - {self.user.username} - {self.amount}"
    
    def calculate_total_amount(self):
        """计算总金额"""
        self.total_amount = self.amount + self.fee
        return self.total_amount


class FollowOrder(models.Model):
    """跟单管理模型"""
    FOLLOW_STATUS_CHOICES = [
        ('active', '激活'),
        ('paused', '暂停'),
        ('stopped', '停止'),
        ('completed', '完成'),
    ]
    
    FOLLOW_TYPE_CHOICES = [
        ('percentage', '按百分比'),
        ('fixed', '固定金额'),
        ('range', '范围金额'),
    ]
    
    follow_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='跟单ID')
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='follow_orders', verbose_name='跟单用户')
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followed_orders', verbose_name='目标用户')
    
    # 跟单策略
    follow_type = models.CharField(max_length=20, choices=FOLLOW_TYPE_CHOICES, default='percentage', verbose_name='跟单类型')
    follow_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('50.00'), verbose_name='跟单百分比')
    follow_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('10.00'), verbose_name='固定跟单金额')
    min_follow_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1.00'), verbose_name='最小跟单金额')
    max_follow_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('100.00'), verbose_name='最大跟单金额')
    
    # 跟单设置
    max_follow_bets = models.IntegerField(default=10, verbose_name='最大跟单次数')
    follow_hours = models.IntegerField(default=24, verbose_name='跟单时间范围(小时)')
    auto_follow = models.BooleanField(default=True, verbose_name='自动跟单')
    
    # 佣金设置
    commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0500'), 
                                        validators=[MinValueValidator(Decimal('0.01')), MaxValueValidator(Decimal('0.10'))],
                                        verbose_name='发起者佣金比例')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=FOLLOW_STATUS_CHOICES, default='active', verbose_name='跟单状态')
    total_followed = models.IntegerField(default=0, verbose_name='总跟单次数')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='总跟单金额')
    success_count = models.IntegerField(default=0, verbose_name='成功次数')
    win_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='中奖金额')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    last_follow_time = models.DateTimeField(null=True, blank=True, verbose_name='最后跟单时间')
    end_time = models.DateTimeField(null=True, blank=True, verbose_name='结束时间')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'betting_follow_order'
        verbose_name = '跟单管理'
        verbose_name_plural = '跟单管理'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['follower', 'status']),
            models.Index(fields=['target_user', 'status']),
            models.Index(fields=['status', 'create_time']),
        ]
    
    def __str__(self):
        return f"Follow {self.follow_id} - {self.follower.username} -> {self.target_user.username}"
    
    def calculate_follow_amount(self, original_amount):
        """计算跟单金额"""
        if self.follow_type == 'percentage':
            return original_amount * (self.follow_percentage / 100)
        elif self.follow_type == 'fixed':
            return min(self.follow_amount, original_amount)
        elif self.follow_type == 'range':
            return min(max(original_amount, self.min_follow_amount), self.max_follow_amount)
        return original_amount


class FollowRecord(models.Model):
    """跟单记录模型"""
    RECORD_STATUS_CHOICES = [
        ('pending', '待处理'),
        ('success', '成功'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ]
    
    record_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='记录ID')
    follow_order = models.ForeignKey(FollowOrder, on_delete=models.CASCADE, related_name='records', verbose_name='跟单订单')
    original_bet = models.ForeignKey(Bet, on_delete=models.CASCADE, related_name='follow_records', verbose_name='原始投注')
    follow_bet = models.ForeignKey(Bet, on_delete=models.CASCADE, related_name='follow_source', verbose_name='跟单投注')
    
    # 跟单信息
    follow_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='跟单金额')
    original_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='原始金额')
    follow_ratio = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='跟单比例')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=RECORD_STATUS_CHOICES, default='pending', verbose_name='记录状态')
    is_winner = models.BooleanField(default=False, verbose_name='是否中奖')
    win_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='中奖金额')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'betting_follow_record'
        verbose_name = '跟单记录'
        verbose_name_plural = '跟单记录'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['follow_order', 'create_time']),
            models.Index(fields=['original_bet', 'status']),
            models.Index(fields=['follow_bet', 'status']),
        ]
    
    def __str__(self):
        return f"Record {self.record_id} - {self.follow_amount}"


class BetLimit(models.Model):
    """投注限制模型"""
    LIMIT_TYPE_CHOICES = [
        ('daily', '每日限制'),
        ('weekly', '每周限制'),
        ('monthly', '每月限制'),
        ('single', '单注限制'),
        ('total', '总额限制'),
    ]
    
    limit_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='限制ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    limit_type = models.CharField(max_length=20, choices=LIMIT_TYPE_CHOICES, verbose_name='限制类型')
    lottery_type = models.CharField(max_length=20, blank=True, verbose_name='彩票类型')
    
    # 限制设置
    max_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='最大金额')
    current_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='当前金额')
    reset_time = models.DateTimeField(null=True, blank=True, verbose_name='重置时间')
    
    # 状态信息
    is_active = models.BooleanField(default=True, verbose_name='是否激活')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'betting_bet_limit'
        verbose_name = '投注限制'
        verbose_name_plural = '投注限制'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['user', 'limit_type']),
            models.Index(fields=['lottery_type', 'is_active']),
        ]
    
    def __str__(self):
        return f"Limit {self.limit_id} - {self.user.username} - {self.limit_type}"


class BettingMethod(models.Model):
    """投注方式模型"""
    BETTING_METHOD_CHOICES = [
        ('normal', '普通购买'),
        ('follow', '发起跟单'),
        ('group_buying', '发起合买'),
    ]
    
    method_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='投注方式ID')
    method_type = models.CharField(max_length=20, choices=BETTING_METHOD_CHOICES, verbose_name='投注方式类型')
    name = models.CharField(max_length=100, verbose_name='投注方式名称')
    description = models.TextField(blank=True, verbose_name='描述')
    
    # 配置信息
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    min_commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.01'), verbose_name='最小佣金比例')
    max_commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.10'), verbose_name='最大佣金比例')
    default_commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.05'), verbose_name='默认佣金比例')
    
    # 平台佣金设置
    platform_commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.10'), verbose_name='平台佣金比例')
    
    # 排序和显示
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    icon = models.CharField(max_length=100, blank=True, verbose_name='图标')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'betting_betting_method'
        verbose_name = '投注方式'
        verbose_name_plural = '投注方式'
        ordering = ['sort_order', 'name']
        indexes = [
            models.Index(fields=['method_type', 'is_active']),
            models.Index(fields=['is_active', 'sort_order']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_method_type_display()})"


class BettingMethodSetting(models.Model):
    """投注方式配置模型"""
    SETTING_TYPE_CHOICES = [
        ('commission', '佣金设置'),
        ('limit', '限制设置'),
        ('display', '显示设置'),
        ('notification', '通知设置'),
    ]
    
    setting_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='配置ID')
    betting_method = models.ForeignKey(BettingMethod, on_delete=models.CASCADE, related_name='settings', verbose_name='投注方式')
    setting_type = models.CharField(max_length=20, choices=SETTING_TYPE_CHOICES, verbose_name='配置类型')
    setting_key = models.CharField(max_length=100, verbose_name='配置键')
    setting_value = models.TextField(verbose_name='配置值')
    setting_description = models.TextField(blank=True, verbose_name='配置描述')
    
    # 配置状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'betting_betting_method_setting'
        verbose_name = '投注方式配置'
        verbose_name_plural = '投注方式配置'
        ordering = ['betting_method', 'setting_type', 'setting_key']
        unique_together = ['betting_method', 'setting_key']
        indexes = [
            models.Index(fields=['betting_method', 'setting_type']),
            models.Index(fields=['setting_type', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.betting_method.name} - {self.setting_key}"


class BettingMethodCommission(models.Model):
    """投注方式佣金记录模型"""
    COMMISSION_STATUS_CHOICES = [
        ('pending', '待结算'),
        ('settled', '已结算'),
        ('cancelled', '已取消'),
    ]
    
    commission_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='佣金ID')
    betting_method = models.ForeignKey(BettingMethod, on_delete=models.CASCADE, verbose_name='投注方式')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    
    # 佣金信息
    commission_type = models.CharField(max_length=30, verbose_name='佣金类型')
    base_amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='基础金额')
    commission_rate = models.DecimalField(max_digits=5, decimal_places=4, verbose_name='佣金比例')
    commission_amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='佣金金额')
    
    # 佣金状态
    status = models.CharField(max_length=20, choices=COMMISSION_STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 关联信息
    related_id = models.CharField(max_length=200, blank=True, verbose_name='关联ID')
    related_type = models.CharField(max_length=50, blank=True, verbose_name='关联类型')
    
    # 结算信息
    settle_time = models.DateTimeField(null=True, blank=True, verbose_name='结算时间')
    settle_remark = models.TextField(blank=True, verbose_name='结算备注')
    
    # 备注信息
    remark = models.TextField(blank=True, verbose_name='备注')
    
    # 时间信息
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'betting_betting_method_commission'
        verbose_name = '投注方式佣金'
        verbose_name_plural = '投注方式佣金'
        ordering = ['-create_time']
        indexes = [
            models.Index(fields=['betting_method', 'user']),
            models.Index(fields=['commission_type', 'status']),
            models.Index(fields=['status', 'create_time']),
            models.Index(fields=['related_id', 'related_type']),
        ]
    
    def __str__(self):
        return f"Commission {self.commission_id} - {self.betting_method.name} - {self.user.username}"