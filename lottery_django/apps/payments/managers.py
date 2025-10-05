"""
支付管理器
"""
from django.db import models
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal
import logging

logger = logging.getLogger('lottery_django.payments')


class PaymentMethodManager(models.Manager):
    """支付方式管理器"""
    
    def active(self):
        """获取启用的支付方式"""
        return self.filter(status='active')
    
    def by_type(self, payment_type):
        """按支付类型筛选"""
        return self.filter(payment_type=payment_type)
    
    def default(self):
        """获取默认支付方式"""
        return self.filter(is_default=True).first()
    
    def available_for_amount(self, amount):
        """获取支持指定金额的支付方式"""
        return self.filter(
            status='active',
            min_amount__lte=amount,
            max_amount__gte=amount
        )
    
    def ordered(self):
        """按排序获取支付方式"""
        return self.order_by('sort_order', 'name')


class PaymentManager(models.Manager):
    """支付管理器"""
    
    def by_user(self, user):
        """按用户筛选"""
        return self.filter(user=user)
    
    def by_status(self, status):
        """按状态筛选"""
        return self.filter(status=status)
    
    def by_purpose(self, purpose):
        """按支付目的筛选"""
        return self.filter(purpose=purpose)
    
    def by_payment_method(self, payment_method):
        """按支付方式筛选"""
        return self.filter(payment_method=payment_method)
    
    def successful(self):
        """获取成功的支付"""
        return self.filter(status='success')
    
    def failed(self):
        """获取失败的支付"""
        return self.filter(status='failed')
    
    def pending(self):
        """获取待处理的支付"""
        return self.filter(status='pending')
    
    def processing(self):
        """获取处理中的支付"""
        return self.filter(status='processing')
    
    def cancelled(self):
        """获取已取消的支付"""
        return self.filter(status='cancelled')
    
    def refunded(self):
        """获取已退款的支付"""
        return self.filter(status__in=['refunded', 'partial_refunded'])
    
    def by_date_range(self, start_date, end_date):
        """按日期范围筛选"""
        return self.filter(create_time__range=[start_date, end_date])
    
    def by_amount_range(self, min_amount, max_amount):
        """按金额范围筛选"""
        return self.filter(amount__range=[min_amount, max_amount])
    
    def recent(self, days=7):
        """获取最近几天的支付"""
        start_date = timezone.now() - timedelta(days=days)
        return self.filter(create_time__gte=start_date)
    
    def today(self):
        """获取今天的支付"""
        today = timezone.now().date()
        return self.filter(create_time__date=today)
    
    def this_month(self):
        """获取本月的支付"""
        now = timezone.now()
        start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return self.filter(create_time__gte=start_date)
    
    def this_year(self):
        """获取本年的支付"""
        now = timezone.now()
        start_date = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        return self.filter(create_time__gte=start_date)
    
    def get_user_statistics(self, user, start_date=None, end_date=None):
        """获取用户支付统计"""
        queryset = self.filter(user=user)
        
        if start_date:
            queryset = queryset.filter(create_time__gte=start_date)
        if end_date:
            queryset = queryset.filter(create_time__lte=end_date)
        
        stats = queryset.aggregate(
            total_count=models.Count('id'),
            total_amount=models.Sum('amount'),
            successful_count=models.Count('id', filter=models.Q(status='success')),
            successful_amount=models.Sum('amount', filter=models.Q(status='success')),
            failed_count=models.Count('id', filter=models.Q(status='failed')),
            failed_amount=models.Sum('amount', filter=models.Q(status='failed')),
            pending_count=models.Count('id', filter=models.Q(status='pending')),
            pending_amount=models.Sum('amount', filter=models.Q(status='pending')),
        )
        
        return stats
    
    def get_payment_method_statistics(self, payment_method, start_date=None, end_date=None):
        """获取支付方式统计"""
        queryset = self.filter(payment_method=payment_method)
        
        if start_date:
            queryset = queryset.filter(create_time__gte=start_date)
        if end_date:
            queryset = queryset.filter(create_time__lte=end_date)
        
        stats = queryset.aggregate(
            total_count=models.Count('id'),
            total_amount=models.Sum('amount'),
            successful_count=models.Count('id', filter=models.Q(status='success')),
            successful_amount=models.Sum('amount', filter=models.Q(status='success')),
            failed_count=models.Count('id', filter=models.Q(status='failed')),
            failed_amount=models.Sum('amount', filter=models.Q(status='failed')),
        )
        
        return stats


class PaymentRecordManager(models.Manager):
    """支付记录管理器"""
    
    def by_payment(self, payment):
        """按支付筛选"""
        return self.filter(payment=payment)
    
    def by_user(self, user):
        """按用户筛选"""
        return self.filter(user=user)
    
    def by_record_type(self, record_type):
        """按记录类型筛选"""
        return self.filter(record_type=record_type)
    
    def by_date_range(self, start_date, end_date):
        """按日期范围筛选"""
        return self.filter(create_time__range=[start_date, end_date])
    
    def recent(self, days=7):
        """获取最近几天的记录"""
        start_date = timezone.now() - timedelta(days=days)
        return self.filter(create_time__gte=start_date)
    
    def status_changes(self):
        """获取状态变更记录"""
        return self.filter(record_type='status_change')
    
    def refunds(self):
        """获取退款记录"""
        return self.filter(record_type='refund')
    
    def cancellations(self):
        """获取取消记录"""
        return self.filter(record_type='cancel')


