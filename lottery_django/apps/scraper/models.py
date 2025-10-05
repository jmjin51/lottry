from django.db import models
from django.utils import timezone
from decimal import Decimal


class LotteryMatch(models.Model):
    """彩票比赛信息"""
    
    MATCH_STATUS_CHOICES = [
        ('upcoming', '即将开始'),
        ('live', '进行中'),
        ('finished', '已结束'),
        ('cancelled', '已取消'),
    ]
    
    # 基本信息
    match_id = models.CharField(max_length=50, unique=True, verbose_name='比赛ID')
    league_name = models.CharField(max_length=100, verbose_name='联赛名称')
    home_team = models.CharField(max_length=100, verbose_name='主队')
    away_team = models.CharField(max_length=100, verbose_name='客队')
    
    # 比赛时间
    match_time = models.DateTimeField(verbose_name='比赛时间')
    match_date = models.DateField(verbose_name='比赛日期')
    
    # 比赛状态
    status = models.CharField(max_length=20, choices=MATCH_STATUS_CHOICES, default='upcoming', verbose_name='比赛状态')
    
    # 比分信息（比赛结束后）
    home_score = models.IntegerField(null=True, blank=True, verbose_name='主队得分')
    away_score = models.IntegerField(null=True, blank=True, verbose_name='客队得分')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'scraper_lottery_match'
        verbose_name = '彩票比赛'
        verbose_name_plural = '彩票比赛'
        ordering = ['match_time']
        indexes = [
            models.Index(fields=['match_date']),
            models.Index(fields=['status']),
            models.Index(fields=['league_name']),
        ]
    
    def __str__(self):
        return f"{self.home_team} vs {self.away_team} ({self.match_time.strftime('%Y-%m-%d %H:%M')})"


class OddsRecord(models.Model):
    """赔率记录"""
    
    BET_TYPE_CHOICES = [
        ('win', '胜'),
        ('draw', '平'),
        ('lose', '负'),
    ]
    
    # 关联比赛
    match = models.ForeignKey(LotteryMatch, on_delete=models.CASCADE, related_name='odds_records', verbose_name='比赛')
    
    # 赔率信息
    bet_type = models.CharField(max_length=10, choices=BET_TYPE_CHOICES, verbose_name='投注类型')
    odds_value = models.DecimalField(max_digits=8, decimal_places=3, verbose_name='赔率值')
    
    # 数据来源
    source = models.CharField(max_length=50, default='sporttery', verbose_name='数据来源')
    
    # 时间戳
    recorded_at = models.DateTimeField(auto_now_add=True, verbose_name='记录时间')
    
    class Meta:
        db_table = 'scraper_odds_record'
        verbose_name = '赔率记录'
        verbose_name_plural = '赔率记录'
        ordering = ['-recorded_at']
        indexes = [
            models.Index(fields=['match', 'bet_type']),
            models.Index(fields=['recorded_at']),
            models.Index(fields=['source']),
        ]
        unique_together = ['match', 'bet_type', 'recorded_at']
    
    def __str__(self):
        return f"{self.match} - {self.get_bet_type_display()}: {self.odds_value}"


