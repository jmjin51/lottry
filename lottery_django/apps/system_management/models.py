"""
系统管理相关模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from decimal import Decimal
import uuid

User = get_user_model()


class PaymentChannel(models.Model):
    """收款渠道配置模型"""
    
    CHANNEL_TYPE_CHOICES = [
        ('alipay', '支付宝'),
        ('wechat', '微信支付'),
        ('bank', '银行卡'),
        ('usdt', 'USDT'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('active', '启用'),
        ('inactive', '禁用'),
        ('maintenance', '维护中'),
    ]
    
    channel_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='渠道ID')
    channel_name = models.CharField(max_length=100, verbose_name='渠道名称')
    channel_type = models.CharField(max_length=20, choices=CHANNEL_TYPE_CHOICES, verbose_name='渠道类型')
    channel_code = models.CharField(max_length=50, unique=True, verbose_name='渠道代码')
    
    # 配置信息
    config_data = models.JSONField(default=dict, verbose_name='配置数据')
    api_url = models.URLField(blank=True, verbose_name='API地址')
    callback_url = models.URLField(blank=True, verbose_name='回调地址')
    
    # 费率设置
    fee_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0000'), verbose_name='费率')
    min_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1.00'), verbose_name='最小金额')
    max_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('10000.00'), verbose_name='最大金额')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    is_default = models.BooleanField(default=False, verbose_name='是否默认')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='创建人')
    
    # 备注信息
    description = models.TextField(blank=True, verbose_name='描述')
    remark = models.TextField(blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'system_payment_channel'
        verbose_name = '收款渠道配置'
        verbose_name_plural = '收款渠道配置'
        ordering = ['sort_order', 'channel_name']
        indexes = [
            models.Index(fields=['channel_type', 'status']),
            models.Index(fields=['status', 'is_default']),
        ]
    
    def __str__(self):
        return f"{self.channel_name} ({self.channel_type})"


class SystemGameplay(models.Model):
    """系统玩法配置模型"""
    
    GAMEPLAY_TYPE_CHOICES = [
        ('lottery', '彩票'),
        ('sports', '体育'),
        ('casino', '真人'),
        ('slot', '老虎机'),
        ('fishing', '捕鱼'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('active', '启用'),
        ('inactive', '禁用'),
        ('maintenance', '维护中'),
    ]
    
    gameplay_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='玩法ID')
    gameplay_name = models.CharField(max_length=100, verbose_name='玩法名称')
    gameplay_type = models.CharField(max_length=20, choices=GAMEPLAY_TYPE_CHOICES, verbose_name='玩法类型')
    gameplay_code = models.CharField(max_length=50, unique=True, verbose_name='玩法代码')
    
    # 配置信息
    config_data = models.JSONField(default=dict, verbose_name='配置数据')
    rules_data = models.JSONField(default=dict, verbose_name='规则数据')
    odds_data = models.JSONField(default=dict, verbose_name='赔率数据')
    
    # 限制设置
    min_bet_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1.00'), verbose_name='最小投注金额')
    max_bet_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('10000.00'), verbose_name='最大投注金额')
    max_odds = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('100.00'), verbose_name='最大赔率')
    min_odds = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('1.01'), verbose_name='最小赔率')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    is_hot = models.BooleanField(default=False, verbose_name='是否热门')
    is_recommended = models.BooleanField(default=False, verbose_name='是否推荐')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='创建人')
    
    # 备注信息
    description = models.TextField(blank=True, verbose_name='描述')
    remark = models.TextField(blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'system_gameplay'
        verbose_name = '系统玩法配置'
        verbose_name_plural = '系统玩法配置'
        ordering = ['sort_order', 'gameplay_name']
        indexes = [
            models.Index(fields=['gameplay_type', 'status']),
            models.Index(fields=['status', 'is_hot']),
        ]
    
    def __str__(self):
        return f"{self.gameplay_name} ({self.gameplay_type})"


class ComplaintFeedback(models.Model):
    """投诉反馈模型"""
    
    TYPE_CHOICES = [
        ('complaint', '投诉'),
        ('feedback', '反馈'),
        ('suggestion', '建议'),
        ('bug_report', 'Bug报告'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('resolved', '已解决'),
        ('closed', '已关闭'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
        ('urgent', '紧急'),
    ]
    
    feedback_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='反馈ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    feedback_type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name='反馈类型')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium', verbose_name='优先级')
    
    # 反馈内容
    title = models.CharField(max_length=200, verbose_name='标题')
    content = models.TextField(verbose_name='内容')
    attachments = models.JSONField(default=list, blank=True, verbose_name='附件')
    
    # 处理信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, 
                                   related_name='assigned_feedbacks', verbose_name='处理人')
    reply_content = models.TextField(blank=True, verbose_name='回复内容')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    
    # 联系信息
    contact_method = models.CharField(max_length=50, blank=True, verbose_name='联系方式')
    contact_info = models.CharField(max_length=200, blank=True, verbose_name='联系信息')
    
    class Meta:
        db_table = 'system_complaint_feedback'
        verbose_name = '投诉反馈'
        verbose_name_plural = '投诉反馈'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['feedback_type', 'status']),
            models.Index(fields=['priority', 'status']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"


class DomainConfig(models.Model):
    """域名配置模型"""
    
    DOMAIN_TYPE_CHOICES = [
        ('main', '主域名'),
        ('api', 'API域名'),
        ('admin', '管理域名'),
        ('static', '静态资源域名'),
        ('cdn', 'CDN域名'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('active', '启用'),
        ('inactive', '禁用'),
        ('maintenance', '维护中'),
    ]
    
    domain_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='域名ID')
    domain_name = models.CharField(max_length=200, unique=True, verbose_name='域名')
    domain_type = models.CharField(max_length=20, choices=DOMAIN_TYPE_CHOICES, verbose_name='域名类型')
    
    # 配置信息
    config_data = models.JSONField(default=dict, verbose_name='配置数据')
    ssl_enabled = models.BooleanField(default=True, verbose_name='启用SSL')
    ssl_cert = models.TextField(blank=True, verbose_name='SSL证书')
    ssl_key = models.TextField(blank=True, verbose_name='SSL私钥')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    is_default = models.BooleanField(default=False, verbose_name='是否默认')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='创建人')
    
    # 备注信息
    description = models.TextField(blank=True, verbose_name='描述')
    remark = models.TextField(blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'system_domain_config'
        verbose_name = '域名配置'
        verbose_name_plural = '域名配置'
        ordering = ['sort_order', 'domain_name']
        indexes = [
            models.Index(fields=['domain_type', 'status']),
            models.Index(fields=['status', 'is_default']),
        ]
    
    def __str__(self):
        return f"{self.domain_name} ({self.domain_type})"


class LayoutManagement(models.Model):
    """布局管理模型"""
    
    LAYOUT_TYPE_CHOICES = [
        ('homepage', '首页'),
        ('lottery', '彩票页面'),
        ('sports', '体育页面'),
        ('casino', '真人页面'),
        ('user', '用户中心'),
        ('admin', '管理后台'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('active', '启用'),
        ('inactive', '禁用'),
        ('draft', '草稿'),
    ]
    
    layout_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='布局ID')
    layout_name = models.CharField(max_length=100, verbose_name='布局名称')
    layout_type = models.CharField(max_length=20, choices=LAYOUT_TYPE_CHOICES, verbose_name='布局类型')
    layout_code = models.CharField(max_length=50, unique=True, verbose_name='布局代码')
    
    # 布局配置
    layout_data = models.JSONField(default=dict, verbose_name='布局数据')
    css_data = models.TextField(blank=True, verbose_name='CSS样式')
    js_data = models.TextField(blank=True, verbose_name='JavaScript代码')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    is_default = models.BooleanField(default=False, verbose_name='是否默认')
    is_mobile = models.BooleanField(default=False, verbose_name='是否移动端')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='创建人')
    
    # 备注信息
    description = models.TextField(blank=True, verbose_name='描述')
    remark = models.TextField(blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'system_layout_management'
        verbose_name = '布局管理'
        verbose_name_plural = '布局管理'
        ordering = ['sort_order', 'layout_name']
        indexes = [
            models.Index(fields=['layout_type', 'status']),
            models.Index(fields=['status', 'is_default']),
        ]
    
    def __str__(self):
        return f"{self.layout_name} ({self.layout_type})"


class StorePaymentManagement(models.Model):
    """店铺收款管理模型"""
    
    CHANNEL_TYPE_CHOICES = [
        ('alipay', '支付宝'),
        ('wechat', '微信支付'),
        ('bank', '银行卡'),
        ('usdt', 'USDT'),
        ('offline', '线下支付'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('pending', '待审核'),
        ('approved', '审核通过'),
        ('rejected', '审核拒绝'),
        ('closed', '关闭'),
        ('maintenance', '维护中'),
    ]
    
    payment_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='收款ID')
    channel_id = models.IntegerField(verbose_name='渠道ID')
    channel_name = models.CharField(max_length=100, verbose_name='渠道名称')
    channel_type = models.CharField(max_length=20, choices=CHANNEL_TYPE_CHOICES, verbose_name='渠道类型')
    store_id = models.IntegerField(verbose_name='店铺ID')
    
    # 收款信息
    account_name = models.CharField(max_length=100, verbose_name='收款人姓名')
    account_number = models.CharField(max_length=100, verbose_name='收款账号')
    phone_number = models.CharField(max_length=20, blank=True, verbose_name='手机号')
    bank_name = models.CharField(max_length=100, blank=True, verbose_name='银行名称')
    bank_branch = models.CharField(max_length=200, blank=True, verbose_name='开户支行')
    
    # 配置信息
    config_data = models.JSONField(default=dict, verbose_name='配置数据')
    qr_code_image = models.ImageField(upload_to='payment_qrcodes/', blank=True, null=True, verbose_name='二维码图片')
    qr_code_url = models.URLField(blank=True, verbose_name='二维码地址')
    api_key = models.CharField(max_length=200, blank=True, verbose_name='API密钥')
    secret_key = models.CharField(max_length=200, blank=True, verbose_name='密钥')
    
    # 费率设置
    fee_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0000'), verbose_name='费率')
    min_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1.00'), verbose_name='最小金额')
    max_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('10000.00'), verbose_name='最大金额')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    is_default = models.BooleanField(default=False, verbose_name='是否默认')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    
    # 审核信息
    review_notes = models.TextField(blank=True, verbose_name='审核备注')
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, 
                                   related_name='reviewed_payments', verbose_name='审核人')
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name='审核时间')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, 
                                  related_name='created_payments', verbose_name='创建人')
    
    # 备注信息
    description = models.TextField(blank=True, verbose_name='描述')
    remark = models.TextField(blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'system_store_payment_management'
        verbose_name = '店铺收款管理'
        verbose_name_plural = '店铺收款管理'
        ordering = ['sort_order', 'channel_name']
        indexes = [
            models.Index(fields=['store_id', 'status']),
            models.Index(fields=['channel_type', 'status']),
            models.Index(fields=['status', 'is_active']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.channel_name} - {self.store_id} ({self.get_status_display()})"


class PaymentChannelConfig(models.Model):
    """支付渠道配置模型"""
    
    CHANNEL_TYPE_CHOICES = [
        ('alipay', '支付宝'),
        ('wechat', '微信支付'),
        ('bank', '银行卡'),
        ('usdt', 'USDT'),
        ('offline', '线下支付'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('active', '启用'),
        ('inactive', '禁用'),
        ('maintenance', '维护中'),
    ]
    
    config_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='配置ID')
    channel_id = models.IntegerField(unique=True, verbose_name='渠道ID')
    channel_name = models.CharField(max_length=100, verbose_name='渠道名称')
    channel_type = models.CharField(max_length=20, choices=CHANNEL_TYPE_CHOICES, verbose_name='渠道类型')
    channel_code = models.CharField(max_length=50, unique=True, verbose_name='渠道代码')
    
    # 配置信息
    config_data = models.JSONField(default=dict, verbose_name='配置数据')
    api_url = models.URLField(blank=True, verbose_name='API地址')
    callback_url = models.URLField(blank=True, verbose_name='回调地址')
    notify_url = models.URLField(blank=True, verbose_name='通知地址')
    
    # 认证信息
    app_id = models.CharField(max_length=100, blank=True, verbose_name='应用ID')
    app_secret = models.CharField(max_length=200, blank=True, verbose_name='应用密钥')
    merchant_id = models.CharField(max_length=100, blank=True, verbose_name='商户ID')
    private_key = models.TextField(blank=True, verbose_name='私钥')
    public_key = models.TextField(blank=True, verbose_name='公钥')
    
    # 费率设置
    fee_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.0000'), verbose_name='费率')
    min_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1.00'), verbose_name='最小金额')
    max_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('10000.00'), verbose_name='最大金额')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    is_default = models.BooleanField(default=False, verbose_name='是否默认')
    is_test_mode = models.BooleanField(default=False, verbose_name='是否测试模式')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='创建人')
    
    # 备注信息
    description = models.TextField(blank=True, verbose_name='描述')
    remark = models.TextField(blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'system_payment_channel_config'
        verbose_name = '支付渠道配置'
        verbose_name_plural = '支付渠道配置'
        ordering = ['sort_order', 'channel_name']
        indexes = [
            models.Index(fields=['channel_type', 'status']),
            models.Index(fields=['status', 'is_default']),
            models.Index(fields=['is_test_mode']),
        ]
    
    def __str__(self):
        return f"{self.channel_name} ({self.channel_type})"


class PaymentTransaction(models.Model):
    """支付交易记录模型"""
    
    TRANSACTION_TYPE_CHOICES = [
        ('recharge', '充值'),
        ('withdraw', '提现'),
        ('bet', '投注'),
        ('refund', '退款'),
        ('commission', '佣金'),
        ('bonus', '奖金'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('success', '成功'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
        ('timeout', '超时'),
    ]
    
    transaction_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='交易ID')
    order_id = models.CharField(max_length=100, unique=True, verbose_name='订单ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    payment_channel = models.ForeignKey(StorePaymentManagement, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='支付渠道')
    
    # 交易信息
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES, verbose_name='交易类型')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='交易金额')
    fee_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='手续费')
    actual_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='实际金额')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    external_order_id = models.CharField(max_length=100, blank=True, verbose_name='外部订单ID')
    external_transaction_id = models.CharField(max_length=100, blank=True, verbose_name='外部交易ID')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    # 备注信息
    description = models.TextField(blank=True, verbose_name='描述')
    remark = models.TextField(blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'system_payment_transaction'
        verbose_name = '支付交易记录'
        verbose_name_plural = '支付交易记录'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['transaction_type', 'status']),
            models.Index(fields=['payment_channel', 'status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['order_id']),
        ]
    
    def __str__(self):
        return f"{self.order_id} - {self.user.username} ({self.get_status_display()})"


class LotteryTypeManagement(models.Model):
    """彩票种类管理模型"""
    
    LOTTERY_CATEGORY_CHOICES = [
        ('welfare', '福利彩票'),
        ('sports', '体育彩票'),
        ('instant', '即开彩票'),
        ('video', '视频彩票'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('active', '启用'),
        ('inactive', '禁用'),
        ('maintenance', '维护中'),
    ]
    
    lottery_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='彩票ID')
    title = models.CharField(max_length=100, verbose_name='彩票名称')
    lottery_code = models.CharField(max_length=50, unique=True, verbose_name='彩票代码')
    category = models.CharField(max_length=20, choices=LOTTERY_CATEGORY_CHOICES, verbose_name='彩票类别')
    store_id = models.CharField(max_length=50, verbose_name='店铺ID')
    
    # 投注设置
    min_bet_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1.00'), verbose_name='最小投注金额')
    max_bet_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('10000.00'), verbose_name='最大投注金额')
    advance_time = models.IntegerField(default=30, verbose_name='下单提前时间(分钟)')
    
    # 功能开关
    allow_cooperation_transfer = models.BooleanField(default=False, verbose_name='允许合作转单')
    cooperation_mode_enabled = models.BooleanField(default=False, verbose_name='合作模式开关')
    allow_complex_gameplay = models.BooleanField(default=False, verbose_name='允许复杂玩法')
    allow_repetition = models.BooleanField(default=False, verbose_name='允许重复')
    bonus_optimization_enabled = models.BooleanField(default=False, verbose_name='奖金优化开关')
    order_issuance_enabled = models.BooleanField(default=False, verbose_name='发单开关')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    is_hot = models.BooleanField(default=False, verbose_name='是否热门')
    is_recommended = models.BooleanField(default=False, verbose_name='是否推荐')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    
    # 配置信息
    config_data = models.JSONField(default=dict, verbose_name='配置数据')
    rules_data = models.JSONField(default=dict, verbose_name='规则数据')
    odds_data = models.JSONField(default=dict, verbose_name='赔率数据')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='修改时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='创建人')
    
    # 备注信息
    description = models.TextField(blank=True, verbose_name='描述')
    remark = models.TextField(blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'system_lottery_type_management'
        verbose_name = '彩票种类管理'
        verbose_name_plural = '彩票种类管理'
        ordering = ['sort_order', 'title']
        indexes = [
            models.Index(fields=['category', 'status']),
            models.Index(fields=['status', 'is_hot']),
            models.Index(fields=['store_id', 'status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.get_category_display()})"