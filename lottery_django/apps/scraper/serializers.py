from rest_framework import serializers
from .models import (
    LotteryMatch, OddsRecord, ScrapingLog, OddsAnalysis, LotteryResult,
    FootballLotteryMatch, FootballOddsRecord, FootballLotteryResult, Rx9Selection
)


class LotteryMatchSerializer(serializers.ModelSerializer):
    """彩票比赛序列化器"""
    
    # 计算字段
    match_duration = serializers.SerializerMethodField()
    current_odds = serializers.SerializerMethodField()
    odds_count = serializers.SerializerMethodField()
    
    class Meta:
        model = LotteryMatch
        fields = [
            'id', 'match_id', 'league_name', 'home_team', 'away_team',
            'match_time', 'match_date', 'status', 'home_score', 'away_score',
            'created_at', 'updated_at', 'match_duration', 'current_odds', 'odds_count'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_match_duration(self, obj):
        """计算比赛持续时间"""
        if obj.status == 'live' and obj.match_time:
            from django.utils import timezone
            duration = timezone.now() - obj.match_time
            return int(duration.total_seconds() // 60)  # 返回分钟数
        return None
    
    def get_current_odds(self, obj):
        """获取当前赔率"""
        latest_odds = obj.odds_records.order_by('-recorded_at').first()
        if latest_odds:
            return {
                'win': latest_odds.odds_value if latest_odds.bet_type == 'win' else None,
                'draw': latest_odds.odds_value if latest_odds.bet_type == 'draw' else None,
                'lose': latest_odds.odds_value if latest_odds.bet_type == 'lose' else None,
            }
        return None
    
    def get_odds_count(self, obj):
        """获取赔率记录数量"""
        return obj.odds_records.count()


class OddsRecordSerializer(serializers.ModelSerializer):
    """赔率记录序列化器"""
    
    # 关联字段
    match_info = serializers.SerializerMethodField()
    bet_type_display = serializers.CharField(source='get_bet_type_display', read_only=True)
    
    class Meta:
        model = OddsRecord
        fields = [
            'id', 'match', 'bet_type', 'bet_type_display', 'odds_value',
            'source', 'recorded_at', 'match_info'
        ]
        read_only_fields = ['id', 'recorded_at']
    
    def get_match_info(self, obj):
        """获取比赛信息"""
        return {
            'match_id': obj.match.match_id,
            'home_team': obj.match.home_team,
            'away_team': obj.match.away_team,
            'match_time': obj.match.match_time,
            'league_name': obj.match.league_name,
        }


class ScrapingLogSerializer(serializers.ModelSerializer):
    """爬取日志序列化器"""
    
    # 计算字段
    duration_display = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = ScrapingLog
        fields = [
            'id', 'source_url', 'status', 'status_display',
            'matches_found', 'odds_records_created', 'error_message',
            'started_at', 'completed_at', 'duration_display'
        ]
        read_only_fields = ['id', 'started_at', 'completed_at']
    
    def get_duration_display(self, obj):
        """格式化持续时间"""
        if obj.duration:
            total_seconds = int(obj.duration.total_seconds())
            minutes = total_seconds // 60
            seconds = total_seconds % 60
            return f"{minutes}分{seconds}秒"
        return None


class OddsAnalysisSerializer(serializers.ModelSerializer):
    """赔率分析序列化器"""
    
    # 关联字段
    match_info = serializers.SerializerMethodField()
    
    class Meta:
        model = OddsAnalysis
        fields = [
            'id', 'match', 'avg_win_odds', 'avg_draw_odds', 'avg_lose_odds',
            'win_odds_change', 'draw_odds_change', 'lose_odds_change',
            'analysis_time', 'match_info'
        ]
        read_only_fields = ['id', 'analysis_time']
    
    def get_match_info(self, obj):
        """获取比赛信息"""
        return {
            'match_id': obj.match.match_id,
            'home_team': obj.match.home_team,
            'away_team': obj.match.away_team,
            'match_time': obj.match.match_time,
            'league_name': obj.match.league_name,
        }


class ScrapingControlSerializer(serializers.Serializer):
    """爬虫控制序列化器"""
    
    scraper_type = serializers.ChoiceField(
        choices=[('real', '真实爬虫'), ('mock', '模拟爬虫')],
        default='real',
        help_text='爬虫类型'
    )
    match_id = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='指定比赛ID（可选）'
    )


class OddsStatisticsSerializer(serializers.Serializer):
    """赔率统计序列化器"""
    
    total_records = serializers.IntegerField(help_text='总记录数')
    avg_win_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='平均胜赔率')
    avg_draw_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='平均平赔率')
    avg_lose_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='平均负赔率')


class ScrapingStatusSerializer(serializers.Serializer):
    """爬虫状态序列化器"""
    
    last_scraping = serializers.DateTimeField(help_text='最后爬取时间')
    status = serializers.CharField(help_text='爬取状态')
    matches_found = serializers.IntegerField(help_text='发现比赛数')
    odds_created = serializers.IntegerField(help_text='创建赔率记录数')
    duration = serializers.FloatField(help_text='爬取耗时（秒）')