class ScrapingLog(models.Model):
    """爬取日志模型"""
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('running', '运行中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ]
    
    # 基本信息
    target_type = models.CharField(max_length=50, verbose_name='目标类型')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 统计信息
    matches_found = models.IntegerField(default=0, verbose_name='发现比赛数')
    odds_records_created = models.IntegerField(default=0, verbose_name='创建赔率记录数')
    results_found = models.IntegerField(default=0, verbose_name='发现结果数')
    
    # 时间信息
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    
    # 错误信息
    error_message = models.TextField(null=True, blank=True, verbose_name='错误信息')
    
    # 元数据
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'scraper_scraping_log_new'
        verbose_name = '爬取日志'
        verbose_name_plural = '爬取日志'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['target_type']),
            models.Index(fields=['status'], name='scraping_log_status_idx'),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.target_type} - {self.status} - {self.created_at}"
    
    @property
    def duration(self):
        """计算爬取持续时间"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


class LotteryResult(models.Model):
    """彩票开奖结果模型"""
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('verified', '已验证'),
        ('error', '错误'),
    ]
    
    # 基本信息
    lottery_type = models.CharField(max_length=50, verbose_name='彩票类型')
    draw_number = models.CharField(max_length=20, verbose_name='期号')
    draw_date = models.DateField(verbose_name='开奖日期')
    result_numbers = models.CharField(max_length=100, verbose_name='开奖号码')
    
    # 奖金信息
    first_prize_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name='一等奖金额')
    first_prize_count = models.IntegerField(null=True, blank=True, verbose_name='一等奖注数')
    
    # 七乐彩特有字段
    sum_value = models.IntegerField(null=True, blank=True, verbose_name='和值')
    sales_amount = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True, verbose_name='销量')
    pool_amount = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True, verbose_name='奖池金额')
    
    # 数据来源
    raw_data = models.JSONField(null=True, blank=True, verbose_name='原始数据')
    source = models.CharField(max_length=50, default='500.com', verbose_name='数据来源')
    
    # 状态
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'scraper_lottery_result'
        verbose_name = '彩票开奖结果'
        verbose_name_plural = '彩票开奖结果'
        unique_together = ('lottery_type', 'draw_number')
        ordering = ['-draw_date']
        indexes = [
            models.Index(fields=['lottery_type']),
            models.Index(fields=['draw_date']),
            models.Index(fields=['status'], name='lottery_result_status_idx'),
        ]
    
    def __str__(self):
        return f"{self.lottery_type} - {self.draw_number} - {self.draw_date}"
    
    @property
    def duration(self):
        """计算爬取持续时间"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


class OddsAnalysis(models.Model):
    """赔率分析"""
    
    # 关联比赛
    match = models.ForeignKey(LotteryMatch, on_delete=models.CASCADE, related_name='odds_analysis', verbose_name='比赛')
    
    # 分析数据
    avg_win_odds = models.DecimalField(max_digits=8, decimal_places=3, verbose_name='平均胜赔率')
    avg_draw_odds = models.DecimalField(max_digits=8, decimal_places=3, verbose_name='平均平赔率')
    avg_lose_odds = models.DecimalField(max_digits=8, decimal_places=3, verbose_name='平均负赔率')
    
    # 赔率变化
    win_odds_change = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True, verbose_name='胜赔率变化')
    draw_odds_change = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True, verbose_name='平赔率变化')
    lose_odds_change = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True, verbose_name='负赔率变化')
    
    # 分析时间
    analysis_time = models.DateTimeField(auto_now_add=True, verbose_name='分析时间')
    
    class Meta:
        db_table = 'scraper_odds_analysis'
        verbose_name = '赔率分析'
        verbose_name_plural = '赔率分析'
        ordering = ['-analysis_time']
        indexes = [
            models.Index(fields=['match', 'analysis_time']),
        ]
    
    def __str__(self):
        return f"{self.match} - 赔率分析 ({self.analysis_time.strftime('%Y-%m-%d %H:%M')})"


