"""
体育数据模型
"""
from django.db import models
from django.contrib.postgres.fields import JSONField
from django.utils import timezone
from decimal import Decimal
from apps.cache.decorators import cache_match, cache_static
import json


class League(models.Model):
    """联赛模型"""
    league_id = models.CharField(max_length=50, unique=True, verbose_name='联赛ID')
    name = models.CharField(max_length=100, verbose_name='联赛名称')
    name_en = models.CharField(max_length=100, blank=True, verbose_name='英文名称')
    country = models.CharField(max_length=50, blank=True, verbose_name='国家')
    sport_type = models.CharField(
        max_length=20,
        choices=[('football', '足球'), ('basketball', '篮球')],
        verbose_name='运动类型'
    )
    logo = models.URLField(blank=True, verbose_name='联赛标志')
    status = models.CharField(
        max_length=20,
        choices=[('active', '进行中'), ('inactive', '已结束'), ('upcoming', '即将开始')],
        default='active',
        verbose_name='状态'
    )
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'sports_league'
        verbose_name = '联赛'
        verbose_name_plural = '联赛'
        ordering = ['sport_type', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.get_sport_type_display()})"


class Team(models.Model):
    """球队模型"""
    team_id = models.CharField(max_length=50, unique=True, verbose_name='球队ID')
    name = models.CharField(max_length=100, verbose_name='球队名称')
    name_en = models.CharField(max_length=100, blank=True, verbose_name='英文名称')
    short_name = models.CharField(max_length=20, blank=True, verbose_name='简称')
    country = models.CharField(max_length=50, blank=True, verbose_name='国家')
    sport_type = models.CharField(
        max_length=20,
        choices=[('football', '足球'), ('basketball', '篮球')],
        verbose_name='运动类型'
    )
    logo = models.URLField(blank=True, verbose_name='球队标志')
    founded_year = models.IntegerField(null=True, blank=True, verbose_name='成立年份')
    venue = models.CharField(max_length=100, blank=True, verbose_name='主场')
    status = models.CharField(
        max_length=20,
        choices=[('active', '活跃'), ('inactive', '非活跃')],
        default='active',
        verbose_name='状态'
    )
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'sports_team'
        verbose_name = '球队'
        verbose_name_plural = '球队'
        ordering = ['sport_type', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.get_sport_type_display()})"


class FootballMatch(models.Model):
    """足球比赛模型"""
    match_id = models.CharField(max_length=50, unique=True, verbose_name='比赛ID')
    league = models.ForeignKey(League, on_delete=models.CASCADE, verbose_name='联赛')
    home_team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='home_football_matches', verbose_name='主队')
    away_team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='away_football_matches', verbose_name='客队')
    
    # 比赛基本信息
    start_time = models.DateTimeField(verbose_name='开始时间')
    end_time = models.DateTimeField(null=True, blank=True, verbose_name='结束时间')
    status_id = models.IntegerField(default=0, verbose_name='状态ID')
    status = models.JSONField(default=dict, verbose_name='状态信息')
    
    # 比赛结果
    home_score = models.IntegerField(null=True, blank=True, verbose_name='主队得分')
    away_score = models.IntegerField(null=True, blank=True, verbose_name='客队得分')
    half_home_score = models.IntegerField(null=True, blank=True, verbose_name='主队半场得分')
    half_away_score = models.IntegerField(null=True, blank=True, verbose_name='客队半场得分')
    
    # 比赛详情
    referee = models.JSONField(default=dict, verbose_name='裁判信息')
    venue = models.JSONField(default=dict, verbose_name='场地信息')
    season = models.JSONField(default=dict, verbose_name='赛季信息')
    stage = models.JSONField(default=dict, verbose_name='阶段信息')
    round = models.JSONField(default=dict, verbose_name='轮次信息')
    group = models.JSONField(default=dict, verbose_name='分组信息')
    
    # 比赛状态
    is_live = models.BooleanField(default=False, verbose_name='是否直播')
    is_finished = models.BooleanField(default=False, verbose_name='是否结束')
    is_cancelled = models.BooleanField(default=False, verbose_name='是否取消')
    
    # 投注相关
    betting_status = models.CharField(
        max_length=20,
        choices=[('open', '开放投注'), ('closed', '关闭投注'), ('suspended', '暂停投注')],
        default='open',
        verbose_name='投注状态'
    )
    
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'sports_football_match'
        verbose_name = '足球比赛'
        verbose_name_plural = '足球比赛'
        ordering = ['-start_time']
        indexes = [
            models.Index(fields=['match_id']),
            models.Index(fields=['start_time']),
            models.Index(fields=['status_id']),
            models.Index(fields=['home_team', 'away_team']),
            models.Index(fields=['league']),
            models.Index(fields=['is_live']),
            models.Index(fields=['betting_status']),
        ]
    
    def __str__(self):
        return f"{self.home_team.name} vs {self.away_team.name} ({self.start_time.strftime('%Y-%m-%d %H:%M')})"
    
    @property
    def match_result(self):
        """获取比赛结果"""
        if not self.is_finished or self.home_score is None or self.away_score is None:
            return None
        
        if self.home_score > self.away_score:
            return 'home_win'
        elif self.home_score < self.away_score:
            return 'away_win'
        else:
            return 'draw'
    
    @property
    def is_upcoming(self):
        """是否即将开始"""
        return self.start_time > timezone.now() and not self.is_finished
    
    @property
    def is_in_progress(self):
        """是否进行中"""
        now = timezone.now()
        return self.start_time <= now <= (self.end_time or now) and not self.is_finished


