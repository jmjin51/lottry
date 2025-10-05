from django.contrib import admin
from .models import LotteryMatch, OddsRecord, ScrapingLog, OddsAnalysis, LotteryResult


@admin.register(LotteryMatch)
class LotteryMatchAdmin(admin.ModelAdmin):
    """彩票比赛管理"""
    list_display = [
        'match_id', 'league_name', 'home_team', 'away_team', 
        'match_time', 'status', 'home_score', 'away_score', 'created_at'
    ]
    list_filter = ['status', 'league_name', 'match_date', 'created_at']
    search_fields = ['home_team', 'away_team', 'league_name', 'match_id']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-match_time']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('match_id', 'league_name', 'home_team', 'away_team')
        }),
        ('比赛信息', {
            'fields': ('match_time', 'match_date', 'status')
        }),
        ('比分信息', {
            'fields': ('home_score', 'away_score'),
            'classes': ('collapse',)
        }),
        ('时间戳', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(OddsRecord)
class OddsRecordAdmin(admin.ModelAdmin):
    """赔率记录管理"""
    list_display = [
        'match', 'bet_type', 'odds_value', 'source', 'recorded_at'
    ]
    list_filter = ['bet_type', 'source', 'recorded_at']
    search_fields = ['match__home_team', 'match__away_team', 'match__league_name']
    readonly_fields = ['recorded_at']
    ordering = ['-recorded_at']
    
    fieldsets = (
        ('赔率信息', {
            'fields': ('match', 'bet_type', 'odds_value', 'source')
        }),
        ('时间戳', {
            'fields': ('recorded_at',),
            'classes': ('collapse',)
        }),
    )


@admin.register(ScrapingLog)
class ScrapingLogAdmin(admin.ModelAdmin):
    """爬取日志管理"""
    list_display = [
        'target_type', 'status', 'matches_found', 'odds_records_created', 'results_found',
        'started_at', 'completed_at', 'duration'
    ]
    list_filter = ['status', 'target_type', 'created_at']
    search_fields = ['target_type', 'error_message']
    readonly_fields = ['started_at', 'completed_at', 'duration', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('爬取信息', {
            'fields': ('target_type', 'status')
        }),
        ('统计信息', {
            'fields': ('matches_found', 'odds_records_created', 'results_found')
        }),
        ('错误信息', {
            'fields': ('error_message',),
            'classes': ('collapse',)
        }),
        ('时间信息', {
            'fields': ('started_at', 'completed_at', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(OddsAnalysis)
class OddsAnalysisAdmin(admin.ModelAdmin):
    """赔率分析管理"""
    list_display = [
        'match', 'avg_win_odds', 'avg_draw_odds', 'avg_lose_odds',
        'win_odds_change', 'draw_odds_change', 'lose_odds_change', 'analysis_time'
    ]
    list_filter = ['analysis_time']
    search_fields = ['match__home_team', 'match__away_team', 'match__league_name']
    readonly_fields = ['analysis_time']
    ordering = ['-analysis_time']
    
    fieldsets = (
        ('比赛信息', {
            'fields': ('match',)
        }),
        ('平均赔率', {
            'fields': ('avg_win_odds', 'avg_draw_odds', 'avg_lose_odds')
        }),
        ('赔率变化', {
            'fields': ('win_odds_change', 'draw_odds_change', 'lose_odds_change'),
            'classes': ('collapse',)
        }),
        ('分析时间', {
            'fields': ('analysis_time',),
            'classes': ('collapse',)
        }),
    )


@admin.register(LotteryResult)
class LotteryResultAdmin(admin.ModelAdmin):
    """彩票开奖结果管理"""
    list_display = [
        'lottery_type', 'draw_number', 'draw_date', 'result_numbers',
        'first_prize_amount', 'first_prize_count', 'source', 'status', 'created_at'
    ]
    list_filter = ['lottery_type', 'status', 'source', 'draw_date', 'created_at']
    search_fields = ['lottery_type', 'draw_number', 'result_numbers']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-draw_date']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('lottery_type', 'draw_number', 'draw_date', 'result_numbers')
        }),
        ('奖金信息', {
            'fields': (
                'first_prize_amount', 'first_prize_count',
                'second_prize_amount', 'second_prize_count',
                'third_prize_amount', 'third_prize_count'
            )
        }),
        ('销售信息', {
            'fields': ('total_sales', 'prize_pool'),
            'classes': ('collapse',)
        }),
        ('元数据', {
            'fields': ('source', 'status', 'raw_data'),
            'classes': ('collapse',)
        }),
        ('时间戳', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        """优化查询性能"""
        return super().get_queryset(request).select_related()
