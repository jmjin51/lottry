"""
会员管理数据模型
"""

from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal
import uuid


class MemberGroup(models.Model):
    """会员分组模型"""
    
    LEVEL_CHOICES = [
        ('bronze', '铜牌'),
        ('silver', '银牌'),
        ('gold', '金牌'),
        ('platinum', '白金'),
        ('diamond', '钻石'),
        ('vip', 'VIP'),
    ]
    
    STATUS_CHOICES = [
        ('active', '启用'),
        ('inactive', '禁用'),
    ]
    
    # 基本信息
    name = models.CharField(max_length=100, unique=True, verbose_name='分组名称')
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, verbose_name='等级')
    description = models.TextField(blank=True, verbose_name='分组描述')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    
    # 等级设置
    min_points = models.IntegerField(default=0, verbose_name='最低积分要求')
    max_points = models.IntegerField(null=True, blank=True, verbose_name='最高积分限制')
    upgrade_points = models.IntegerField(default=1000, verbose_name='升级所需积分')
    
    # 权益设置
    discount_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'), verbose_name='折扣率(%)')
    bonus_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'), verbose_name='奖金加成(%)')
    withdraw_limit = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('10000.00'), verbose_name='提现限额')
    daily_bet_limit = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('50000.00'), verbose_name='日投注限额')
    
    # 特殊权益
    free_withdraw_count = models.PositiveIntegerField(default=0, verbose_name='免费提现次数')
    priority_support = models.BooleanField(default=False, verbose_name='优先客服')
    exclusive_games = models.BooleanField(default=False, verbose_name='专属游戏')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'member_groups'
        verbose_name = '会员分组'
        verbose_name_plural = '会员分组'
        ordering = ['min_points']
        indexes = [
            models.Index(fields=['level', 'status']),
            models.Index(fields=['min_points', 'max_points']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_level_display()})"
    
    def is_active(self):
        return self.status == 'active'


class MemberRule(models.Model):
    """会员规则模型"""
    
    RULE_TYPE_CHOICES = [
        ('registration', '注册规则'),
        ('upgrade', '升级规则'),
        ('downgrade', '降级规则'),
        ('bonus', '奖金规则'),
        ('withdraw', '提现规则'),
        ('betting', '投注规则'),
        ('points', '积分规则'),
    ]
    
    STATUS_CHOICES = [
        ('active', '启用'),
        ('inactive', '禁用'),
    ]
    
    # 基本信息
    name = models.CharField(max_length=200, verbose_name='规则名称')
    rule_type = models.CharField(max_length=20, choices=RULE_TYPE_CHOICES, verbose_name='规则类型')
    description = models.TextField(verbose_name='规则描述')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    
    # 规则条件
    conditions = models.JSONField(default=dict, verbose_name='规则条件')
    actions = models.JSONField(default=dict, verbose_name='规则动作')
    
    # 适用范围
    target_groups = models.ManyToManyField(MemberGroup, blank=True, verbose_name='适用分组')
    target_users = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, verbose_name='适用用户')
    
    # 优先级和排序
    priority = models.PositiveIntegerField(default=0, verbose_name='优先级')
    sort_order = models.PositiveIntegerField(default=0, verbose_name='排序')
    
    # 时间设置
    start_time = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    end_time = models.DateTimeField(null=True, blank=True, verbose_name='结束时间')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'member_rules'
        verbose_name = '会员规则'
        verbose_name_plural = '会员规则'
        ordering = ['priority', 'sort_order']
        indexes = [
            models.Index(fields=['rule_type', 'status']),
            models.Index(fields=['priority', 'sort_order']),
            models.Index(fields=['start_time', 'end_time']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_rule_type_display()})"
    
    def is_valid(self):
        now = timezone.now()
        return (self.status == 'active' and 
                (self.start_time is None or self.start_time <= now) and
                (self.end_time is None or now <= self.end_time))


