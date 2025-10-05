"""
开奖任务实现
"""
from celery import shared_task
from django.utils import timezone
from django.db import transaction
from decimal import Decimal
import logging
import requests
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from apps.betting.models import Bet, BetSelection, Order
from apps.users.models import User
from apps.payments.balance_service import BalanceService
from apps.agents.settlement import CommissionSettlementService

logger = logging.getLogger('lottery_django.tasks')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def fetch_lottery_data(self, lottery_type: str, draw_number: str):
    """
    获取开奖数据任务
    
    Args:
        lottery_type: 彩票类型 (ssc, fc3d, pl3, pl5等)
        draw_number: 期号
        
    Returns:
        开奖数据
    """
    try:
        logger.info(f"开始获取开奖数据: {lottery_type}, {draw_number}")
        
        # 模拟从外部API获取开奖数据
        # 实际应用中应该调用真实的彩票数据API
        lottery_data = _fetch_lottery_data_from_api(lottery_type, draw_number)
        
        if lottery_data:
            logger.info(f"开奖数据获取成功: {lottery_data}")
            return {
                'status': 'success',
                'message': '开奖数据获取成功',
                'data': lottery_data
            }
        else:
            logger.error(f"开奖数据获取失败: {lottery_type}, {draw_number}")
            raise Exception("开奖数据获取失败")
            
    except Exception as e:
        logger.error(f"获取开奖数据任务异常: {e}")
        raise self.retry(exc=e)


def _fetch_lottery_data_from_api(lottery_type: str, draw_number: str) -> Optional[Dict[str, Any]]:
    """
    从外部API获取开奖数据
    
    Args:
        lottery_type: 彩票类型
        draw_number: 期号
        
    Returns:
        开奖数据
    """
    try:
        # 模拟API调用
        # 实际应用中应该调用真实的彩票数据API
        mock_data = {
            'ssc': {
                'draw_number': draw_number,
                'winning_numbers': ['1', '2', '3', '4', '5'],
                'draw_time': timezone.now().isoformat(),
                'status': 'completed'
            },
            'fc3d': {
                'draw_number': draw_number,
                'winning_numbers': ['1', '2', '3'],
                'draw_time': timezone.now().isoformat(),
                'status': 'completed'
            },
            'pl3': {
                'draw_number': draw_number,
                'winning_numbers': ['1', '2', '3'],
                'draw_time': timezone.now().isoformat(),
                'status': 'completed'
            },
            'pl5': {
                'draw_number': draw_number,
                'winning_numbers': ['1', '2', '3', '4', '5'],
                'draw_time': timezone.now().isoformat(),
                'status': 'completed'
            }
        }
        
        return mock_data.get(lottery_type)
        
    except Exception as e:
        logger.error(f"从API获取开奖数据失败: {e}")
        return None


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_lottery_results(self, lottery_type: str, draw_number: str, winning_numbers: List[str]):
    """
    计算开奖结果任务
    
    Args:
        lottery_type: 彩票类型
        draw_number: 期号
        winning_numbers: 中奖号码
        
    Returns:
        计算结果
    """
    try:
        logger.info(f"开始计算开奖结果: {lottery_type}, {draw_number}, {winning_numbers}")
        
        with transaction.atomic():
            # 获取该期号的所有投注
            bets = Bet.objects.filter(
                lottery_type=lottery_type,
                draw_number=draw_number,
                status='pending'
            ).select_related('user')
            
            total_bets = bets.count()
            winning_bets = 0
            total_payout = Decimal('0.00')
            
            results = []
            
            for bet in bets:
                # 计算单个投注的结果
                bet_result = _calculate_single_bet_result(bet, winning_numbers)
                
                if bet_result['is_winner']:
                    winning_bets += 1
                    total_payout += bet_result['payout']
                    
                    # 更新投注状态
                    bet.status = 'won'
                    bet.winning_amount = bet_result['payout']
                    bet.save(update_fields=['status', 'winning_amount'])
                    
                    # 发放奖金
                    _distribute_winnings(bet.user, bet_result['payout'], bet.id)
                    
                else:
                    # 更新投注状态为未中奖
                    bet.status = 'lost'
                    bet.save(update_fields=['status'])
                
                results.append({
                    'bet_id': str(bet.id),
                    'user_id': bet.user.id,
                    'is_winner': bet_result['is_winner'],
                    'payout': float(bet_result['payout']),
                    'winning_type': bet_result.get('winning_type', '')
                })
            
            logger.info(f"开奖结果计算完成: 总投注{total_bets}注, 中奖{winning_bets}注, 总奖金{total_payout}")
            
            return {
                'status': 'success',
                'message': '开奖结果计算完成',
                'data': {
                    'lottery_type': lottery_type,
                    'draw_number': draw_number,
                    'winning_numbers': winning_numbers,
                    'total_bets': total_bets,
                    'winning_bets': winning_bets,
                    'total_payout': float(total_payout),
                    'results': results
                }
            }
            
    except Exception as e:
        logger.error(f"计算开奖结果任务异常: {e}")
        raise self.retry(exc=e)