class MatchOddsHistorySerializer(serializers.Serializer):
    """比赛赔率历史序列化器"""
    
    recorded_at = serializers.DateTimeField(help_text='记录时间')
    win_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='胜赔率')
    draw_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='平赔率')
    lose_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='负赔率')
    source = serializers.CharField(help_text='数据来源')


class LeagueStatisticsSerializer(serializers.Serializer):
    """联赛统计序列化器"""
    
    league_name = serializers.CharField(help_text='联赛名称')
    match_count = serializers.IntegerField(help_text='比赛数量')
    avg_win_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='平均胜赔率')
    avg_draw_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='平均平赔率')
    avg_lose_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='平均负赔率')


class LotteryResultSerializer(serializers.ModelSerializer):
    """彩票开奖结果序列化器"""
    
    # 计算字段
    draw_date_display = serializers.SerializerMethodField()
    prize_info = serializers.SerializerMethodField()
    
    class Meta:
        model = LotteryResult
        fields = [
            'id', 'lottery_type', 'draw_number', 'draw_date', 'draw_date_display',
            'result_numbers', 'first_prize_amount', 'first_prize_count',
            'second_prize_amount', 'second_prize_count', 'third_prize_amount', 
            'third_prize_count', 'total_sales', 'prize_pool', 'source', 
            'status', 'created_at', 'updated_at', 'prize_info'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_draw_date_display(self, obj):
        """格式化开奖日期"""
        return obj.draw_date.strftime('%Y年%m月%d日')
    
    def get_prize_info(self, obj):
        """获取奖金信息摘要"""
        return {
            'first_prize': {
                'amount': str(obj.first_prize_amount) if obj.first_prize_amount else None,
                'count': obj.first_prize_count
            },
            'second_prize': {
                'amount': str(obj.second_prize_amount) if obj.second_prize_amount else None,
                'count': obj.second_prize_count
            },
            'third_prize': {
                'amount': str(obj.third_prize_amount) if obj.third_prize_amount else None,
                'count': obj.third_prize_count
            },
            'total_sales': str(obj.total_sales) if obj.total_sales else None,
            'prize_pool': str(obj.prize_pool) if obj.prize_pool else None
        }


class Lottery500ScrapingSerializer(serializers.Serializer):
    """500.com彩票爬取序列化器"""
    
    lottery_type = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='指定彩票类型（可选），如：ssq, dlt, fc3d等'
    )
    limit = serializers.IntegerField(
        default=100,
        min_value=1,
        max_value=1000,
        help_text='爬取数据条数限制'
    )


class LotteryTypeSerializer(serializers.Serializer):
    """彩票类型序列化器"""
    
    type = serializers.CharField(help_text='彩票类型代码')
    name = serializers.CharField(help_text='彩票名称')
    url = serializers.URLField(help_text='数据源URL')


class LotteryStatisticsSerializer(serializers.Serializer):
    """彩票统计序列化器"""
    
    total_records = serializers.IntegerField(help_text='总记录数')
    lottery_types_count = serializers.IntegerField(help_text='彩票类型数量')
    latest_update = serializers.DateTimeField(help_text='最新更新时间')
    by_lottery_type = serializers.DictField(help_text='按彩票类型统计')


# ==================== 足彩相关序列化器 ====================