class FootballLotteryMatch(LotteryMatch):
    """足彩比赛信息"""
    
    # 足彩特有字段
    expect_period = models.CharField(max_length=20, verbose_name='期号')
    match_number = models.IntegerField(verbose_name='比赛序号')
    is_rx9_selected = models.BooleanField(default=False, verbose_name='任选九选中')
    deadline_time = models.DateTimeField(null=True, blank=True, verbose_name='售彩截止时间')
    
    # 足彩特有状态
    SFC_STATUS_CHOICES = [
        ('pending', '待开奖'),
        ('cancelled', '取消'),
        ('postponed', '延期'),
        ('finished', '已结束'),
    ]
    sfc_status = models.CharField(max_length=20, choices=SFC_STATUS_CHOICES, default='pending', verbose_name='足彩状态')
    
    # 足彩结果
    sfc_result = models.CharField(max_length=10, null=True, blank=True, verbose_name='足彩结果', help_text='3-胜, 1-平, 0-负')
    
    class Meta:
        db_table = 'scraper_football_lottery_match'
        verbose_name = '足彩比赛'
        verbose_name_plural = '足彩比赛'
        ordering = ['expect_period', 'match_number']
        indexes = [
            models.Index(fields=['expect_period']),
            models.Index(fields=['match_number']),
            models.Index(fields=['is_rx9_selected']),
            models.Index(fields=['sfc_status']),
        ]
        unique_together = ['expect_period', 'match_number']
    
    def __str__(self):
        return f"第{self.expect_period}期 第{self.match_number}场: {self.home_team} vs {self.away_team}"


class FootballOddsRecord(OddsRecord):
    """足彩赔率记录"""
    
    # 足彩特有字段
    expect_period = models.CharField(max_length=20, verbose_name='期号')
    match_number = models.IntegerField(verbose_name='比赛序号')
    
    # 足彩赔率类型
    FOOTBALL_BET_TYPE_CHOICES = [
        ('win', '胜'),
        ('draw', '平'),
        ('lose', '负'),
        ('win_draw', '胜平'),
        ('win_lose', '胜负'),
        ('draw_lose', '平负'),
    ]
    football_bet_type = models.CharField(max_length=20, choices=FOOTBALL_BET_TYPE_CHOICES, verbose_name='足彩投注类型')
    
    # 赔率变化
    odds_change = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True, verbose_name='赔率变化')
    
    class Meta:
        db_table = 'scraper_football_odds_record'
        verbose_name = '足彩赔率记录'
        verbose_name_plural = '足彩赔率记录'
        ordering = ['-recorded_at']
        indexes = [
            models.Index(fields=['expect_period', 'match_number']),
            models.Index(fields=['football_bet_type']),
        ]
        unique_together = ['expect_period', 'match_number', 'football_bet_type']
    
    def __str__(self):
        return f"第{self.expect_period}期 第{self.match_number}场 - {self.get_football_bet_type_display()}: {self.odds_value}"


