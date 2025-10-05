"""
机器人任务监控
"""
from celery import shared_task
from django.utils import timezone
from django.db.models import Count, Sum, Avg, Q
from decimal import Decimal
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List

from apps.users.models import User
from apps.betting.models import Bet, BetSelection

logger = logging.getLogger('lottery_django.tasks')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def monitor_robot_tasks(self):
    """
    监控机器人任务状态
    
    Returns:
        监控结果
    """
    try:
        logger.info("开始监控机器人任务状态")
        
        # 检查活跃机器人数量
        active_robots = User.objects.filter(is_active=True).count()
        
        # 检查机器人投注统计
        today = timezone.now().date()
        today_robot_bets = Bet.objects.filter(
            create_time__date=today,
            remark__contains='机器人'
        ).aggregate(
            total_count=Count('id'),
            total_amount=Sum('bet_amount'),
            winning_count=Count('id', filter={'status': 'won'}),
            winning_amount=Sum('winning_amount', filter={'status': 'won'}),
            pending_count=Count('id', filter={'status': 'pending'}),
            lost_count=Count('id', filter={'status': 'lost'})
        )
        
        # 检查机器人跟单统计
        today_robot_follows = Bet.objects.filter(
            create_time__date=today,
            remark__contains='机器人跟单'
        ).aggregate(
            total_count=Count('id'),
            total_amount=Sum('bet_amount')
        )
        
        # 检查机器人异常投注
        abnormal_bets = Bet.objects.filter(
            create_time__gte=timezone.now() - timedelta(hours=1),
            remark__contains='机器人',
            bet_amount__gt=Decimal('1000.00')
        ).count()
        
        # 检查机器人余额异常
        low_balance_robots = User.objects.filter(
            money__lt=Decimal('10.00'),
            is_active=True
        ).count()
        
        monitor_data = {
            'timestamp': timezone.now().isoformat(),
            'active_robots': active_robots,
            'today_robot_bets': today_robot_bets,
            'today_robot_follows': today_robot_follows,
            'abnormal_bets': abnormal_bets,
            'low_balance_robots': low_balance_robots,
            'status': 'healthy' if abnormal_bets == 0 and low_balance_robots == 0 else 'warning'
        }
        
        logger.info(f"机器人任务监控完成: {monitor_data}")
        
        return {
            'status': 'success',
            'message': '机器人任务监控完成',
            'data': monitor_data
        }
        
    except Exception as e:
        logger.error(f"监控机器人任务状态异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def check_robot_data_integrity(self, robot_id: int = None):
    """
    检查机器人数据完整性
    
    Args:
        robot_id: 机器人ID，如果为None则检查所有机器人
        
    Returns:
        检查结果
    """
    try:
        logger.info(f"开始检查机器人数据完整性: 机器人{robot_id}")
        
        # 构建查询条件
        query_filter = {}
        if robot_id:
            query_filter['user_id'] = robot_id
        
        # 检查机器人投注数据
        robot_bets = Bet.objects.filter(**query_filter, remark__contains='机器人')
        
        total_bets = robot_bets.count()
        pending_bets = robot_bets.filter(status='pending').count()
        processed_bets = robot_bets.exclude(status='pending').count()
        
        # 检查投注选择数据
        robot_selections = BetSelection.objects.filter(
            bet__in=robot_bets
        )
        
        total_selections = robot_selections.count()
        
        # 检查数据一致性
        integrity_issues = []
        
        if pending_bets > 0:
            integrity_issues.append(f"还有{pending_bets}个机器人投注未处理")
        
        if total_selections == 0 and total_bets > 0:
            integrity_issues.append("存在没有投注选择的机器人投注记录")
        
        # 检查投注金额一致性
        bet_amount_sum = robot_bets.aggregate(total=Sum('bet_amount'))['total'] or Decimal('0.00')
        selection_amount_sum = robot_selections.aggregate(total=Sum('bet_amount'))['total'] or Decimal('0.00')
        
        if abs(bet_amount_sum - selection_amount_sum) > Decimal('0.01'):
            integrity_issues.append("机器人投注金额与选择金额不一致")
        
        # 检查机器人余额异常
        if robot_id:
            robot_user = User.objects.get(id=robot_id)
            if robot_user.money < Decimal('0.00'):
                integrity_issues.append(f"机器人{robot_id}余额为负数")
        
        integrity_status = 'healthy' if not integrity_issues else 'warning'
        
        integrity_data = {
            'robot_id': robot_id,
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
        
        logger.info(f"机器人数据完整性检查完成: {integrity_data}")
        
        return {
            'status': 'success',
            'message': '机器人数据完整性检查完成',
            'data': integrity_data
        }
        
    except Exception as e:
        logger.error(f"检查机器人数据完整性异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def generate_robot_report(self, start_date: datetime, end_date: datetime, robot_id: int = None):
    """
    生成机器人报告
    
    Args:
        start_date: 开始日期
        end_date: 结束日期
        robot_id: 机器人ID，如果为None则生成所有机器人的报告
        
    Returns:
        报告数据
    """
    try:
        logger.info(f"开始生成机器人报告: {start_date} - {end_date}, 机器人{robot_id}")
        
        # 构建查询条件
        query_filter = {
            'create_time__range': [start_date, end_date],
            'remark__contains': '机器人'
        }
        if robot_id:
            query_filter['user_id'] = robot_id
        
        # 获取指定时间范围内的机器人投注数据
        robot_bets = Bet.objects.filter(**query_filter)
        
        # 按机器人统计
        robot_stats = robot_bets.values('user__username').annotate(
            bet_count=Count('id'),
            bet_amount=Sum('bet_amount'),
            winning_count=Count('id', filter={'status': 'won'}),
            winning_amount=Sum('winning_amount', filter={'status': 'won'}),
            pending_count=Count('id', filter={'status': 'pending'}),
            lost_count=Count('id', filter={'status': 'lost'}),
            follow_count=Count('id', filter={'remark__contains': '机器人跟单'})
        ).order_by('-bet_amount')
        
        # 按彩票类型统计
        lottery_stats = robot_bets.values('lottery_type').annotate(
            bet_count=Count('id'),
            bet_amount=Sum('bet_amount'),
            winning_count=Count('id', filter={'status': 'won'}),
            winning_amount=Sum('winning_amount', filter={'status': 'won'})
        )
        
        # 按日期统计
        daily_stats = robot_bets.extra(
            select={'date': 'DATE(create_time)'}
        ).values('date').annotate(
            bet_count=Count('id'),
            bet_amount=Sum('bet_amount'),
            winning_count=Count('id', filter={'status': 'won'}),
            winning_amount=Sum('winning_amount', filter={'status': 'won'})
        ).order_by('date')
        
        # 按投注类型统计
        bet_type_stats = robot_bets.values('bet_type').annotate(
            bet_count=Count('id'),
            bet_amount=Sum('bet_amount'),
            winning_count=Count('id', filter={'status': 'won'}),
            winning_amount=Sum('winning_amount', filter={'status': 'won'})
        )
        
        # 计算总体统计
        total_stats = robot_bets.aggregate(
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
        
        # 计算跟单统计
        follow_stats = robot_bets.filter(remark__contains='机器人跟单').aggregate(
            follow_count=Count('id'),
            follow_amount=Sum('bet_amount')
        )
        
        report_data = {
            'report_period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'robot_id': robot_id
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
            'follow_stats': {
                'follow_count': follow_stats['follow_count'] or 0,
                'follow_amount': float(follow_stats['follow_amount'] or 0)
            },
            'robot_stats': list(robot_stats),
            'lottery_stats': list(lottery_stats),
            'daily_stats': list(daily_stats),
            'bet_type_stats': list(bet_type_stats),
            'generate_time': timezone.now().isoformat()
        }
        
        logger.info(f"机器人报告生成完成: {report_data}")
        
        return {
            'status': 'success',
            'message': '机器人报告生成完成',
            'data': report_data
        }
        
    except Exception as e:
        logger.error(f"生成机器人报告异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def alert_robot_anomalies(self):
    """
    机器人异常告警任务
    
    Returns:
        告警结果
    """
    try:
        logger.info("开始检查机器人异常")
        
        alerts = []
        
        # 检查异常投注
        abnormal_bets = Bet.objects.filter(
            create_time__gte=timezone.now() - timedelta(hours=1),
            remark__contains='机器人',
            bet_amount__gt=Decimal('1000.00')
        )
        
        if abnormal_bets.exists():
            alerts.append({
                'type': 'abnormal_bets',
                'level': 'warning',
                'message': f'发现{abnormal_bets.count()}个异常大额机器人投注',
                'data': {
                    'count': abnormal_bets.count(),
                    'threshold': 1000.00
                }
            })
        
        # 检查机器人余额异常
        low_balance_robots = User.objects.filter(
            money__lt=Decimal('10.00'),
            is_active=True
        )
        
        if low_balance_robots.exists():
            alerts.append({
                'type': 'low_balance_robots',
                'level': 'warning',
                'message': f'发现{low_balance_robots.count()}个余额不足的机器人',
                'data': {
                    'count': low_balance_robots.count(),
                    'threshold': 10.00
                }
            })
        
        # 检查机器人投注频率异常
        high_frequency_robots = Bet.objects.filter(
            create_time__gte=timezone.now() - timedelta(hours=1),
            remark__contains='机器人'
        ).values('user__username').annotate(
            bet_count=Count('id')
        ).filter(bet_count__gt=50)
        
        if high_frequency_robots.exists():
            alerts.append({
                'type': 'high_frequency_robots',
                'level': 'warning',
                'message': f'发现{high_frequency_robots.count()}个高频投注机器人',
                'data': {
                    'count': high_frequency_robots.count(),
                    'threshold': 50
                }
            })
        
        # 检查机器人中奖率异常
        recent_robot_bets = Bet.objects.filter(
            create_time__gte=timezone.now() - timedelta(days=7),
            remark__contains='机器人'
        )
        
        if recent_robot_bets.exists():
            winning_rate = recent_robot_bets.filter(status='won').count() / recent_robot_bets.count()
            
            # 如果中奖率过高或过低，发出告警
            if winning_rate > 0.8:  # 中奖率超过80%
                alerts.append({
                    'type': 'high_winning_rate',
                    'level': 'warning',
                    'message': f'机器人中奖率异常偏高: {winning_rate:.2%}',
                    'data': {
                        'winning_rate': winning_rate,
                        'total_bets': recent_robot_bets.count(),
                        'winning_bets': recent_robot_bets.filter(status='won').count()
                    }
                })
            elif winning_rate < 0.01:  # 中奖率低于1%
                alerts.append({
                    'type': 'low_winning_rate',
                    'level': 'warning',
                    'message': f'机器人中奖率异常偏低: {winning_rate:.2%}',
                    'data': {
                        'winning_rate': winning_rate,
                        'total_bets': recent_robot_bets.count(),
                        'winning_bets': recent_robot_bets.filter(status='won').count()
                    }
                })
        
        # 检查机器人跟单异常
        recent_follows = Bet.objects.filter(
            create_time__gte=timezone.now() - timedelta(hours=1),
            remark__contains='机器人跟单'
        )
        
        if recent_follows.count() > 100:  # 跟单数量过多
            alerts.append({
                'type': 'excessive_follows',
                'level': 'warning',
                'message': f'机器人跟单数量异常: {recent_follows.count()}次',
                'data': {
                    'follow_count': recent_follows.count(),
                    'threshold': 100
                }
            })
        
        alert_data = {
            'timestamp': timezone.now().isoformat(),
            'alerts': alerts,
            'alert_count': len(alerts),
            'status': 'healthy' if not alerts else 'warning'
        }
        
        logger.info(f"机器人异常检查完成: {alert_data}")
        
        return {
            'status': 'success',
            'message': '机器人异常检查完成',
            'data': alert_data
        }
        
    except Exception as e:
        logger.error(f"机器人异常告警任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def cleanup_robot_data(self, days: int = 30):
    """
    清理机器人数据任务
    
    Args:
        days: 保留天数
        
    Returns:
        清理结果
    """
    try:
        logger.info(f"开始清理机器人数据: 保留{days}天")
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # 清理过期的机器人投注记录
        expired_robot_bets = Bet.objects.filter(
            create_time__lt=cutoff_date,
            remark__contains='机器人',
            status__in=['lost', 'won']
        )
        
        expired_count = expired_robot_bets.count()
        
        # 清理过期的机器人投注选择
        expired_robot_selections = BetSelection.objects.filter(
            bet__create_time__lt=cutoff_date,
            bet__remark__contains='机器人',
            bet__status__in=['lost', 'won']
        )
        
        expired_selections_count = expired_robot_selections.count()
        
        # 执行清理
        if expired_count > 0:
            expired_robot_bets.delete()
        
        if expired_selections_count > 0:
            expired_robot_selections.delete()
        
        cleanup_data = {
            'cutoff_date': cutoff_date.isoformat(),
            'expired_robot_bets': expired_count,
            'expired_robot_selections': expired_selections_count,
            'cleanup_time': timezone.now().isoformat()
        }
        
        logger.info(f"机器人数据清理完成: {cleanup_data}")
        
        return {
            'status': 'success',
            'message': '机器人数据清理完成',
            'data': cleanup_data
        }
        
    except Exception as e:
        logger.error(f"清理机器人数据任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def monitor_robot_performance(self, robot_id: int = None):
    """
    监控机器人性能
    
    Args:
        robot_id: 机器人ID，如果为None则监控所有机器人
        
    Returns:
        监控结果
    """
    try:
        logger.info(f"开始监控机器人性能: 机器人{robot_id}")
        
        # 构建查询条件
        query_filter = {}
        if robot_id:
            query_filter['user_id'] = robot_id
        
        # 获取机器人
        robots = User.objects.filter(**query_filter, is_active=True)
        
        performance_data = []
        
        for robot in robots:
            # 统计机器人性能
            today = timezone.now().date()
            week_ago = today - timedelta(days=7)
            month_ago = today - timedelta(days=30)
            
            # 今日性能
            today_stats = Bet.objects.filter(
                user=robot,
                create_time__date=today,
                remark__contains='机器人'
            ).aggregate(
                bet_count=Count('id'),
                bet_amount=Sum('bet_amount'),
                winning_count=Count('id', filter={'status': 'won'}),
                winning_amount=Sum('winning_amount', filter={'status': 'won'})
            )
            
            # 本周性能
            week_stats = Bet.objects.filter(
                user=robot,
                create_time__date__gte=week_ago,
                remark__contains='机器人'
            ).aggregate(
                bet_count=Count('id'),
                bet_amount=Sum('bet_amount'),
                winning_count=Count('id', filter={'status': 'won'}),
                winning_amount=Sum('winning_amount', filter={'status': 'won'})
            )
            
            # 本月性能
            month_stats = Bet.objects.filter(
                user=robot,
                create_time__date__gte=month_ago,
                remark__contains='机器人'
            ).aggregate(
                bet_count=Count('id'),
                bet_amount=Sum('bet_amount'),
                winning_count=Count('id', filter={'status': 'won'}),
                winning_amount=Sum('winning_amount', filter={'status': 'won'})
            )
            
            # 总性能
            total_stats = Bet.objects.filter(
                user=robot,
                remark__contains='机器人'
            ).aggregate(
                bet_count=Count('id'),
                bet_amount=Sum('bet_amount'),
                winning_count=Count('id', filter={'status': 'won'}),
                winning_amount=Sum('winning_amount', filter={'status': 'won'})
            )
            
            # 计算中奖率
            today_winning_rate = (today_stats['winning_count'] or 0) / (today_stats['bet_count'] or 1) * 100
            week_winning_rate = (week_stats['winning_count'] or 0) / (week_stats['bet_count'] or 1) * 100
            month_winning_rate = (month_stats['winning_count'] or 0) / (month_stats['bet_count'] or 1) * 100
            total_winning_rate = (total_stats['winning_count'] or 0) / (total_stats['bet_count'] or 1) * 100
            
            performance_data.append({
                'robot_id': robot.id,
                'robot_name': robot.username,
                'today_stats': {
                    'bet_count': today_stats['bet_count'] or 0,
                    'bet_amount': float(today_stats['bet_amount'] or 0),
                    'winning_count': today_stats['winning_count'] or 0,
                    'winning_amount': float(today_stats['winning_amount'] or 0),
                    'winning_rate': round(today_winning_rate, 2)
                },
                'week_stats': {
                    'bet_count': week_stats['bet_count'] or 0,
                    'bet_amount': float(week_stats['bet_amount'] or 0),
                    'winning_count': week_stats['winning_count'] or 0,
                    'winning_amount': float(week_stats['winning_amount'] or 0),
                    'winning_rate': round(week_winning_rate, 2)
                },
                'month_stats': {
                    'bet_count': month_stats['bet_count'] or 0,
                    'bet_amount': float(month_stats['bet_amount'] or 0),
                    'winning_count': month_stats['winning_count'] or 0,
                    'winning_amount': float(month_stats['winning_amount'] or 0),
                    'winning_rate': round(month_winning_rate, 2)
                },
                'total_stats': {
                    'bet_count': total_stats['bet_count'] or 0,
                    'bet_amount': float(total_stats['bet_amount'] or 0),
                    'winning_count': total_stats['winning_count'] or 0,
                    'winning_amount': float(total_stats['winning_amount'] or 0),
                    'winning_rate': round(total_winning_rate, 2)
                }
            })
        
        logger.info(f"机器人性能监控完成: {len(performance_data)}个机器人")
        
        return {
            'status': 'success',
            'message': '机器人性能监控完成',
            'data': {
                'performance_data': performance_data,
                'monitor_time': timezone.now().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"监控机器人性能异常: {e}")
        raise self.retry(exc=e)