class BasketballMatch(models.Model):
    """篮球比赛模型"""
    match_id = models.CharField(max_length=50, unique=True, verbose_name='比赛ID')
    league = models.ForeignKey(League, on_delete=models.CASCADE, verbose_name='联赛')
    home_team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='home_basketball_matches', verbose_name='主队')
    away_team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='away_basketball_matches', verbose_name='客队')
    
    # 比赛基本信息
    start_time = models.DateTimeField(verbose_name='开始时间')
    end_time = models.DateTimeField(null=True, blank=True, verbose_name='结束时间')
    status_id = models.IntegerField(default=0, verbose_name='状态ID')
    status = models.JSONField(default=dict, verbose_name='状态信息')
    
    # 比赛结果
    home_score = models.IntegerField(null=True, blank=True, verbose_name='主队得分')
    away_score = models.IntegerField(null=True, blank=True, verbose_name='客队得分')
    home_q1_score = models.IntegerField(null=True, blank=True, verbose_name='主队第一节得分')
    away_q1_score = models.IntegerField(null=True, blank=True, verbose_name='客队第一节得分')
    home_q2_score = models.IntegerField(null=True, blank=True, verbose_name='主队第二节得分')
    away_q2_score = models.IntegerField(null=True, blank=True, verbose_name='客队第二节得分')
    home_q3_score = models.IntegerField(null=True, blank=True, verbose_name='主队第三节得分')
    away_q3_score = models.IntegerField(null=True, blank=True, verbose_name='客队第三节得分')
    home_q4_score = models.IntegerField(null=True, blank=True, verbose_name='主队第四节得分')
    away_q4_score = models.IntegerField(null=True, blank=True, verbose_name='客队第四节得分')
    
    # 比赛详情
    referee = models.JSONField(default=dict, verbose_name='裁判信息')
    venue = models.JSONField(default=dict, verbose_name='场地信息')
    season = models.JSONField(default=dict, verbose_name='赛季信息')
    stage = models.JSONField(default=dict, verbose_name='阶段信息')
    round = models.JSONField(default=dict, verbose_name='轮次信息')
    group = models.JSONField(default=dict, verbose_name='分组信息')
    
    # 比赛状态
    is_live = models.BooleanField(default=False, verbose_name='是否直播')
    is_finished = models.BooleanField(default=False, verbose_name='是否结束')
    is_cancelled = models.BooleanField(default=False, verbose_name='是否取消')
    
    # 投注相关
    betting_status = models.CharField(
        max_length=20,
        choices=[('open', '开放投注'), ('closed', '关闭投注'), ('suspended', '暂停投注')],
        default='open',
        verbose_name='投注状态'
    )
    
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'sports_basketball_match'
        verbose_name = '篮球比赛'
        verbose_name_plural = '篮球比赛'
        ordering = ['-start_time']
        indexes = [
            models.Index(fields=['match_id']),
            models.Index(fields=['start_time']),
            models.Index(fields=['status_id']),
            models.Index(fields=['home_team', 'away_team']),
            models.Index(fields=['league']),
            models.Index(fields=['is_live']),
            models.Index(fields=['betting_status']),
        ]
    
    def __str__(self):
        return f"{self.home_team.name} vs {self.away_team.name} ({self.start_time.strftime('%Y-%m-%d %H:%M')})"
    
    @property
    def match_result(self):
        """获取比赛结果"""
        if not self.is_finished or self.home_score is None or self.away_score is None:
            return None
        
        if self.home_score > self.away_score:
            return 'home_win'
        elif self.home_score < self.away_score:
            return 'away_win'
        else:
            return 'draw'
    
    @property
    def is_upcoming(self):
        """是否即将开始"""
        return self.start_time > timezone.now() and not self.is_finished
    
    @property
    def is_in_progress(self):
        """是否进行中"""
        now = timezone.now()
        return self.start_time <= now <= (self.end_time or now) and not self.is_finished