class FootballLotteryMatchSerializer(serializers.ModelSerializer):
    """足彩比赛序列化器"""
    
    # 计算字段
    match_duration = serializers.SerializerMethodField()
    current_odds = serializers.SerializerMethodField()
    odds_count = serializers.SerializerMethodField()
    sfc_status_display = serializers.CharField(source='get_sfc_status_display', read_only=True)
    
    class Meta:
        model = FootballLotteryMatch
        fields = [
            'id', 'expect_period', 'match_number', 'league_name', 'home_team', 'away_team',
            'match_time', 'match_date', 'status', 'home_score', 'away_score',
            'is_rx9_selected', 'sfc_status', 'sfc_status_display', 'sfc_result',
            'created_at', 'updated_at', 'match_duration', 'current_odds', 'odds_count'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_match_duration(self, obj):
        """计算比赛持续时间"""
        if obj.status == 'live' and obj.match_time:
            from django.utils import timezone
            duration = timezone.now() - obj.match_time
            return int(duration.total_seconds() // 60)  # 返回分钟数
        return None
    
    def get_current_odds(self, obj):
        """获取当前赔率"""
        latest_odds = obj.football_odds_records.order_by('-recorded_at').first()
        if latest_odds:
            return {
                'win': latest_odds.odds_value if latest_odds.football_bet_type == 'win' else None,
                'draw': latest_odds.odds_value if latest_odds.football_bet_type == 'draw' else None,
                'lose': latest_odds.odds_value if latest_odds.football_bet_type == 'lose' else None,
            }
        return None
    
    def get_odds_count(self, obj):
        """获取赔率记录数量"""
        return obj.football_odds_records.count()


class FootballOddsRecordSerializer(serializers.ModelSerializer):
    """足彩赔率记录序列化器"""
    
    # 关联字段
    match_info = serializers.SerializerMethodField()
    football_bet_type_display = serializers.CharField(source='get_football_bet_type_display', read_only=True)
    
    class Meta:
        model = FootballOddsRecord
        fields = [
            'id', 'football_match', 'expect_period', 'match_number', 
            'football_bet_type', 'football_bet_type_display', 'odds_value',
            'odds_change', 'source', 'recorded_at', 'match_info'
        ]
        read_only_fields = ['id', 'recorded_at']
    
    def get_match_info(self, obj):
        """获取比赛信息"""
        return {
            'expect_period': obj.expect_period,
            'match_number': obj.match_number,
            'home_team': obj.football_match.home_team,
            'away_team': obj.football_match.away_team,
            'match_time': obj.football_match.match_time,
            'league_name': obj.football_match.league_name,
        }


class FootballLotteryResultSerializer(serializers.ModelSerializer):
    """足彩开奖结果序列化器"""
    
    # 计算字段
    draw_date_display = serializers.SerializerMethodField()
    lottery_type_display = serializers.CharField(source='get_lottery_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    prize_info = serializers.SerializerMethodField()
    
    class Meta:
        model = FootballLotteryResult
        fields = [
            'id', 'expect_period', 'lottery_type', 'lottery_type_display',
            'draw_date', 'draw_date_display', 'draw_time', 'match_results',
            'first_prize_amount', 'first_prize_count', 'second_prize_amount', 
            'second_prize_count', 'sales_amount', 'pool_amount', 'status', 
            'status_display', 'source', 'raw_data', 'created_at', 'updated_at', 'prize_info'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_draw_date_display(self, obj):
        """格式化开奖日期"""
        return obj.draw_date.strftime('%Y年%m月%d日')
    
    def get_prize_info(self, obj):
        """获取奖金信息摘要"""
        return {
            'first_prize': {
                'amount': str(obj.first_prize_amount) if obj.first_prize_amount else None,
                'count': obj.first_prize_count
            },
            'second_prize': {
                'amount': str(obj.second_prize_amount) if obj.second_prize_amount else None,
                'count': obj.second_prize_count
            },
            'sales_amount': str(obj.sales_amount) if obj.sales_amount else None,
            'pool_amount': str(obj.pool_amount) if obj.pool_amount else None
        }


class Rx9SelectionSerializer(serializers.ModelSerializer):
    """任选九选中场次序列化器"""
    
    # 关联字段
    match_info = serializers.SerializerMethodField()
    
    class Meta:
        model = Rx9Selection
        fields = [
            'id', 'football_match', 'is_selected', 'selection_time', 'notes', 'match_info'
        ]
        read_only_fields = ['id', 'selection_time']
    
    def get_match_info(self, obj):
        """获取比赛信息"""
        return {
            'expect_period': obj.football_match.expect_period,
            'match_number': obj.football_match.match_number,
            'home_team': obj.football_match.home_team,
            'away_team': obj.football_match.away_team,
            'match_time': obj.football_match.match_time,
            'league_name': obj.football_match.league_name,
        }


class FootballScrapingControlSerializer(serializers.Serializer):
    """足彩爬虫控制序列化器"""
    
    lottery_type = serializers.ChoiceField(
        choices=[('sfc', '胜负彩'), ('rx9', '任选九')],
        help_text='足彩类型'
    )
    expect_period = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='期号（可选），如果不指定则爬取当前期'
    )


class FootballStatisticsSerializer(serializers.Serializer):
    """足彩统计序列化器"""
    
    total_matches = serializers.IntegerField(help_text='总比赛数')
    total_odds_records = serializers.IntegerField(help_text='总赔率记录数')
    total_results = serializers.IntegerField(help_text='总开奖结果数')
    total_rx9_selections = serializers.IntegerField(help_text='总任选九选中数')
    latest_period = serializers.CharField(help_text='最新期号')
    latest_update = serializers.DateTimeField(help_text='最新更新时间')


class FootballMatchOddsHistorySerializer(serializers.Serializer):
    """足彩比赛赔率历史序列化器"""
    
    recorded_at = serializers.DateTimeField(help_text='记录时间')
    win_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='胜赔率')
    draw_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='平赔率')
    lose_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='负赔率')
    source = serializers.CharField(help_text='数据来源')


class FootballPeriodStatisticsSerializer(serializers.Serializer):
    """足彩期号统计序列化器"""
    
    expect_period = serializers.CharField(help_text='期号')
    match_count = serializers.IntegerField(help_text='比赛数量')
    rx9_selected_count = serializers.IntegerField(help_text='任选九选中数量')
    avg_win_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='平均胜赔率')
    avg_draw_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='平均平赔率')
    avg_lose_odds = serializers.DecimalField(max_digits=8, decimal_places=3, help_text='平均负赔率')
