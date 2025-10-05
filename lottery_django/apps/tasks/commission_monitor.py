"""
代理佣金任务监控
"""
from celery import shared_task
from django.utils import timezone
from django.db.models import Count, Sum, Avg, Q
from decimal import Decimal
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List

from apps.agents.models import Agent, Commission, AgentLevel
from apps.users.models import User
from apps.betting.models import Bet

logger = logging.getLogger('lottery_django.tasks')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def monitor_commission_tasks(self):
    """
    监控佣金任务状态
    
    Returns:
        监控结果
    """
    try:
        logger.info("开始监控佣金任务状态")
        
        # 检查待处理的佣金
        pending_commissions = Commission.objects.filter(status='pending').count()
        
        # 检查超时的佣金
        timeout_threshold = timezone.now() - timedelta(hours=24)
        timeout_commissions = Commission.objects.filter(
            status='pending',
            create_time__lt=timeout_threshold
        ).count()
        
        # 检查异常佣金
        error_commissions = Commission.objects.filter(status='error').count()
        
        # 检查今日佣金统计
        today = timezone.now().date()
        today_commissions = Commission.objects.filter(
            create_time__date=today
        ).aggregate(
            total_count=Count('id'),
            total_amount=Sum('commission_amount'),
            pending_count=Count('id', filter={'status': 'pending'}),
            paid_count=Count('id', filter={'status': 'paid'}),
            cancelled_count=Count('id', filter={'status': 'cancelled'})
        )
        
        # 检查代理商佣金统计
        agent_stats = Agent.objects.annotate(
            commission_count=Count('commission'),
            commission_amount=Sum('commission__commission_amount'),
            pending_count=Count('commission', filter={'commission__status': 'pending'}),
            paid_count=Count('commission', filter={'commission__status': 'paid'})
        ).values('agent_name', 'commission_count', 'commission_amount', 'pending_count', 'paid_count')
        
        monitor_data = {
            'timestamp': timezone.now().isoformat(),
            'pending_commissions': pending_commissions,
            'timeout_commissions': timeout_commissions,
            'error_commissions': error_commissions,
            'today_stats': today_commissions,
            'agent_stats': list(agent_stats),
            'status': 'healthy' if timeout_commissions == 0 and error_commissions == 0 else 'warning'
        }
        
        logger.info(f"佣金任务监控完成: {monitor_data}")
        
        return {
            'status': 'success',
            'message': '佣金任务监控完成',
            'data': monitor_data
        }
        
    except Exception as e:
        logger.error(f"监控佣金任务状态异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def check_commission_data_integrity(self, agent_id: int = None):
    """
    检查佣金数据完整性
    
    Args:
        agent_id: 代理商ID，如果为None则检查所有代理商
        
    Returns:
        检查结果
    """
    try:
        logger.info(f"开始检查佣金数据完整性: 代理商{agent_id}")
        
        # 构建查询条件
        query_filter = {}
        if agent_id:
            query_filter['agent_id'] = agent_id
        
        # 检查佣金数据
        commissions = Commission.objects.filter(**query_filter)
        
        total_commissions = commissions.count()
        pending_commissions = commissions.filter(status='pending').count()
        paid_commissions = commissions.filter(status='paid').count()
        cancelled_commissions = commissions.filter(status='cancelled').count()
        
        # 检查数据一致性
        integrity_issues = []
        
        if pending_commissions > 0:
            integrity_issues.append(f"还有{pending_commissions}个佣金待处理")
        
        # 检查佣金金额一致性
        commission_amount_sum = commissions.aggregate(total=Sum('commission_amount'))['total'] or Decimal('0.00')
        
        # 检查佣金规则一致性
        rule_issues = []
        for commission in commissions.filter(status='pending'):
            try:
                if commission.agent.level:
                    # 根据佣金类型获取对应的佣金率
                    if commission.commission_type == 'betting':
                        commission_rate = commission.agent.level.bet_commission_rate
                    elif commission.commission_type == 'winning':
                        commission_rate = commission.agent.level.win_commission_rate
                    elif commission.commission_type == 'deposit':
                        commission_rate = commission.agent.level.deposit_commission_rate
                    else:
                        commission_rate = Decimal('0.00')
                    
                    expected_amount = commission.base_amount * commission_rate
                    if abs(commission.commission_amount - expected_amount) > Decimal('0.01'):
                        rule_issues.append(f"佣金{commission.id}金额不一致: 实际{commission.commission_amount}, 期望{expected_amount}")
                else:
                    rule_issues.append(f"佣金{commission.id}的代理商没有等级")
            except Exception as e:
                rule_issues.append(f"佣金{commission.id}检查异常: {e}")
        
        if rule_issues:
            integrity_issues.extend(rule_issues)
        
        integrity_status = 'healthy' if not integrity_issues else 'warning'
        
        integrity_data = {
            'agent_id': agent_id,
            'total_commissions': total_commissions,
            'pending_commissions': pending_commissions,
            'paid_commissions': paid_commissions,
            'cancelled_commissions': cancelled_commissions,
            'commission_amount_sum': float(commission_amount_sum),
            'integrity_issues': integrity_issues,
            'status': integrity_status,
            'check_time': timezone.now().isoformat()
        }
        
        logger.info(f"佣金数据完整性检查完成: {integrity_data}")
        
        return {
            'status': 'success',
            'message': '佣金数据完整性检查完成',
            'data': integrity_data
        }
        
    except Exception as e:
        logger.error(f"检查佣金数据完整性异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def generate_commission_report(self, start_date: datetime, end_date: datetime, agent_id: int = None):
    """
    生成佣金报告
    
    Args:
        start_date: 开始日期
        end_date: 结束日期
        agent_id: 代理商ID，如果为None则生成所有代理商的报告
        
    Returns:
        报告数据
    """
    try:
        logger.info(f"开始生成佣金报告: {start_date} - {end_date}, 代理商{agent_id}")
        
        # 构建查询条件
        query_filter = {
            'create_time__range': [start_date, end_date]
        }
        if agent_id:
            query_filter['agent_id'] = agent_id
        
        # 获取指定时间范围内的佣金数据
        commissions = Commission.objects.filter(**query_filter)
        
        # 按佣金类型统计
        type_stats = commissions.values('commission_type').annotate(
            count=Count('id'),
            total_amount=Sum('commission_amount'),
            avg_amount=Avg('commission_amount'),
            pending_count=Count('id', filter={'status': 'pending'}),
            paid_count=Count('id', filter={'status': 'paid'}),
            cancelled_count=Count('id', filter={'status': 'cancelled'})
        )
        
        # 按日期统计
        daily_stats = commissions.extra(
            select={'date': 'DATE(create_time)'}
        ).values('date').annotate(
            count=Count('id'),
            total_amount=Sum('commission_amount'),
            pending_count=Count('id', filter={'status': 'pending'}),
            paid_count=Count('id', filter={'status': 'paid'})
        ).order_by('date')
        
        # 按代理商统计
        agent_stats = commissions.values('agent__username').annotate(
            count=Count('id'),
            total_amount=Sum('commission_amount'),
            avg_amount=Avg('commission_amount'),
            pending_count=Count('id', filter={'status': 'pending'}),
            paid_count=Count('id', filter={'status': 'paid'})
        ).order_by('-total_amount')
        
        # 按代理商等级统计
        level_stats = commissions.values('agent__level__name').annotate(
            count=Count('id'),
            total_amount=Sum('commission_amount'),
            avg_amount=Avg('commission_amount')
        ).order_by('-total_amount')
        
        # 计算总体统计
        total_stats = commissions.aggregate(
            total_count=Count('id'),
            total_amount=Sum('commission_amount'),
            avg_amount=Avg('commission_amount'),
            pending_count=Count('id', filter={'status': 'pending'}),
            paid_count=Count('id', filter={'status': 'paid'}),
            cancelled_count=Count('id', filter={'status': 'cancelled'})
        )
        
        # 计算佣金率
        commission_rate = (total_stats['total_amount'] or 0) / (total_stats['total_count'] or 1) * 100
        
        report_data = {
            'report_period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'agent_id': agent_id
            },
            'total_stats': {
                'total_count': total_stats['total_count'] or 0,
                'total_amount': float(total_stats['total_amount'] or 0),
                'avg_amount': float(total_stats['avg_amount'] or 0),
                'pending_count': total_stats['pending_count'] or 0,
                'paid_count': total_stats['paid_count'] or 0,
                'cancelled_count': total_stats['cancelled_count'] or 0,
                'commission_rate': round(commission_rate, 2)
            },
            'type_stats': list(type_stats),
            'daily_stats': list(daily_stats),
            'agent_stats': list(agent_stats),
            'level_stats': list(level_stats),
            'generate_time': timezone.now().isoformat()
        }
        
        logger.info(f"佣金报告生成完成: {report_data}")
        
        return {
            'status': 'success',
            'message': '佣金报告生成完成',
            'data': report_data
        }
        
    except Exception as e:
        logger.error(f"生成佣金报告异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def alert_commission_anomalies(self):
    """
    佣金异常告警任务
    
    Returns:
        告警结果
    """
    try:
        logger.info("开始检查佣金异常")
        
        alerts = []
        
        # 检查超时佣金
        timeout_threshold = timezone.now() - timedelta(hours=24)
        timeout_commissions = Commission.objects.filter(
            status='pending',
            create_time__lt=timeout_threshold
        )
        
        if timeout_commissions.exists():
            alerts.append({
                'type': 'timeout_commissions',
                'level': 'warning',
                'message': f'发现{timeout_commissions.count()}个超时未处理的佣金',
                'data': {
                    'count': timeout_commissions.count(),
                    'threshold': timeout_threshold.isoformat()
                }
            })
        
        # 检查异常佣金
        error_commissions = Commission.objects.filter(status='error')
        if error_commissions.exists():
            alerts.append({
                'type': 'error_commissions',
                'level': 'error',
                'message': f'发现{error_commissions.count()}个异常佣金',
                'data': {
                    'count': error_commissions.count()
                }
            })
        
        # 检查佣金金额异常
        today = timezone.now().date()
        today_commissions = Commission.objects.filter(create_time__date=today)
        avg_commission_amount = today_commissions.aggregate(avg=Avg('commission_amount'))['avg'] or Decimal('0.00')
        
        # 检查是否有异常大的佣金
        large_commissions = today_commissions.filter(commission_amount__gt=avg_commission_amount * 10)
        if large_commissions.exists():
            alerts.append({
                'type': 'large_commissions',
                'level': 'warning',
                'message': f'发现{large_commissions.count()}个异常大额佣金',
                'data': {
                    'count': large_commissions.count(),
                    'avg_amount': float(avg_commission_amount),
                    'threshold': float(avg_commission_amount * 10)
                }
            })
        
        # 检查佣金率异常
        recent_commissions = Commission.objects.filter(
            create_time__gte=timezone.now() - timedelta(days=7)
        )
        
        if recent_commissions.exists():
            # 计算佣金率
            total_bet_amount = Bet.objects.filter(
                create_time__gte=timezone.now() - timedelta(days=7)
            ).aggregate(total=Sum('bet_amount'))['total'] or Decimal('0.00')
            
            total_commission_amount = recent_commissions.aggregate(total=Sum('commission_amount'))['total'] or Decimal('0.00')
            
            if total_bet_amount > 0:
                commission_rate = total_commission_amount / total_bet_amount
                
                # 如果佣金率过高或过低，发出告警
                if commission_rate > 0.1:  # 佣金率超过10%
                    alerts.append({
                        'type': 'high_commission_rate',
                        'level': 'warning',
                        'message': f'近期佣金率异常偏高: {commission_rate:.2%}',
                        'data': {
                            'commission_rate': commission_rate,
                            'total_bet_amount': float(total_bet_amount),
                            'total_commission_amount': float(total_commission_amount)
                        }
                    })
                elif commission_rate < 0.01:  # 佣金率低于1%
                    alerts.append({
                        'type': 'low_commission_rate',
                        'level': 'warning',
                        'message': f'近期佣金率异常偏低: {commission_rate:.2%}',
                        'data': {
                            'commission_rate': commission_rate,
                            'total_bet_amount': float(total_bet_amount),
                            'total_commission_amount': float(total_commission_amount)
                        }
                    })
        
        # 检查代理商佣金异常
        agent_commission_stats = Agent.objects.annotate(
            commission_count=Count('commission'),
            commission_amount=Sum('commission__commission_amount'),
            pending_count=Count('commission', filter={'commission__status': 'pending'})
        ).filter(commission_count__gt=0)
        
        for agent_stat in agent_commission_stats:
            if agent_stat.pending_count > 10:  # 待处理佣金超过10个
                alerts.append({
                    'type': 'agent_pending_commissions',
                    'level': 'warning',
                    'message': f'代理商{agent_stat.agent_name}待处理佣金过多: {agent_stat.pending_count}个',
                    'data': {
                        'agent_id': agent_stat.id,
                        'agent_name': agent_stat.agent_name,
                        'pending_count': agent_stat.pending_count
                    }
                })
        
        alert_data = {
            'timestamp': timezone.now().isoformat(),
            'alerts': alerts,
            'alert_count': len(alerts),
            'status': 'healthy' if not alerts else 'warning'
        }
        
        logger.info(f"佣金异常检查完成: {alert_data}")
        
        return {
            'status': 'success',
            'message': '佣金异常检查完成',
            'data': alert_data
        }
        
    except Exception as e:
        logger.error(f"佣金异常告警任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def cleanup_commission_data(self, days: int = 90):
    """
    清理佣金数据任务
    
    Args:
        days: 保留天数
        
    Returns:
        清理结果
    """
    try:
        logger.info(f"开始清理佣金数据: 保留{days}天")
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # 清理过期的佣金记录
        expired_commissions = Commission.objects.filter(
            create_time__lt=cutoff_date,
            status__in=['paid', 'cancelled']
        )
        
        expired_count = expired_commissions.count()
        
        # 执行清理
        if expired_count > 0:
            expired_commissions.delete()
        
        cleanup_data = {
            'cutoff_date': cutoff_date.isoformat(),
            'expired_commissions': expired_count,
            'cleanup_time': timezone.now().isoformat()
        }
        
        logger.info(f"佣金数据清理完成: {cleanup_data}")
        
        return {
            'status': 'success',
            'message': '佣金数据清理完成',
            'data': cleanup_data
        }
        
    except Exception as e:
        logger.error(f"清理佣金数据任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def monitor_agent_performance(self, agent_id: int = None):
    """
    监控代理商业绩
    
    Args:
        agent_id: 代理商ID，如果为None则监控所有代理商
        
    Returns:
        监控结果
    """
    try:
        logger.info(f"开始监控代理商业绩: 代理商{agent_id}")
        
        # 构建查询条件
        query_filter = {}
        if agent_id:
            query_filter['id'] = agent_id
        
        # 获取代理商
        agents = Agent.objects.filter(**query_filter, is_active=True)
        
        performance_data = []
        
        for agent in agents:
            # 统计代理商业绩
            today = timezone.now().date()
            week_ago = today - timedelta(days=7)
            month_ago = today - timedelta(days=30)
            
            # 今日业绩
            today_stats = Commission.objects.filter(
                agent=agent,
                create_time__date=today
            ).aggregate(
                count=Count('id'),
                amount=Sum('commission_amount')
            )
            
            # 本周业绩
            week_stats = Commission.objects.filter(
                agent=agent,
                create_time__date__gte=week_ago
            ).aggregate(
                count=Count('id'),
                amount=Sum('commission_amount')
            )
            
            # 本月业绩
            month_stats = Commission.objects.filter(
                agent=agent,
                create_time__date__gte=month_ago
            ).aggregate(
                count=Count('id'),
                amount=Sum('commission_amount')
            )
            
            # 总业绩
            total_stats = Commission.objects.filter(
                agent=agent
            ).aggregate(
                count=Count('id'),
                amount=Sum('commission_amount')
            )
            
            performance_data.append({
                'agent_id': agent.id,
                'agent_name': agent.agent_name,
                'level': agent.level.name if agent.level else 'N/A',
                'today_stats': {
                    'count': today_stats['count'] or 0,
                    'amount': float(today_stats['amount'] or 0)
                },
                'week_stats': {
                    'count': week_stats['count'] or 0,
                    'amount': float(week_stats['amount'] or 0)
                },
                'month_stats': {
                    'count': month_stats['count'] or 0,
                    'amount': float(month_stats['amount'] or 0)
                },
                'total_stats': {
                    'count': total_stats['count'] or 0,
                    'amount': float(total_stats['amount'] or 0)
                }
            })
        
        logger.info(f"代理商业绩监控完成: {len(performance_data)}个代理商")
        
        return {
            'status': 'success',
            'message': '代理商业绩监控完成',
            'data': {
                'performance_data': performance_data,
                'monitor_time': timezone.now().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"监控代理商业绩异常: {e}")
        raise self.retry(exc=e)