class TransactionManager(models.Manager):
    """交易管理器"""
    
    def by_user(self, user):
        """按用户筛选"""
        return self.filter(user=user)
    
    def by_transaction_type(self, transaction_type):
        """按交易类型筛选"""
        return self.filter(transaction_type=transaction_type)
    
    def by_status(self, status):
        """按状态筛选"""
        return self.filter(status=status)
    
    def by_payment(self, payment):
        """按支付筛选"""
        return self.filter(payment=payment)
    
    def successful(self):
        """获取成功的交易"""
        return self.filter(status='success')
    
    def failed(self):
        """获取失败的交易"""
        return self.filter(status='failed')
    
    def pending(self):
        """获取待处理的交易"""
        return self.filter(status='pending')
    
    def processing(self):
        """获取处理中的交易"""
        return self.filter(status='processing')
    
    def cancelled(self):
        """获取已取消的交易"""
        return self.filter(status='cancelled')
    
    def by_date_range(self, start_date, end_date):
        """按日期范围筛选"""
        return self.filter(create_time__range=[start_date, end_date])
    
    def recent(self, days=7):
        """获取最近几天的交易"""
        start_date = timezone.now() - timedelta(days=days)
        return self.filter(create_time__gte=start_date)
    
    def today(self):
        """获取今天的交易"""
        today = timezone.now().date()
        return self.filter(create_time__date=today)
    
    def this_month(self):
        """获取本月的交易"""
        now = timezone.now()
        start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return self.filter(create_time__gte=start_date)
    
    def this_year(self):
        """获取本年的交易"""
        now = timezone.now()
        start_date = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        return self.filter(create_time__gte=start_date)
    
    def deposits(self):
        """获取充值交易"""
        return self.filter(transaction_type='deposit')
    
    def withdrawals(self):
        """获取提现交易"""
        return self.filter(transaction_type='withdraw')
    
    def bets(self):
        """获取投注交易"""
        return self.filter(transaction_type='bet')
    
    def wins(self):
        """获取中奖交易"""
        return self.filter(transaction_type='win')
    
    def refunds(self):
        """获取退款交易"""
        return self.filter(transaction_type='refund')
    
    def commissions(self):
        """获取佣金交易"""
        return self.filter(transaction_type='commission')
    
    def bonuses(self):
        """获取奖金交易"""
        return self.filter(transaction_type='bonus')
    
    def get_user_statistics(self, user, start_date=None, end_date=None):
        """获取用户交易统计"""
        queryset = self.filter(user=user)
        
        if start_date:
            queryset = queryset.filter(create_time__gte=start_date)
        if end_date:
            queryset = queryset.filter(create_time__lte=end_date)
        
        stats = queryset.aggregate(
            total_count=models.Count('id'),
            total_amount=models.Sum('amount'),
            successful_count=models.Count('id', filter=models.Q(status='success')),
            successful_amount=models.Sum('amount', filter=models.Q(status='success')),
            failed_count=models.Count('id', filter=models.Q(status='failed')),
            failed_amount=models.Sum('amount', filter=models.Q(status='failed')),
            pending_count=models.Count('id', filter=models.Q(status='pending')),
            pending_amount=models.Sum('amount', filter=models.Q(status='pending')),
        )
        
        return stats
    
    def get_transaction_type_statistics(self, transaction_type, start_date=None, end_date=None):
        """获取交易类型统计"""
        queryset = self.filter(transaction_type=transaction_type)
        
        if start_date:
            queryset = queryset.filter(create_time__gte=start_date)
        if end_date:
            queryset = queryset.filter(create_time__lte=end_date)
        
        stats = queryset.aggregate(
            total_count=models.Count('id'),
            total_amount=models.Sum('amount'),
            successful_count=models.Count('id', filter=models.Q(status='success')),
            successful_amount=models.Sum('amount', filter=models.Q(status='success')),
            failed_count=models.Count('id', filter=models.Q(status='failed')),
            failed_amount=models.Sum('amount', filter=models.Q(status='failed')),
        )
        
        return stats
    
    def get_balance_changes(self, user, start_date=None, end_date=None):
        """获取余额变化统计"""
        queryset = self.filter(user=user, status='success')
        
        if start_date:
            queryset = queryset.filter(create_time__gte=start_date)
        if end_date:
            queryset = queryset.filter(create_time__lte=end_date)
        
        stats = queryset.aggregate(
            total_deposits=models.Sum('amount', filter=models.Q(transaction_type='deposit')),
            total_withdrawals=models.Sum('amount', filter=models.Q(transaction_type='withdraw')),
            total_bets=models.Sum('amount', filter=models.Q(transaction_type='bet')),
            total_wins=models.Sum('amount', filter=models.Q(transaction_type='win')),
            total_refunds=models.Sum('amount', filter=models.Q(transaction_type='refund')),
            total_commissions=models.Sum('amount', filter=models.Q(transaction_type='commission')),
            total_bonuses=models.Sum('amount', filter=models.Q(transaction_type='bonus')),
        )
        
        return stats