def _calculate_single_bet_result(bet: Bet, winning_numbers: List[str]) -> Dict[str, Any]:
    """
    计算单个投注的结果
    
    Args:
        bet: 投注对象
        winning_numbers: 中奖号码
        
    Returns:
        投注结果
    """
    try:
        # 获取投注选择
        selections = BetSelection.objects.filter(bet=bet)
        
        total_odds = Decimal('1.00')
        is_winner = True
        winning_type = ''
        
        for selection in selections:
            # 检查选择是否中奖
            selection_result = _check_selection_result(selection, winning_numbers)
            
            if not selection_result['is_winner']:
                is_winner = False
                break
            
            total_odds *= selection.odds
            winning_type = selection_result.get('winning_type', '')
        
        if is_winner:
            payout = bet.bet_amount * total_odds
            return {
                'is_winner': True,
                'payout': payout,
                'winning_type': winning_type,
                'odds': total_odds
            }
        else:
            return {
                'is_winner': False,
                'payout': Decimal('0.00'),
                'winning_type': '',
                'odds': Decimal('0.00')
            }
            
    except Exception as e:
        logger.error(f"计算单个投注结果失败: {e}")
        return {
            'is_winner': False,
            'payout': Decimal('0.00'),
            'winning_type': '',
            'odds': Decimal('0.00')
        }


def _check_selection_result(selection: BetSelection, winning_numbers: List[str]) -> Dict[str, Any]:
    """
    检查投注选择是否中奖
    
    Args:
        selection: 投注选择
        winning_numbers: 中奖号码
        
    Returns:
        选择结果
    """
    try:
        # 根据投注类型检查中奖情况
        bet_type = selection.bet_type
        
        if bet_type == 'direct':
            # 直选：号码完全匹配
            selected_numbers = selection.selection_data.get('numbers', [])
            if selected_numbers == winning_numbers:
                return {'is_winner': True, 'winning_type': 'direct'}
        
        elif bet_type == 'group':
            # 组选：号码相同但顺序不同
            selected_numbers = selection.selection_data.get('numbers', [])
            if sorted(selected_numbers) == sorted(winning_numbers):
                return {'is_winner': True, 'winning_type': 'group'}
        
        elif bet_type == 'sum':
            # 和值：号码之和相同
            selected_sum = selection.selection_data.get('sum', 0)
            actual_sum = sum(int(num) for num in winning_numbers)
            if selected_sum == actual_sum:
                return {'is_winner': True, 'winning_type': 'sum'}
        
        elif bet_type == 'span':
            # 跨度：最大号码减最小号码
            selected_span = selection.selection_data.get('span', 0)
            actual_span = max(int(num) for num in winning_numbers) - min(int(num) for num in winning_numbers)
            if selected_span == actual_span:
                return {'is_winner': True, 'winning_type': 'span'}
        
        elif bet_type == 'size':
            # 大小：大于等于5为大，小于5为小
            selected_size = selection.selection_data.get('size', '')
            actual_size = 'big' if int(winning_numbers[0]) >= 5 else 'small'
            if selected_size == actual_size:
                return {'is_winner': True, 'winning_type': 'size'}
        
        elif bet_type == 'odd_even':
            # 奇偶：奇数或偶数
            selected_parity = selection.selection_data.get('parity', '')
            actual_parity = 'odd' if int(winning_numbers[0]) % 2 == 1 else 'even'
            if selected_parity == actual_parity:
                return {'is_winner': True, 'winning_type': 'odd_even'}
        
        return {'is_winner': False, 'winning_type': ''}
        
    except Exception as e:
        logger.error(f"检查投注选择结果失败: {e}")
        return {'is_winner': False, 'winning_type': ''}