class Member(models.Model):
    """会员模型"""
    
    STATUS_CHOICES = [
        ('active', '正常'),
        ('inactive', '禁用'),
        ('suspended', '暂停'),
        ('banned', '封禁'),
    ]
    
    GENDER_CHOICES = [
        ('male', '男'),
        ('female', '女'),
        ('other', '其他'),
    ]
    
    # 基本信息
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='member', verbose_name='用户')
    member_id = models.CharField(max_length=50, unique=True, verbose_name='会员编号')
    nickname = models.CharField(max_length=100, blank=True, verbose_name='昵称')
    avatar = models.URLField(max_length=500, blank=True, verbose_name='头像')
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True, verbose_name='性别')
    birthday = models.DateField(null=True, blank=True, verbose_name='生日')
    
    # 会员信息
    group = models.ForeignKey(MemberGroup, on_delete=models.SET_NULL, null=True, blank=True, related_name='members', verbose_name='会员分组')
    level = models.CharField(max_length=20, default='bronze', verbose_name='会员等级')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    
    # 积分和余额
    points = models.IntegerField(default=0, verbose_name='积分')
    total_points_earned = models.IntegerField(default=0, verbose_name='累计获得积分')
    total_points_spent = models.IntegerField(default=0, verbose_name='累计消费积分')
    
    # 统计信息
    total_bet_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总投注金额')
    total_win_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总中奖金额')
    total_withdraw_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总提现金额')
    total_deposit_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总充值金额')
    
    # 活动统计
    login_count = models.PositiveIntegerField(default=0, verbose_name='登录次数')
    last_login_at = models.DateTimeField(null=True, blank=True, verbose_name='最后登录时间')
    last_bet_at = models.DateTimeField(null=True, blank=True, verbose_name='最后投注时间')
    last_withdraw_at = models.DateTimeField(null=True, blank=True, verbose_name='最后提现时间')
    
    # 邀请关系
    inviter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='invited_members', verbose_name='邀请人')
    invite_code = models.CharField(max_length=20, unique=True, verbose_name='邀请码')
    
    # 时间信息
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='加入时间')
    upgraded_at = models.DateTimeField(null=True, blank=True, verbose_name='升级时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'members'
        verbose_name = '会员'
        verbose_name_plural = '会员'
        ordering = ['-joined_at']
        indexes = [
            models.Index(fields=['member_id']),
            models.Index(fields=['group', 'status']),
            models.Index(fields=['level', 'status']),
            models.Index(fields=['points']),
            models.Index(fields=['invite_code']),
            models.Index(fields=['joined_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} ({self.member_id})"
    
    def save(self, *args, **kwargs):
        if not self.member_id:
            self.member_id = self.generate_member_id()
        if not self.invite_code:
            self.invite_code = self.generate_invite_code()
        super().save(*args, **kwargs)
    
    def generate_member_id(self):
        """生成会员编号"""
        import random
        return f"M{timezone.now().strftime('%Y%m%d')}{random.randint(1000, 9999)}"
    
    def generate_invite_code(self):
        """生成邀请码"""
        import random
        import string
        return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    
    def is_active(self):
        return self.status == 'active'
    
    def can_upgrade(self):
        """检查是否可以升级"""
        if not self.group:
            return False
        return self.points >= self.group.upgrade_points
    
    def get_available_groups(self):
        """获取可升级的分组"""
        return MemberGroup.objects.filter(
            min_points__lte=self.points,
            status='active'
        ).order_by('-min_points')


class MemberBalance(models.Model):
    """会员余额模型"""
    
    BALANCE_TYPE_CHOICES = [
        ('main', '主账户'),
        ('bonus', '奖金账户'),
        ('freeze', '冻结账户'),
        ('points', '积分账户'),
    ]
    
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='balances', verbose_name='会员')
    balance_type = models.CharField(max_length=20, choices=BALANCE_TYPE_CHOICES, verbose_name='余额类型')
    amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='余额')
    
    # 限额设置
    min_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='最小余额')
    max_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('999999.99'), verbose_name='最大余额')
    
    # 状态信息
    is_frozen = models.BooleanField(default=False, verbose_name='是否冻结')
    freeze_reason = models.TextField(blank=True, verbose_name='冻结原因')
    freeze_time = models.DateTimeField(null=True, blank=True, verbose_name='冻结时间')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'member_balances'
        verbose_name = '会员余额'
        verbose_name_plural = '会员余额'
        unique_together = ('member', 'balance_type')
        indexes = [
            models.Index(fields=['member', 'balance_type']),
            models.Index(fields=['balance_type', 'is_frozen']),
        ]
    
    def __str__(self):
        return f"{self.member.user.username} - {self.get_balance_type_display()} ({self.amount})"
    
    def can_withdraw(self, amount):
        """检查是否可以提现"""
        if self.is_frozen:
            return False, "账户已冻结"
        if amount < self.min_amount:
            return False, f"提现金额不能小于{self.min_amount}"
        if amount > self.amount:
            return False, "余额不足"
        return True, "可以提现"