class Bookmaker(models.Model):
    """博彩公司模型"""
    bookmaker_id = models.CharField(max_length=50, unique=True, verbose_name='博彩公司ID')
    name = models.CharField(max_length=100, verbose_name='公司名称')
    name_en = models.CharField(max_length=100, blank=True, verbose_name='英文名称')
    logo = models.URLField(blank=True, verbose_name='公司标志')
    website = models.URLField(blank=True, verbose_name='官网')
    status = models.CharField(
        max_length=20,
        choices=[('active', '活跃'), ('inactive', '非活跃')],
        default='active',
        verbose_name='状态'
    )
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'sports_bookmaker'
        verbose_name = '博彩公司'
        verbose_name_plural = '博彩公司'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Market(models.Model):
    """投注市场模型"""
    market_id = models.CharField(max_length=50, unique=True, verbose_name='市场ID')
    name = models.CharField(max_length=100, verbose_name='市场名称')
    name_en = models.CharField(max_length=100, blank=True, verbose_name='英文名称')
    sport_type = models.CharField(
        max_length=20,
        choices=[('football', '足球'), ('basketball', '篮球')],
        verbose_name='运动类型'
    )
    market_type = models.CharField(
        max_length=50,
        choices=[
            ('1x2', '胜平负'),
            ('handicap', '让球'),
            ('over_under', '大小球'),
            ('both_teams_score', '双方都进球'),
            ('correct_score', '正确比分'),
            ('total_goals', '总进球数'),
            ('first_goal', '首球'),
            ('last_goal', '末球'),
            ('half_time', '半场'),
            ('full_time', '全场'),
        ],
        verbose_name='市场类型'
    )
    description = models.TextField(blank=True, verbose_name='描述')
    status = models.CharField(
        max_length=20,
        choices=[('active', '活跃'), ('inactive', '非活跃')],
        default='active',
        verbose_name='状态'
    )
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'sports_market'
        verbose_name = '投注市场'
        verbose_name_plural = '投注市场'
        ordering = ['sport_type', 'market_type', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.get_sport_type_display()})"


