"""
店铺管理数据模型
"""

from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal


class Store(models.Model):
    """店铺模型"""
    
    STATUS_CHOICES = [
        ('active', '营业中'),
        ('inactive', '暂停营业'),
        ('closed', '已关闭'),
        ('pending', '待审核'),
    ]
    
    LEVEL_CHOICES = [
        ('bronze', '铜牌'),
        ('silver', '银牌'),
        ('gold', '金牌'),
        ('platinum', '白金'),
        ('diamond', '钻石'),
    ]
    
    # 基本信息
    store_code = models.CharField(max_length=50, unique=True, verbose_name='店铺编码')
    store_name = models.CharField(max_length=200, verbose_name='店铺名称')
    store_type = models.CharField(max_length=50, default='lottery', verbose_name='店铺类型')
    description = models.TextField(blank=True, verbose_name='店铺描述')
    
    # 联系信息
    contact_person = models.CharField(max_length=100, verbose_name='联系人')
    phone = models.CharField(max_length=20, verbose_name='联系电话')
    email = models.EmailField(blank=True, verbose_name='邮箱')
    address = models.TextField(verbose_name='店铺地址')
    province = models.CharField(max_length=50, verbose_name='省份')
    city = models.CharField(max_length=50, verbose_name='城市')
    district = models.CharField(max_length=50, verbose_name='区县')
    
    # 营业信息
    business_hours = models.CharField(max_length=100, default='09:00-21:00', verbose_name='营业时间')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='bronze', verbose_name='等级')
    
    # 财务信息
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('5.00'), verbose_name='佣金比例(%)')
    min_withdraw_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('100.00'), verbose_name='最小提现金额')
    max_withdraw_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('10000.00'), verbose_name='最大提现金额')
    
    # 统计信息
    total_sales = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总销售额')
    total_commission = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), verbose_name='总佣金')
    customer_count = models.PositiveIntegerField(default=0, verbose_name='客户数量')
    order_count = models.PositiveIntegerField(default=0, verbose_name='订单数量')
    
    # 系统信息
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='owned_stores', verbose_name='店主')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_stores', verbose_name='创建者')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    last_active_at = models.DateTimeField(null=True, blank=True, verbose_name='最后活跃时间')
    
    class Meta:
        db_table = 'stores'
        verbose_name = '店铺'
        verbose_name_plural = '店铺'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['store_code']),
            models.Index(fields=['status', 'level']),
            models.Index(fields=['province', 'city', 'district']),
            models.Index(fields=['owner', 'status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.store_name} ({self.store_code})"
    
    def is_active(self):
        return self.status == 'active'
    
    def can_withdraw(self, amount):
        return self.min_withdraw_amount <= amount <= self.max_withdraw_amount
    
    def calculate_commission(self, amount):
        return amount * (self.commission_rate / 100)


class StoreStaff(models.Model):
    """店铺员工模型"""
    
    ROLE_CHOICES = [
        ('manager', '店长'),
        ('staff', '店员'),
        ('cashier', '收银员'),
        ('sales', '销售员'),
    ]
    
    STATUS_CHOICES = [
        ('active', '在职'),
        ('inactive', '离职'),
        ('suspended', '停职'),
    ]
    
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='staff', verbose_name='店铺')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='store_staff', verbose_name='用户')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, verbose_name='角色')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    
    # 权限设置
    can_sell = models.BooleanField(default=True, verbose_name='可销售')
    can_withdraw = models.BooleanField(default=False, verbose_name='可提现')
    can_manage_staff = models.BooleanField(default=False, verbose_name='可管理员工')
    can_view_reports = models.BooleanField(default=False, verbose_name='可查看报表')
    
    # 薪资信息
    base_salary = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='基本工资')
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'), verbose_name='个人佣金比例(%)')
    
    # 时间信息
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='入职时间')
    left_at = models.DateTimeField(null=True, blank=True, verbose_name='离职时间')
    last_login_at = models.DateTimeField(null=True, blank=True, verbose_name='最后登录时间')
    
    class Meta:
        db_table = 'store_staff'
        verbose_name = '店铺员工'
        verbose_name_plural = '店铺员工'
        unique_together = ('store', 'user')
        ordering = ['-joined_at']
        indexes = [
            models.Index(fields=['store', 'status']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['role', 'status']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.store.store_name} ({self.get_role_display()})"
    
    def is_active(self):
        return self.status == 'active'


class StorePoints(models.Model):
    """店铺积分模型"""
    
    POINT_TYPE_CHOICES = [
        ('earn', '获得'),
        ('spend', '消费'),
        ('expire', '过期'),
        ('adjust', '调整'),
        ('refund', '退款'),
    ]
    
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='points', verbose_name='店铺')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='store_points', verbose_name='用户')
    point_type = models.CharField(max_length=20, choices=POINT_TYPE_CHOICES, verbose_name='积分类型')
    points = models.IntegerField(verbose_name='积分数量')
    balance = models.IntegerField(verbose_name='余额')
    description = models.TextField(blank=True, verbose_name='描述')
    
    # 关联信息
    order_id = models.CharField(max_length=100, blank=True, verbose_name='关联订单ID')
    staff = models.ForeignKey(StoreStaff, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='操作员工')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='过期时间')
    
    class Meta:
        db_table = 'store_points'
        verbose_name = '店铺积分'
        verbose_name_plural = '店铺积分'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['store', 'user']),
            models.Index(fields=['point_type', 'created_at']),
            models.Index(fields=['order_id']),
            models.Index(fields=['expires_at']),
        ]
    
    def __str__(self):
        return f"{self.store.store_name} - {self.user.username} ({self.points}积分)"