def _distribute_winnings(user: User, amount: Decimal, bet_id: int):
    """
    发放奖金
    
    Args:
        user: 用户对象
        amount: 奖金金额
        bet_id: 投注ID
    """
    try:
        balance_service = BalanceService()
        
        result = balance_service.add_balance(
            user=user,
            amount=amount,
            balance_type='available',
            flow_type='winning',
            related_id=str(bet_id),
            related_type='bet_winning',
            remark=f'投注中奖奖金: {bet_id}'
        )
        
        if result['success']:
            logger.info(f"奖金发放成功: 用户{user.username}, 金额{amount}, 投注{bet_id}")
        else:
            logger.error(f"奖金发放失败: {result['error_message']}")
            
    except Exception as e:
        logger.error(f"发放奖金失败: {e}")


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def distribute_commissions(self, lottery_type: str, draw_number: str, total_payout: Decimal):
    """
    分配佣金任务
    
    Args:
        lottery_type: 彩票类型
        draw_number: 期号
        total_payout: 总奖金
        
    Returns:
        分配结果
    """
    try:
        logger.info(f"开始分配佣金: {lottery_type}, {draw_number}, {total_payout}")
        
        # 获取该期号的所有中奖投注
        winning_bets = Bet.objects.filter(
            lottery_type=lottery_type,
            draw_number=draw_number,
            status='won'
        ).select_related('user')
        
        settlement_service = CommissionSettlementService()
        total_commission = Decimal('0.00')
        
        for bet in winning_bets:
            # 计算用户代理商的佣金
            if hasattr(bet.user, 'agent') and bet.user.agent:
                agent = bet.user.agent
                
                # 计算中奖佣金
                commission_data = {
                    'commission_type': 'winning',
                    'amount': bet.winning_amount,
                    'rate': Decimal('0.01'),  # 1%佣金率
                    'base_amount': bet.winning_amount,
                    'related_id': str(bet.id),
                    'related_type': 'bet_winning',
                    'related_user': bet.user,
                    'remark': f'中奖佣金: {lottery_type} {draw_number}'
                }
                
                result = settlement_service.create_commission_record(agent, commission_data)
                
                if result['success']:
                    total_commission += commission_data['amount'] * commission_data['rate']
                    logger.info(f"佣金记录创建成功: 代理商{agent.agent_name}, 金额{commission_data['amount']}")
                else:
                    logger.error(f"佣金记录创建失败: {result['error_message']}")
        
        logger.info(f"佣金分配完成: 总佣金{total_commission}")
        
        return {
            'status': 'success',
            'message': '佣金分配完成',
            'data': {
                'lottery_type': lottery_type,
                'draw_number': draw_number,
                'total_payout': float(total_payout),
                'total_commission': float(total_commission)
            }
        }
        
    except Exception as e:
        logger.error(f"分配佣金任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_lottery_notifications(self, lottery_type: str, draw_number: str, winning_numbers: List[str], results: List[Dict[str, Any]]):
    """
    发送开奖通知任务
    
    Args:
        lottery_type: 彩票类型
        draw_number: 期号
        winning_numbers: 中奖号码
        results: 开奖结果
        
    Returns:
        通知结果
    """
    try:
        logger.info(f"开始发送开奖通知: {lottery_type}, {draw_number}")
        
        from apps.tasks.notifications import send_notification, send_batch_notifications
        
        notifications = []
        
        # 为中奖用户发送通知
        for result in results:
            if result['is_winner']:
                notification = {
                    'user_id': result['user_id'],
                    'type': 'lottery_winning',
                    'content': f'恭喜您中奖！{lottery_type}第{draw_number}期，中奖号码：{" ".join(winning_numbers)}，奖金：{result["payout"]}元',
                    'data': {
                        'lottery_type': lottery_type,
                        'draw_number': draw_number,
                        'winning_numbers': winning_numbers,
                        'payout': result['payout'],
                        'winning_type': result.get('winning_type', '')
                    }
                }
                notifications.append(notification)
        
        # 批量发送通知
        if notifications:
            result = send_batch_notifications.delay(notifications)
            logger.info(f"开奖通知发送成功: {len(notifications)}条")
        
        # 发送系统公告
        announcement_content = f'{lottery_type.upper()}第{draw_number}期开奖结果：{" ".join(winning_numbers)}'
        send_system_announcement.delay(
            f'{lottery_type.upper()}开奖公告',
            announcement_content
        )
        
        return {
            'status': 'success',
            'message': '开奖通知发送完成',
            'data': {
                'lottery_type': lottery_type,
                'draw_number': draw_number,
                'notification_count': len(notifications)
            }
        }
        
    except Exception as e:
        logger.error(f"发送开奖通知任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def update_lottery_statistics(self, lottery_type: str, draw_number: str, results: Dict[str, Any]):
    """
    更新开奖统计任务
    
    Args:
        lottery_type: 彩票类型
        draw_number: 期号
        results: 开奖结果
        
    Returns:
        统计结果
    """
    try:
        logger.info(f"开始更新开奖统计: {lottery_type}, {draw_number}")
        
        # 更新彩票统计信息
        # 这里可以更新各种统计指标，如：
        # - 总投注金额
        # - 中奖率
        # - 平均奖金
        # - 热门号码统计等
        
        statistics = {
            'lottery_type': lottery_type,
            'draw_number': draw_number,
            'total_bets': results['total_bets'],
            'winning_bets': results['winning_bets'],
            'winning_rate': results['winning_bets'] / results['total_bets'] if results['total_bets'] > 0 else 0,
            'total_payout': results['total_payout'],
            'average_payout': results['total_payout'] / results['winning_bets'] if results['winning_bets'] > 0 else 0,
            'update_time': timezone.now().isoformat()
        }
        
        logger.info(f"开奖统计更新完成: {statistics}")
        
        return {
            'status': 'success',
            'message': '开奖统计更新完成',
            'data': statistics
        }
        
    except Exception as e:
        logger.error(f"更新开奖统计任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_lottery_draw(self, lottery_type: str, draw_number: str):
    """
    处理开奖流程任务（主任务）
    
    Args:
        lottery_type: 彩票类型
        draw_number: 期号
        
    Returns:
        处理结果
    """
    try:
        logger.info(f"开始处理开奖流程: {lottery_type}, {draw_number}")
        
        # 1. 获取开奖数据
        lottery_data_result = fetch_lottery_data.delay(lottery_type, draw_number)
        lottery_data = lottery_data_result.get()
        
        if not lottery_data['status'] == 'success':
            raise Exception(f"获取开奖数据失败: {lottery_data['message']}")
        
        winning_numbers = lottery_data['data']['winning_numbers']
        
        # 2. 计算开奖结果
        results_result = calculate_lottery_results.delay(lottery_type, draw_number, winning_numbers)
        results = results_result.get()
        
        if not results['status'] == 'success':
            raise Exception(f"计算开奖结果失败: {results['message']}")
        
        # 3. 分配佣金
        commission_result = distribute_commissions.delay(
            lottery_type, 
            draw_number, 
            Decimal(str(results['data']['total_payout']))
        )
        commission_result.get()
        
        # 4. 发送通知
        notification_result = send_lottery_notifications.delay(
            lottery_type,
            draw_number,
            winning_numbers,
            results['data']['results']
        )
        notification_result.get()
        
        # 5. 更新统计
        statistics_result = update_lottery_statistics.delay(
            lottery_type,
            draw_number,
            results['data']
        )
        statistics_result.get()
        
        logger.info(f"开奖流程处理完成: {lottery_type}, {draw_number}")
        
        return {
            'status': 'success',
            'message': '开奖流程处理完成',
            'data': {
                'lottery_type': lottery_type,
                'draw_number': draw_number,
                'winning_numbers': winning_numbers,
                'total_bets': results['data']['total_bets'],
                'winning_bets': results['data']['winning_bets'],
                'total_payout': results['data']['total_payout']
            }
        }
        
    except Exception as e:
        logger.error(f"处理开奖流程任务异常: {e}")
        raise self.retry(exc=e)