class FootballMatchOdds(models.Model):
    """足球比赛赔率模型"""
    match = models.ForeignKey(FootballMatch, on_delete=models.CASCADE, related_name='odds', verbose_name='比赛')
    bookmaker = models.ForeignKey(Bookmaker, on_delete=models.CASCADE, verbose_name='博彩公司')
    market = models.ForeignKey(Market, on_delete=models.CASCADE, verbose_name='投注市场')
    
    # 赔率信息
    odds = models.JSONField(default=dict, verbose_name='赔率信息')
    
    # 赔率状态
    status = models.CharField(
        max_length=20,
        choices=[('active', '活跃'), ('inactive', '非活跃'), ('suspended', '暂停')],
        default='active',
        verbose_name='状态'
    )
    
    # 更新时间
    odds_update_time = models.DateTimeField(auto_now=True, verbose_name='赔率更新时间')
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        db_table = 'sports_football_match_odds'
        verbose_name = '足球比赛赔率'
        verbose_name_plural = '足球比赛赔率'
        unique_together = ['match', 'bookmaker', 'market']
        ordering = ['-odds_update_time']
        indexes = [
            models.Index(fields=['match']),
            models.Index(fields=['bookmaker']),
            models.Index(fields=['market']),
            models.Index(fields=['status']),
            models.Index(fields=['odds_update_time']),
        ]
    
    def __str__(self):
        return f"{self.match} - {self.bookmaker.name} - {self.market.name}"
    
    def get_odds_value(self, selection):
        """获取指定选择的赔率值"""
        if isinstance(self.odds, dict):
            return self.odds.get(selection)
        return None


class BasketballMatchOdds(models.Model):
    """篮球比赛赔率模型"""
    match = models.ForeignKey(BasketballMatch, on_delete=models.CASCADE, related_name='odds', verbose_name='比赛')
    bookmaker = models.ForeignKey(Bookmaker, on_delete=models.CASCADE, verbose_name='博彩公司')
    market = models.ForeignKey(Market, on_delete=models.CASCADE, verbose_name='投注市场')
    
    # 赔率信息
    odds = models.JSONField(default=dict, verbose_name='赔率信息')
    
    # 赔率状态
    status = models.CharField(
        max_length=20,
        choices=[('active', '活跃'), ('inactive', '非活跃'), ('suspended', '暂停')],
        default='active',
        verbose_name='状态'
    )
    
    # 更新时间
    odds_update_time = models.DateTimeField(auto_now=True, verbose_name='赔率更新时间')
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        db_table = 'sports_basketball_match_odds'
        verbose_name = '篮球比赛赔率'
        verbose_name_plural = '篮球比赛赔率'
        unique_together = ['match', 'bookmaker', 'market']
        ordering = ['-odds_update_time']
        indexes = [
            models.Index(fields=['match']),
            models.Index(fields=['bookmaker']),
            models.Index(fields=['market']),
            models.Index(fields=['status']),
            models.Index(fields=['odds_update_time']),
        ]
    
    def __str__(self):
        return f"{self.match} - {self.bookmaker.name} - {self.market.name}"
    
    def get_odds_value(self, selection):
        """获取指定选择的赔率值"""
        if isinstance(self.odds, dict):
            return self.odds.get(selection)
        return None


class MatchStatistics(models.Model):
    """比赛统计模型"""
    match_type = models.CharField(
        max_length=20,
        choices=[('football', '足球'), ('basketball', '篮球')],
        verbose_name='比赛类型'
    )
    match_id = models.CharField(max_length=50, verbose_name='比赛ID')
    
    # 统计数据
    statistics = models.JSONField(default=dict, verbose_name='统计数据')
    
    # 统计类型
    stat_type = models.CharField(
        max_length=50,
        choices=[
            ('live', '实时统计'),
            ('pre_match', '赛前统计'),
            ('post_match', '赛后统计'),
            ('team_form', '球队状态'),
            ('head_to_head', '历史交锋'),
        ],
        verbose_name='统计类型'
    )
    
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    update_time = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'sports_match_statistics'
        verbose_name = '比赛统计'
        verbose_name_plural = '比赛统计'
        unique_together = ['match_type', 'match_id', 'stat_type']
        ordering = ['-update_time']
        indexes = [
            models.Index(fields=['match_type', 'match_id']),
            models.Index(fields=['stat_type']),
            models.Index(fields=['update_time']),
        ]
    
    def __str__(self):
        return f"{self.get_match_type_display()} - {self.match_id} - {self.get_stat_type_display()}"