class StoreRedPacket(models.Model):
    """店铺红包模型"""
    
    PACKET_TYPE_CHOICES = [
        ('fixed', '固定金额'),
        ('random', '随机金额'),
        ('discount', '折扣红包'),
    ]
    
    STATUS_CHOICES = [
        ('active', '有效'),
        ('inactive', '无效'),
        ('expired', '已过期'),
        ('used_up', '已用完'),
    ]
    
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='red_packets', verbose_name='店铺')
    packet_name = models.CharField(max_length=200, verbose_name='红包名称')
    packet_type = models.CharField(max_length=20, choices=PACKET_TYPE_CHOICES, verbose_name='红包类型')
    description = models.TextField(blank=True, verbose_name='红包描述')
    
    # 金额设置
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='总金额')
    min_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.01'), verbose_name='最小金额')
    max_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='最大金额')
    used_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='已使用金额')
    
    # 使用条件
    min_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='最小订单金额')
    max_use_count = models.PositiveIntegerField(default=1, verbose_name='最大使用次数')
    used_count = models.PositiveIntegerField(default=0, verbose_name='已使用次数')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    is_public = models.BooleanField(default=True, verbose_name='是否公开')
    
    # 时间信息
    start_time = models.DateTimeField(verbose_name='开始时间')
    end_time = models.DateTimeField(verbose_name='结束时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'store_red_packets'
        verbose_name = '店铺红包'
        verbose_name_plural = '店铺红包'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['store', 'status']),
            models.Index(fields=['packet_type', 'status']),
            models.Index(fields=['start_time', 'end_time']),
            models.Index(fields=['is_public', 'status']),
        ]
    
    def __str__(self):
        return f"{self.store.store_name} - {self.packet_name}"
    
    def is_valid(self):
        now = timezone.now()
        return (self.status == 'active' and 
                self.start_time <= now <= self.end_time and
                self.used_count < self.max_use_count and
                self.used_amount < self.total_amount)
    
    def get_remaining_amount(self):
        return self.total_amount - self.used_amount


class StorePartnership(models.Model):
    """店铺合作管理模型"""
    
    PARTNER_TYPE_CHOICES = [
        ('supplier', '供应商'),
        ('distributor', '分销商'),
        ('agent', '代理商'),
        ('partner', '合作伙伴'),
    ]
    
    STATUS_CHOICES = [
        ('pending', '待审核'),
        ('active', '合作中'),
        ('suspended', '暂停'),
        ('terminated', '已终止'),
    ]
    
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='partnerships', verbose_name='店铺')
    partner_name = models.CharField(max_length=200, verbose_name='合作伙伴名称')
    partner_type = models.CharField(max_length=20, choices=PARTNER_TYPE_CHOICES, verbose_name='合作伙伴类型')
    contact_person = models.CharField(max_length=100, verbose_name='联系人')
    contact_phone = models.CharField(max_length=20, verbose_name='联系电话')
    contact_email = models.EmailField(blank=True, verbose_name='联系邮箱')
    
    # 合作信息
    cooperation_content = models.TextField(verbose_name='合作内容')
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'), verbose_name='佣金比例(%)')
    contract_start = models.DateField(verbose_name='合同开始日期')
    contract_end = models.DateField(verbose_name='合同结束日期')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    notes = models.TextField(blank=True, verbose_name='备注')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'store_partnerships'
        verbose_name = '店铺合作'
        verbose_name_plural = '店铺合作'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['store', 'status']),
            models.Index(fields=['partner_type', 'status']),
            models.Index(fields=['contract_start', 'contract_end']),
        ]
    
    def __str__(self):
        return f"{self.store.store_name} - {self.partner_name}"
    
    def is_active(self):
        now = timezone.now().date()
        return (self.status == 'active' and 
                self.contract_start <= now <= self.contract_end)