class FootballLotteryResult(models.Model):
    """足彩开奖结果"""
    
    STATUS_CHOICES = [
        ('pending', '待开奖'),
        ('announced', '已开奖'),
        ('cancelled', '取消'),
    ]
    
    # 基本信息
    expect_period = models.CharField(max_length=20, verbose_name='期号')
    lottery_type = models.CharField(max_length=20, choices=[
        ('sfc', '胜负彩'),
        ('rx9', '任选九'),
    ], verbose_name='彩票类型')
    
    # 开奖信息
    draw_date = models.DateField(verbose_name='开奖日期')
    draw_time = models.DateTimeField(verbose_name='开奖时间')
    
    # 比赛结果
    match_results = models.JSONField(verbose_name='比赛结果', help_text='存储每场比赛的结果')
    
    # 奖金信息
    first_prize_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name='一等奖金额')
    first_prize_count = models.IntegerField(null=True, blank=True, verbose_name='一等奖注数')
    second_prize_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name='二等奖金额')
    second_prize_count = models.IntegerField(null=True, blank=True, verbose_name='二等奖注数')
    
    # 销量信息
    sales_amount = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True, verbose_name='销量')
    pool_amount = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True, verbose_name='奖池金额')
    
    # 状态
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    
    # 数据来源
    source = models.CharField(max_length=50, default='500.com', verbose_name='数据来源')
    raw_data = models.JSONField(null=True, blank=True, verbose_name='原始数据')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'scraper_football_lottery_result'
        verbose_name = '足彩开奖结果'
        verbose_name_plural = '足彩开奖结果'
        unique_together = ['expect_period', 'lottery_type']
        ordering = ['-expect_period']
        indexes = [
            models.Index(fields=['expect_period']),
            models.Index(fields=['lottery_type']),
            models.Index(fields=['draw_date']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.get_lottery_type_display()} 第{self.expect_period}期 - {self.draw_date}"


class Rx9Selection(models.Model):
    """任选九选中场次"""
    
    # 关联足彩比赛
    football_match = models.ForeignKey(FootballLotteryMatch, on_delete=models.CASCADE, related_name='rx9_selections', verbose_name='足彩比赛')
    
    # 选中信息
    is_selected = models.BooleanField(default=True, verbose_name='是否选中')
    selection_time = models.DateTimeField(auto_now_add=True, verbose_name='选中时间')
    
    # 备注
    notes = models.TextField(null=True, blank=True, verbose_name='备注')
    
    class Meta:
        db_table = 'scraper_rx9_selection'
        verbose_name = '任选九选中场次'
        verbose_name_plural = '任选九选中场次'
        unique_together = ['football_match']
        ordering = ['football_match__expect_period', 'football_match__match_number']
        indexes = [
            models.Index(fields=['is_selected']),
            models.Index(fields=['selection_time']),
        ]
    
    def __str__(self):
        return f"任选九选中: {self.football_match}"


class JqcMatch(models.Model):
    """进球彩比赛信息"""
    expect_period = models.CharField(max_length=20, verbose_name='期号')
    match_number = models.IntegerField(verbose_name='比赛序号')
    league_name = models.CharField(max_length=100, verbose_name='联赛名称')
    home_team = models.CharField(max_length=100, verbose_name='主队')
    away_team = models.CharField(max_length=100, verbose_name='客队')
    match_time = models.DateTimeField(verbose_name='比赛时间')
    match_date = models.DateField(verbose_name='比赛日期')
    
    # 进球彩特有字段
    home_goals = models.IntegerField(null=True, blank=True, verbose_name='主队进球数')
    away_goals = models.IntegerField(null=True, blank=True, verbose_name='客队进球数')
    home_goal_result = models.CharField(max_length=10, null=True, blank=True, verbose_name='主队进球结果', help_text='0,1,2,3+')
    away_goal_result = models.CharField(max_length=10, null=True, blank=True, verbose_name='客队进球结果', help_text='0,1,2,3+')
    
    # 比赛状态
    status = models.CharField(max_length=20, choices=LotteryMatch.MATCH_STATUS_CHOICES, default='upcoming', verbose_name='比赛状态')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'scraper_jqc_match'
        verbose_name = '进球彩比赛'
        verbose_name_plural = '进球彩比赛'
        unique_together = ['expect_period', 'match_number']
        ordering = ['expect_period', 'match_number']
        indexes = [
            models.Index(fields=['expect_period']),
            models.Index(fields=['match_number']),
            models.Index(fields=['league_name']),
            models.Index(fields=['match_date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"第{self.expect_period}期 第{self.match_number}场: {self.home_team} vs {self.away_team}"


class JqcResult(models.Model):
    """进球彩开奖结果"""
    STATUS_CHOICES = [
        ('pending', '待开奖'),
        ('announced', '已开奖'),
        ('cancelled', '取消'),
    ]
    
    expect_period = models.CharField(max_length=20, verbose_name='期号')
    draw_date = models.DateField(verbose_name='开奖日期')
    draw_time = models.DateTimeField(verbose_name='开奖时间')
    
    # 开奖信息
    sales_amount = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True, verbose_name='销量')
    first_prize_count = models.IntegerField(null=True, blank=True, verbose_name='一等奖注数')
    first_prize_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name='一等奖金额')
    second_prize_count = models.IntegerField(null=True, blank=True, verbose_name='二等奖注数')
    second_prize_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name='二等奖金额')
    
    # 比赛结果
    match_results = models.JSONField(verbose_name='比赛结果', help_text='存储每场比赛的进球结果')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    source = models.CharField(max_length=50, default='500.com', verbose_name='数据来源')
    raw_data = models.JSONField(null=True, blank=True, verbose_name='原始数据')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'scraper_jqc_result'
        verbose_name = '进球彩开奖结果'
        verbose_name_plural = '进球彩开奖结果'
        unique_together = ['expect_period']
        ordering = ['-expect_period']
        indexes = [
            models.Index(fields=['expect_period']),
            models.Index(fields=['draw_date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"进球彩 第{self.expect_period}期 - {self.draw_date}"


class BqcMatch(models.Model):
    """半全场比赛信息"""
    expect_period = models.CharField(max_length=20, verbose_name='期号')
    match_number = models.IntegerField(verbose_name='比赛序号')
    league_name = models.CharField(max_length=100, verbose_name='联赛名称')
    home_team = models.CharField(max_length=100, verbose_name='主队')
    away_team = models.CharField(max_length=100, verbose_name='客队')
    match_time = models.DateTimeField(verbose_name='比赛时间')
    match_date = models.DateField(verbose_name='比赛日期')
    
    # 半全场特有字段
    half_result = models.CharField(max_length=10, null=True, blank=True, verbose_name='半场结果', help_text='3=胜,1=平,0=负')
    full_result = models.CharField(max_length=10, null=True, blank=True, verbose_name='全场结果', help_text='3=胜,1=平,0=负')
    bqc_result = models.CharField(max_length=10, null=True, blank=True, verbose_name='半全场结果', help_text='如:33,31,30,13,11,10,03,01,00')
    
    # 比赛状态
    status = models.CharField(max_length=20, choices=LotteryMatch.MATCH_STATUS_CHOICES, default='upcoming', verbose_name='比赛状态')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'scraper_bqc_match'
        verbose_name = '半全场比赛'
        verbose_name_plural = '半全场比赛'
        unique_together = ['expect_period', 'match_number']
        ordering = ['expect_period', 'match_number']
        indexes = [
            models.Index(fields=['expect_period']),
            models.Index(fields=['match_number']),
            models.Index(fields=['league_name']),
            models.Index(fields=['match_date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"第{self.expect_period}期 第{self.match_number}场: {self.home_team} vs {self.away_team}"


class BqcResult(models.Model):
    """半全场开奖结果"""
    STATUS_CHOICES = [
        ('pending', '待开奖'),
        ('announced', '已开奖'),
        ('cancelled', '取消'),
    ]
    
    expect_period = models.CharField(max_length=20, verbose_name='期号')
    draw_date = models.DateField(verbose_name='开奖日期')
    draw_time = models.DateTimeField(verbose_name='开奖时间')
    
    # 开奖信息
    sales_amount = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True, verbose_name='销量')
    first_prize_count = models.IntegerField(null=True, blank=True, verbose_name='一等奖注数')
    first_prize_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name='一等奖金额')
    second_prize_count = models.IntegerField(null=True, blank=True, verbose_name='二等奖注数')
    second_prize_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name='二等奖金额')
    
    # 比赛结果
    match_results = models.JSONField(verbose_name='比赛结果', help_text='存储每场比赛的半全场结果')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    source = models.CharField(max_length=50, default='500.com', verbose_name='数据来源')
    raw_data = models.JSONField(null=True, blank=True, verbose_name='原始数据')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'scraper_bqc_result'
        verbose_name = '半全场开奖结果'
        verbose_name_plural = '半全场开奖结果'
        unique_together = ['expect_period']
        ordering = ['-expect_period']
        indexes = [
            models.Index(fields=['expect_period']),
            models.Index(fields=['draw_date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"半全场 第{self.expect_period}期 - {self.draw_date}"


class JczqMatch(models.Model):
    """竞彩足球比赛信息"""
    match_number = models.CharField(max_length=20, verbose_name='比赛编号')
    league_name = models.CharField(max_length=100, verbose_name='联赛名称')
    home_team = models.CharField(max_length=100, verbose_name='主队')
    away_team = models.CharField(max_length=100, verbose_name='客队')
    match_time = models.DateTimeField(verbose_name='比赛时间')
    match_date = models.DateField(verbose_name='比赛日期')
    
    # 竞彩足球特有字段
    handicap = models.CharField(max_length=20, null=True, blank=True, verbose_name='让球数')
    home_score = models.IntegerField(null=True, blank=True, verbose_name='主队得分')
    away_score = models.IntegerField(null=True, blank=True, verbose_name='客队得分')
    result = models.CharField(max_length=10, null=True, blank=True, verbose_name='比赛结果', help_text='3=胜,1=平,0=负')
    
    # 基本赔率信息（胜平负）
    win_odds = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name='胜赔率')
    draw_odds = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name='平赔率')
    lose_odds = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name='负赔率')
    
    # 让球赔率信息
    handicap_win_odds = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name='让球胜赔率')
    handicap_draw_odds = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name='让球平赔率')
    handicap_lose_odds = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name='让球负赔率')
    
    # 半全场赔率（JSON格式存储）
    half_full_odds = models.JSONField(null=True, blank=True, verbose_name='半全场赔率', help_text='存储半全场9种组合的赔率')
    
    # 比分赔率（JSON格式存储）
    score_odds = models.JSONField(null=True, blank=True, verbose_name='比分赔率', help_text='存储各种比分的赔率')
    
    # 进球数赔率（JSON格式存储）
    total_goals_odds = models.JSONField(null=True, blank=True, verbose_name='进球数赔率', help_text='存储总进球数的赔率')
    
    # 比赛状态
    status = models.CharField(max_length=20, choices=LotteryMatch.MATCH_STATUS_CHOICES, default='upcoming', verbose_name='比赛状态')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'scraper_jczq_match'
        verbose_name = '竞彩足球比赛'
        verbose_name_plural = '竞彩足球比赛'
        unique_together = ['match_number', 'match_date']
        ordering = ['match_date', 'match_number']
        indexes = [
            models.Index(fields=['match_number']),
            models.Index(fields=['league_name']),
            models.Index(fields=['match_date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.match_number}: {self.home_team} vs {self.away_team}"


class JclqMatch(models.Model):
    """竞彩篮球比赛信息"""
    match_number = models.CharField(max_length=20, verbose_name='比赛编号')
    league_name = models.CharField(max_length=100, verbose_name='联赛名称')
    home_team = models.CharField(max_length=100, verbose_name='主队')
    away_team = models.CharField(max_length=100, verbose_name='客队')
    match_time = models.DateTimeField(verbose_name='比赛时间')
    match_date = models.DateField(verbose_name='比赛日期')
    
    # 竞彩篮球特有字段
    handicap = models.CharField(max_length=20, null=True, blank=True, verbose_name='让分数')
    total_score = models.CharField(max_length=20, null=True, blank=True, verbose_name='预设总分')
    home_score = models.IntegerField(null=True, blank=True, verbose_name='主队得分')
    away_score = models.IntegerField(null=True, blank=True, verbose_name='客队得分')
    result = models.CharField(max_length=10, null=True, blank=True, verbose_name='比赛结果', help_text='3=胜,0=负')
    
    # 赔率信息
    win_odds = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name='胜赔率')
    lose_odds = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name='负赔率')
    big_odds = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name='大分赔率')
    small_odds = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name='小分赔率')
    
    # 比赛状态
    status = models.CharField(max_length=20, choices=LotteryMatch.MATCH_STATUS_CHOICES, default='upcoming', verbose_name='比赛状态')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'scraper_jclq_match'
        verbose_name = '竞彩篮球比赛'
        verbose_name_plural = '竞彩篮球比赛'
        unique_together = ['match_number', 'match_date']
        ordering = ['match_date', 'match_number']
        indexes = [
            models.Index(fields=['match_number']),
            models.Index(fields=['league_name']),
            models.Index(fields=['match_date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.match_number}: {self.home_team} vs {self.away_team}"