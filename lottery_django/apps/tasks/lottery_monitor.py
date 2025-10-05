"""
开奖任务监控
"""
from celery import shared_task
from django.utils import timezone
from django.db.models import Count, Sum, Avg
from decimal import Decimal
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List

from apps.betting.models import Bet, BetSelection
from apps.users.models import User
from apps.agents.models import Agent

logger = logging.getLogger('lottery_django.tasks')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def monitor_lottery_tasks(self):
    """
    监控开奖任务状态
    
    Returns:
        监控结果
    """
    try:
        logger.info("开始监控开奖任务状态")
        
        # 检查待处理的投注
        pending_bets = Bet.objects.filter(status='pending').count()
        
        # 检查超时的投注
        timeout_threshold = timezone.now() - timedelta(hours=24)
        timeout_bets = Bet.objects.filter(
            status='pending',
            create_time__lt=timeout_threshold
        ).count()
        
        # 检查异常投注
        error_bets = Bet.objects.filter(status='error').count()
        
        # 检查今日开奖统计
        today = timezone.now().date()
        today_bets = Bet.objects.filter(
            create_time__date=today
        ).aggregate(
            total_count=Count('id'),
            total_amount=Sum('bet_amount'),
            winning_count=Count('id', filter={'status': 'won'}),
            winning_amount=Sum('winning_amount', filter={'status': 'won'})
        )
        
        # 检查代理商投注统计
        agent_stats = Agent.objects.annotate(
            bet_count=Count('user__bet'),
            bet_amount=Sum('user__bet__bet_amount'),
            winning_count=Count('user__bet', filter={'user__bet__status': 'won'}),
            winning_amount=Sum('user__bet__winning_amount', filter={'user__bet__status': 'won'})
        ).values('agent_name', 'bet_count', 'bet_amount', 'winning_count', 'winning_amount')
        
        monitor_data = {
            'timestamp': timezone.now().isoformat(),
            'pending_bets': pending_bets,
            'timeout_bets': timeout_bets,
            'error_bets': error_bets,
            'today_stats': today_bets,
            'agent_stats': list(agent_stats),
            'status': 'healthy' if timeout_bets == 0 and error_bets == 0 else 'warning'
        }
        
        logger.info(f"开奖任务监控完成: {monitor_data}")
        
        return {
            'status': 'success',
            'message': '开奖任务监控完成',
            'data': monitor_data
        }
        
    except Exception as e:
        logger.error(f"监控开奖任务状态异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def check_lottery_data_integrity(self, lottery_type: str, draw_number: str):
    """
    检查开奖数据完整性
    
    Args:
        lottery_type: 彩票类型
        draw_number: 期号
        
    Returns:
        检查结果
    """
    try:
        logger.info(f"开始检查开奖数据完整性: {lottery_type}, {draw_number}")
        
        # 检查投注数据
        bets = Bet.objects.filter(
            lottery_type=lottery_type,
            draw_number=draw_number
        )
        
        total_bets = bets.count()
        pending_bets = bets.filter(status='pending').count()
        processed_bets = bets.exclude(status='pending').count()
        
        # 检查投注选择数据
        selections = BetSelection.objects.filter(
            bet__lottery_type=lottery_type,
            bet__draw_number=draw_number
        )
        
        total_selections = selections.count()
        
        # 检查数据一致性
        integrity_issues = []
        
        if pending_bets > 0:
            integrity_issues.append(f"还有{pending_bets}个投注未处理")
        
        if total_selections == 0 and total_bets > 0:
            integrity_issues.append("存在没有投注选择的投注记录")
        
        # 检查投注金额一致性
        bet_amount_sum = bets.aggregate(total=Sum('bet_amount'))['total'] or Decimal('0.00')
        selection_amount_sum = selections.aggregate(total=Sum('bet_amount'))['total'] or Decimal('0.00')
        
        if abs(bet_amount_sum - selection_amount_sum) > Decimal('0.01'):
            integrity_issues.append("投注金额与选择金额不一致")
        
        integrity_status = 'healthy' if not integrity_issues else 'warning'
        
        integrity_data = {
            'lottery_type': lottery_type,
            'draw_number': draw_number,
            'total_bets': total_bets,
            'pending_bets': pending_bets,
            'processed_bets': processed_bets,
            'total_selections': total_selections,
            'bet_amount_sum': float(bet_amount_sum),
            'selection_amount_sum': float(selection_amount_sum),
            'integrity_issues': integrity_issues,
            'status': integrity_status,
            'check_time': timezone.now().isoformat()
        }
        
        logger.info(f"开奖数据完整性检查完成: {integrity_data}")
        
        return {
            'status': 'success',
            'message': '开奖数据完整性检查完成',
            'data': integrity_data
        }
        
    except Exception as e:
        logger.error(f"检查开奖数据完整性异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def generate_lottery_report(self, start_date: datetime, end_date: datetime):
    """
    生成开奖报告
    
    Args:
        start_date: 开始日期
        end_date: 结束日期
        
    Returns:
        报告数据
    """
    try:
        logger.info(f"开始生成开奖报告: {start_date} - {end_date}")
        
        # 获取指定时间范围内的投注数据
        bets = Bet.objects.filter(
            create_time__range=[start_date, end_date]
        )
        
        # 按彩票类型统计
        lottery_type_stats = bets.values('lottery_type').annotate(
            bet_count=Count('id'),
            bet_amount=Sum('bet_amount'),
            winning_count=Count('id', filter={'status': 'won'}),
            winning_amount=Sum('winning_amount', filter={'status': 'won'}),
            pending_count=Count('id', filter={'status': 'pending'}),
            lost_count=Count('id', filter={'status': 'lost'})
        )
        
        # 按日期统计
        daily_stats = bets.extra(
            select={'date': 'DATE(create_time)'}
        ).values('date').annotate(
            bet_count=Count('id'),
            bet_amount=Sum('bet_amount'),
            winning_count=Count('id', filter={'status': 'won'}),
            winning_amount=Sum('winning_amount', filter={'status': 'won'})
        ).order_by('date')
        
        # 按用户统计
        user_stats = bets.values('user__username').annotate(
            bet_count=Count('id'),
            bet_amount=Sum('bet_amount'),
            winning_count=Count('id', filter={'status': 'won'}),
            winning_amount=Sum('winning_amount', filter={'status': 'won'})
        ).order_by('-bet_amount')[:10]  # 前10名用户
        
        # 按代理商统计
        agent_stats = bets.filter(user__agent__isnull=False).values(
            'user__agent__agent_name'
        ).annotate(
            bet_count=Count('id'),
            bet_amount=Sum('bet_amount'),
            winning_count=Count('id', filter={'status': 'won'}),
            winning_amount=Sum('winning_amount', filter={'status': 'won'})
        ).order_by('-bet_amount')[:10]  # 前10名代理商
        
        # 计算总体统计
        total_stats = bets.aggregate(
            total_bets=Count('id'),
            total_amount=Sum('bet_amount'),
            total_winning=Sum('winning_amount', filter={'status': 'won'}),
            total_pending=Count('id', filter={'status': 'pending'}),
            total_lost=Count('id', filter={'status': 'lost'}),
            avg_bet_amount=Avg('bet_amount'),
            avg_winning_amount=Avg('winning_amount', filter={'status': 'won'})
        )
        
        # 计算中奖率
        winning_rate = (total_stats['total_winning'] or 0) / (total_stats['total_bets'] or 1) * 100
        
        report_data = {
            'report_period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            },
            'total_stats': {
                'total_bets': total_stats['total_bets'] or 0,
                'total_amount': float(total_stats['total_amount'] or 0),
                'total_winning': float(total_stats['total_winning'] or 0),
                'total_pending': total_stats['total_pending'] or 0,
                'total_lost': total_stats['total_lost'] or 0,
                'avg_bet_amount': float(total_stats['avg_bet_amount'] or 0),
                'avg_winning_amount': float(total_stats['avg_winning_amount'] or 0),
                'winning_rate': round(winning_rate, 2)
            },
            'lottery_type_stats': list(lottery_type_stats),
            'daily_stats': list(daily_stats),
            'top_users': list(user_stats),
            'top_agents': list(agent_stats),
            'generate_time': timezone.now().isoformat()
        }
        
        logger.info(f"开奖报告生成完成: {report_data}")
        
        return {
            'status': 'success',
            'message': '开奖报告生成完成',
            'data': report_data
        }
        
    except Exception as e:
        logger.error(f"生成开奖报告异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def alert_lottery_anomalies(self):
    """
    开奖异常告警任务
    
    Returns:
        告警结果
    """
    try:
        logger.info("开始检查开奖异常")
        
        alerts = []
        
        # 检查超时投注
        timeout_threshold = timezone.now() - timedelta(hours=24)
        timeout_bets = Bet.objects.filter(
            status='pending',
            create_time__lt=timeout_threshold
        )
        
        if timeout_bets.exists():
            alerts.append({
                'type': 'timeout_bets',
                'level': 'warning',
                'message': f'发现{timeout_bets.count()}个超时未处理的投注',
                'data': {
                    'count': timeout_bets.count(),
                    'threshold': timeout_threshold.isoformat()
                }
            })
        
        # 检查异常投注
        error_bets = Bet.objects.filter(status='error')
        if error_bets.exists():
            alerts.append({
                'type': 'error_bets',
                'level': 'error',
                'message': f'发现{error_bets.count()}个异常投注',
                'data': {
                    'count': error_bets.count()
                }
            })
        
        # 检查投注金额异常
        today = timezone.now().date()
        today_bets = Bet.objects.filter(create_time__date=today)
        avg_bet_amount = today_bets.aggregate(avg=Avg('bet_amount'))['avg'] or Decimal('0.00')
        
        # 检查是否有异常大的投注
        large_bets = today_bets.filter(bet_amount__gt=avg_bet_amount * 10)
        if large_bets.exists():
            alerts.append({
                'type': 'large_bets',
                'level': 'warning',
                'message': f'发现{large_bets.count()}个异常大额投注',
                'data': {
                    'count': large_bets.count(),
                    'avg_amount': float(avg_bet_amount),
                    'threshold': float(avg_bet_amount * 10)
                }
            })
        
        # 检查中奖率异常
        recent_bets = Bet.objects.filter(
            create_time__gte=timezone.now() - timedelta(days=7)
        )
        
        if recent_bets.exists():
            winning_rate = recent_bets.filter(status='won').count() / recent_bets.count()
            
            # 如果中奖率过高或过低，发出告警
            if winning_rate > 0.5:  # 中奖率超过50%
                alerts.append({
                    'type': 'high_winning_rate',
                    'level': 'warning',
                    'message': f'近期中奖率异常偏高: {winning_rate:.2%}',
                    'data': {
                        'winning_rate': winning_rate,
                        'total_bets': recent_bets.count(),
                        'winning_bets': recent_bets.filter(status='won').count()
                    }
                })
            elif winning_rate < 0.01:  # 中奖率低于1%
                alerts.append({
                    'type': 'low_winning_rate',
                    'level': 'warning',
                    'message': f'近期中奖率异常偏低: {winning_rate:.2%}',
                    'data': {
                        'winning_rate': winning_rate,
                        'total_bets': recent_bets.count(),
                        'winning_bets': recent_bets.filter(status='won').count()
                    }
                })
        
        alert_data = {
            'timestamp': timezone.now().isoformat(),
            'alerts': alerts,
            'alert_count': len(alerts),
            'status': 'healthy' if not alerts else 'warning'
        }
        
        logger.info(f"开奖异常检查完成: {alert_data}")
        
        return {
            'status': 'success',
            'message': '开奖异常检查完成',
            'data': alert_data
        }
        
    except Exception as e:
        logger.error(f"开奖异常告警任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def cleanup_lottery_data(self, days: int = 30):
    """
    清理开奖数据任务
    
    Args:
        days: 保留天数
        
    Returns:
        清理结果
    """
    try:
        logger.info(f"开始清理开奖数据: 保留{days}天")
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # 清理过期的投注记录
        expired_bets = Bet.objects.filter(
            create_time__lt=cutoff_date,
            status__in=['lost', 'won']
        )
        
        expired_count = expired_bets.count()
        
        # 清理过期的投注选择
        expired_selections = BetSelection.objects.filter(
            bet__create_time__lt=cutoff_date,
            bet__status__in=['lost', 'won']
        )
        
        expired_selections_count = expired_selections.count()
        
        # 执行清理
        if expired_count > 0:
            expired_bets.delete()
        
        if expired_selections_count > 0:
            expired_selections.delete()
        
        cleanup_data = {
            'cutoff_date': cutoff_date.isoformat(),
            'expired_bets': expired_count,
            'expired_selections': expired_selections_count,
            'cleanup_time': timezone.now().isoformat()
        }
        
        logger.info(f"开奖数据清理完成: {cleanup_data}")
        
        return {
            'status': 'success',
            'message': '开奖数据清理完成',
            'data': cleanup_data
        }
        
    except Exception as e:
        logger.error(f"清理开奖数据任务异常: {e}")
        raise self.retry(exc=e)