class StoreAnnouncement(models.Model):
    """店铺公告模型"""
    
    PRIORITY_CHOICES = [
        ('low', '低'),
        ('normal', '普通'),
        ('high', '高'),
        ('urgent', '紧急'),
    ]
    
    STATUS_CHOICES = [
        ('draft', '草稿'),
        ('published', '已发布'),
        ('expired', '已过期'),
        ('archived', '已归档'),
    ]
    
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='announcements', verbose_name='店铺')
    title = models.CharField(max_length=200, verbose_name='公告标题')
    content = models.TextField(verbose_name='公告内容')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='normal', verbose_name='优先级')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='状态')
    
    # 发布设置
    is_pinned = models.BooleanField(default=False, verbose_name='是否置顶')
    target_audience = models.CharField(max_length=100, default='all', verbose_name='目标受众')
    
    # 时间信息
    publish_time = models.DateTimeField(null=True, blank=True, verbose_name='发布时间')
    expire_time = models.DateTimeField(null=True, blank=True, verbose_name='过期时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'store_announcements'
        verbose_name = '店铺公告'
        verbose_name_plural = '店铺公告'
        ordering = ['-is_pinned', '-publish_time', '-created_at']
        indexes = [
            models.Index(fields=['store', 'status']),
            models.Index(fields=['priority', 'status']),
            models.Index(fields=['publish_time', 'expire_time']),
            models.Index(fields=['is_pinned', 'status']),
        ]
    
    def __str__(self):
        return f"{self.store.store_name} - {self.title}"
    
    def is_published(self):
        now = timezone.now()
        return (self.status == 'published' and 
                (self.publish_time is None or self.publish_time <= now) and
                (self.expire_time is None or now <= self.expire_time))


class StoreTransaction(models.Model):
    """店铺流水模型"""
    
    TRANSACTION_TYPE_CHOICES = [
        ('sale', '销售'),
        ('commission', '佣金'),
        ('withdraw', '提现'),
        ('refund', '退款'),
        ('adjustment', '调整'),
        ('bonus', '奖金'),
    ]
    
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ]
    
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='transactions', verbose_name='店铺')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES, verbose_name='交易类型')
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='交易金额')
    balance_before = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='交易前余额')
    balance_after = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='交易后余额')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 关联信息
    order_id = models.CharField(max_length=100, blank=True, verbose_name='关联订单ID')
    description = models.TextField(blank=True, verbose_name='交易描述')
    staff = models.ForeignKey(StoreStaff, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='操作员工')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    class Meta:
        db_table = 'store_transactions'
        verbose_name = '店铺流水'
        verbose_name_plural = '店铺流水'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['store', 'transaction_type']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['order_id']),
            models.Index(fields=['staff', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.store.store_name} - {self.get_transaction_type_display()} ({self.amount})"


class StoreGameplay(models.Model):
    """店铺玩法管理模型"""
    
    GAMEPLAY_TYPE_CHOICES = [
        ('lottery', '彩票'),
        ('sports', '体育'),
        ('casino', '娱乐场'),
        ('esports', '电竞'),
    ]
    
    STATUS_CHOICES = [
        ('active', '启用'),
        ('inactive', '禁用'),
        ('maintenance', '维护中'),
    ]
    
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='gameplays', verbose_name='店铺')
    gameplay_name = models.CharField(max_length=200, verbose_name='玩法名称')
    gameplay_type = models.CharField(max_length=20, choices=GAMEPLAY_TYPE_CHOICES, verbose_name='玩法类型')
    description = models.TextField(blank=True, verbose_name='玩法描述')
    
    # 配置信息
    min_bet_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1.00'), verbose_name='最小投注金额')
    max_bet_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('10000.00'), verbose_name='最大投注金额')
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'), verbose_name='佣金比例(%)')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    is_featured = models.BooleanField(default=False, verbose_name='是否推荐')
    sort_order = models.PositiveIntegerField(default=0, verbose_name='排序')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'store_gameplays'
        verbose_name = '店铺玩法'
        verbose_name_plural = '店铺玩法'
        ordering = ['sort_order', '-created_at']
        indexes = [
            models.Index(fields=['store', 'gameplay_type']),
            models.Index(fields=['status', 'is_featured']),
            models.Index(fields=['sort_order']),
        ]
    
    def __str__(self):
        return f"{self.store.store_name} - {self.gameplay_name}"
    
    def is_active(self):
        return self.status == 'active'


class StoreCollection(models.Model):
    """店铺收款管理模型"""
    
    PAYMENT_METHOD_CHOICES = [
        ('cash', '现金'),
        ('alipay', '支付宝'),
        ('wechat', '微信支付'),
        ('bank_card', '银行卡'),
        ('qr_code', '二维码'),
        ('pos', 'POS机'),
    ]
    
    STATUS_CHOICES = [
        ('pending', '待收款'),
        ('completed', '已收款'),
        ('failed', '收款失败'),
        ('refunded', '已退款'),
    ]
    
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='collections', verbose_name='店铺')
    order_id = models.CharField(max_length=100, verbose_name='订单ID')
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='store_collections', verbose_name='客户')
    
    # 收款信息
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='收款金额')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, verbose_name='支付方式')
    transaction_id = models.CharField(max_length=200, blank=True, verbose_name='交易ID')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 操作信息
    staff = models.ForeignKey(StoreStaff, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='收款员工')
    notes = models.TextField(blank=True, verbose_name='备注')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    class Meta:
        db_table = 'store_collections'
        verbose_name = '店铺收款'
        verbose_name_plural = '店铺收款'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['store', 'status']),
            models.Index(fields=['order_id']),
            models.Index(fields=['payment_method', 'status']),
            models.Index(fields=['staff', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.store.store_name} - {self.order_id} ({self.amount})"