class MemberPoints(models.Model):
    """会员积分模型"""
    
    POINT_TYPE_CHOICES = [
        ('earn', '获得'),
        ('spend', '消费'),
        ('expire', '过期'),
        ('adjust', '调整'),
        ('bonus', '奖金'),
        ('activity', '活动'),
    ]
    
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='point_records', verbose_name='会员')
    point_type = models.CharField(max_length=20, choices=POINT_TYPE_CHOICES, verbose_name='积分类型')
    points = models.IntegerField(verbose_name='积分数量')
    balance = models.IntegerField(verbose_name='余额')
    description = models.TextField(blank=True, verbose_name='描述')
    
    # 关联信息
    order_id = models.CharField(max_length=100, blank=True, verbose_name='关联订单ID')
    activity_id = models.CharField(max_length=100, blank=True, verbose_name='关联活动ID')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='过期时间')
    
    class Meta:
        db_table = 'member_points'
        verbose_name = '会员积分'
        verbose_name_plural = '会员积分'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['member', 'point_type']),
            models.Index(fields=['point_type', 'created_at']),
            models.Index(fields=['order_id']),
            models.Index(fields=['expires_at']),
        ]
    
    def __str__(self):
        return f"{self.member.user.username} - {self.points}积分 ({self.get_point_type_display()})"


class MemberDetail(models.Model):
    """会员详情模型"""
    
    member = models.OneToOneField(Member, on_delete=models.CASCADE, related_name='detail', verbose_name='会员')
    
    # 个人信息
    real_name = models.CharField(max_length=100, blank=True, verbose_name='真实姓名')
    id_card = models.CharField(max_length=20, blank=True, verbose_name='身份证号')
    phone = models.CharField(max_length=20, blank=True, verbose_name='手机号')
    email = models.EmailField(blank=True, verbose_name='邮箱')
    address = models.TextField(blank=True, verbose_name='地址')
    
    # 银行信息
    bank_name = models.CharField(max_length=100, blank=True, verbose_name='银行名称')
    bank_account = models.CharField(max_length=50, blank=True, verbose_name='银行账号')
    bank_holder = models.CharField(max_length=100, blank=True, verbose_name='开户人')
    
    # 偏好设置
    language = models.CharField(max_length=10, default='zh', verbose_name='语言偏好')
    timezone = models.CharField(max_length=50, default='Asia/Shanghai', verbose_name='时区')
    notification_settings = models.JSONField(default=dict, verbose_name='通知设置')
    
    # 安全设置
    two_factor_enabled = models.BooleanField(default=False, verbose_name='双因子认证')
    security_questions = models.JSONField(default=list, verbose_name='安全问题')
    login_ip_whitelist = models.JSONField(default=list, verbose_name='登录IP白名单')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'member_details'
        verbose_name = '会员详情'
        verbose_name_plural = '会员详情'
    
    def __str__(self):
        return f"{self.member.user.username} - 详情"


