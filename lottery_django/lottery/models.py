from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()

class LotteryType(models.Model):
    """彩票类型"""
    CATEGORY_CHOICES = [
        ('number', '数字彩'),
        ('sport', '体育彩'),
        ('scratch', '刮刮乐'),
    ]

    name = models.CharField('彩票名称', max_length=50)
    code = models.CharField('彩票代码', max_length=20, unique=True)
    category = models.CharField('彩票分类', max_length=20, choices=CATEGORY_CHOICES)
    description = models.TextField('彩票描述', blank=True)
    rules = models.TextField('玩法规则', blank=True)
    price_per_bet = models.DecimalField('单注金额', max_digits=10, decimal_places=2)
    max_number = models.IntegerField('最大号码')
    required_numbers = models.IntegerField('需选号码数')
    has_extra_number = models.BooleanField('是否有特别号码', default=False)
    extra_max_number = models.IntegerField('特别号码最大值', null=True, blank=True)
    extra_required_numbers = models.IntegerField('特别号码需选数量', null=True, blank=True)
    draw_days = models.CharField('开奖日', max_length=50)  # 例如: "1,3,5" 表示周一、三、五开奖
    draw_time = models.TimeField('开奖时间')
    min_multiple = models.IntegerField('最小倍数', default=1)
    max_multiple = models.IntegerField('最大倍数', default=99)
    max_amount_per_bet = models.DecimalField('单注最高金额', max_digits=10, decimal_places=2)
    is_active = models.BooleanField('是否启用', default=True)
    is_hot = models.BooleanField('是否热门', default=False)
    is_recommended = models.BooleanField('是否推荐', default=False)
    sort_order = models.IntegerField('排序', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '彩票类型'
        verbose_name_plural = verbose_name
        ordering = ['sort_order', '-is_hot', '-is_recommended', 'created_at']

    def __str__(self):
        return self.name

class LotteryPeriod(models.Model):
    """彩票期号"""
    STATUS_CHOICES = [
        ('pending', '待开售'),
        ('on_sale', '销售中'),
        ('closed', '已截止'),
        ('drawing', '开奖中'),
        ('completed', '已开奖'),
        ('cancelled', '已取消'),
    ]

    lottery_type = models.ForeignKey(LotteryType, on_delete=models.CASCADE, verbose_name='彩票类型')
    period_number = models.CharField('期号', max_length=20)
    start_time = models.DateTimeField('开始时间')
    end_time = models.DateTimeField('截止时间')
    draw_time = models.DateTimeField('开奖时间')
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')
    total_sales = models.DecimalField('总销售额', max_digits=12, decimal_places=2, default=0)
    total_prize = models.DecimalField('总奖金', max_digits=12, decimal_places=2, default=0)
    draw_numbers = models.CharField('开奖号码', max_length=100, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '彩票期号'
        verbose_name_plural = verbose_name
        unique_together = ('lottery_type', 'period_number')
        ordering = ['-period_number']

    def __str__(self):
        return f"{self.lottery_type.name} - {self.period_number}"

    @property
    def is_active(self):
        now = timezone.now()
        return self.start_time <= now <= self.end_time and self.status == 'on_sale'

class Bet(models.Model):
    """投注记录"""
    STATUS_CHOICES = [
        ('pending', '待支付'),
        ('paid', '已支付'),
        ('cancelled', '已取消'),
        ('completed', '已开奖'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户', related_name='lottery_bets')
    lottery_type = models.ForeignKey(LotteryType, on_delete=models.CASCADE, verbose_name='彩票类型')
    period = models.ForeignKey(LotteryPeriod, on_delete=models.CASCADE, verbose_name='期号')
    numbers = models.CharField('投注号码', max_length=100)
    multiple = models.IntegerField('倍数', default=1)
    amount = models.DecimalField('投注金额', max_digits=10, decimal_places=2)
    prize_amount = models.DecimalField('中奖金额', max_digits=10, decimal_places=2, default=0)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')
    bet_time = models.DateTimeField('投注时间', auto_now_add=True)
    pay_time = models.DateTimeField('支付时间', null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '投注记录'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.lottery_type.name} - {self.period.period_number}"

class WinningRecord(models.Model):
    """中奖记录"""
    STATUS_CHOICES = [
        ('pending', '待派奖'),
        ('processing', '派奖中'),
        ('completed', '已派奖'),
        ('failed', '派奖失败'),
    ]

    bet = models.OneToOneField(Bet, on_delete=models.CASCADE, verbose_name='投注记录')
    prize_level = models.CharField('中奖等级', max_length=20)
    prize_amount = models.DecimalField('中奖金额', max_digits=10, decimal_places=2)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')
    process_time = models.DateTimeField('处理时间', null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '中奖记录'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.bet.user.username} - {self.bet.lottery_type.name} - {self.prize_level}"
