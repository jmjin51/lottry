from django.contrib import admin
from .models import LotteryType, LotteryPeriod, Bet, WinningRecord

@admin.register(LotteryType)
class LotteryTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'category', 'price_per_bet', 'is_active', 'is_hot', 'is_recommended', 'sort_order']
    list_filter = ['category', 'is_active', 'is_hot', 'is_recommended']
    search_fields = ['name', 'code', 'description']
    ordering = ['sort_order', '-is_hot', '-is_recommended', 'created_at']

@admin.register(LotteryPeriod)
class LotteryPeriodAdmin(admin.ModelAdmin):
    list_display = ['lottery_type', 'period_number', 'start_time', 'end_time', 'draw_time', 'status', 'total_sales']
    list_filter = ['lottery_type', 'status']
    search_fields = ['period_number', 'draw_numbers']
    ordering = ['-period_number']
    date_hierarchy = 'draw_time'

@admin.register(Bet)
class BetAdmin(admin.ModelAdmin):
    list_display = ['user', 'lottery_type', 'period', 'numbers', 'multiple', 'amount', 'prize_amount', 'status', 'bet_time']
    list_filter = ['lottery_type', 'status']
    search_fields = ['user__username', 'numbers']
    ordering = ['-created_at']
    date_hierarchy = 'bet_time'

@admin.register(WinningRecord)
class WinningRecordAdmin(admin.ModelAdmin):
    list_display = ['bet', 'prize_level', 'prize_amount', 'status', 'process_time']
    list_filter = ['status', 'prize_level']
    search_fields = ['bet__user__username', 'bet__numbers']
    ordering = ['-created_at']
    date_hierarchy = 'process_time'