class MemberLog(models.Model):
    """会员日志模型"""
    
    LOG_TYPE_CHOICES = [
        ('login', '登录'),
        ('logout', '登出'),
        ('register', '注册'),
        ('profile_update', '资料更新'),
        ('password_change', '密码修改'),
        ('balance_change', '余额变动'),
        ('points_change', '积分变动'),
        ('bet', '投注'),
        ('withdraw', '提现'),
        ('deposit', '充值'),
        ('upgrade', '升级'),
        ('downgrade', '降级'),
        ('freeze', '冻结'),
        ('unfreeze', '解冻'),
        ('ban', '封禁'),
        ('unban', '解封'),
    ]
    
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='logs', verbose_name='会员')
    log_type = models.CharField(max_length=20, choices=LOG_TYPE_CHOICES, verbose_name='日志类型')
    description = models.TextField(verbose_name='描述')
    
    # 操作信息
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP地址')
    user_agent = models.TextField(blank=True, verbose_name='用户代理')
    device_info = models.JSONField(default=dict, verbose_name='设备信息')
    
    # 关联信息
    related_id = models.CharField(max_length=100, blank=True, verbose_name='关联ID')
    related_type = models.CharField(max_length=50, blank=True, verbose_name='关联类型')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        db_table = 'member_logs'
        verbose_name = '会员日志'
        verbose_name_plural = '会员日志'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['member', 'log_type']),
            models.Index(fields=['log_type', 'created_at']),
            models.Index(fields=['ip_address']),
            models.Index(fields=['related_id', 'related_type']),
        ]
    
    def __str__(self):
        return f"{self.member.user.username} - {self.get_log_type_display()} ({self.created_at.strftime('%Y-%m-%d %H:%M')})"


class MemberWithdraw(models.Model):
    """会员提现模型"""
    
    STATUS_CHOICES = [
        ('pending', '待审核'),
        ('approved', '已审核'),
        ('processing', '处理中'),
        ('completed', '已完成'),
        ('rejected', '已拒绝'),
        ('cancelled', '已取消'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('bank_card', '银行卡'),
        ('alipay', '支付宝'),
        ('wechat', '微信'),
        ('other', '其他'),
    ]
    
    # 基本信息
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='withdraws', verbose_name='会员')
    withdraw_id = models.CharField(max_length=50, unique=True, verbose_name='提现单号')
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='提现金额')
    fee = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='手续费')
    actual_amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='实际到账金额')
    
    # 支付信息
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, verbose_name='支付方式')
    bank_name = models.CharField(max_length=100, blank=True, verbose_name='银行名称')
    bank_account = models.CharField(max_length=50, blank=True, verbose_name='银行账号')
    bank_holder = models.CharField(max_length=100, blank=True, verbose_name='开户人')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    remark = models.TextField(blank=True, verbose_name='备注')
    reject_reason = models.TextField(blank=True, verbose_name='拒绝原因')
    
    # 审核信息
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_member_withdraws', verbose_name='审核人')
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name='审核时间')
    
    # 处理信息
    processor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_member_withdraws', verbose_name='处理人')
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='处理时间')
    transaction_id = models.CharField(max_length=100, blank=True, verbose_name='交易ID')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'member_withdraws'
        verbose_name = '会员提现'
        verbose_name_plural = '会员提现'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['member', 'status']),
            models.Index(fields=['withdraw_id']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['payment_method']),
        ]
    
    def __str__(self):
        return f"{self.member.user.username} - {self.withdraw_id} ({self.amount})"
    
    def save(self, *args, **kwargs):
        if not self.withdraw_id:
            self.withdraw_id = self.generate_withdraw_id()
        if not self.actual_amount:
            self.actual_amount = self.amount - self.fee
        super().save(*args, **kwargs)
    
    def generate_withdraw_id(self):
        """生成提现单号"""
        import random
        return f"W{timezone.now().strftime('%Y%m%d%H%M%S')}{random.randint(100, 999)}"
    
    def can_approve(self):
        return self.status == 'pending'
    
    def can_reject(self):
        return self.status == 'pending'
    
    def can_process(self):
        return self.status == 'approved'
