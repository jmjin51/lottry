"""
机器人任务实现
"""
from celery import shared_task
from django.utils import timezone
from django.db import transaction, models
from decimal import Decimal
import logging
import random
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from apps.users.models import User
from apps.betting.models import Bet, BetSelection, BetType
from apps.sports.models import FootballMatch, BasketballMatch
from apps.payments.balance_service import BalanceService

logger = logging.getLogger('lottery_django.tasks')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def robot_betting_task(self, robot_id: int, lottery_type: str, draw_number: str, betting_strategy: Dict[str, Any]):
    """
    机器人投注任务
    
    Args:
        robot_id: 机器人ID
        lottery_type: 彩票类型
        draw_number: 期号
        betting_strategy: 投注策略
        
    Returns:
        投注结果
    """
    try:
        logger.info(f"开始机器人投注: 机器人{robot_id}, 彩票类型{lottery_type}, 期号{draw_number}")
        
        with transaction.atomic():
            # 获取机器人用户
            robot_user = User.objects.get(id=robot_id)
            
            if not robot_user.is_active:
                logger.warning(f"机器人用户未激活: {robot_id}")
                return {
                    'status': 'warning',
                    'message': '机器人用户未激活',
                    'data': None
                }
            
            # 检查机器人余额
            balance_service = BalanceService()
            balance_info = balance_service.get_user_balance(robot_user)
            
            if balance_info['available_balance'] < betting_strategy.get('min_bet_amount', Decimal('10.00')):
                logger.warning(f"机器人余额不足: {robot_id}, 余额{balance_info['available_balance']}")
                return {
                    'status': 'warning',
                    'message': '机器人余额不足',
                    'data': None
                }
            
            # 根据策略生成投注
            bets = _generate_robot_bets(robot_user, lottery_type, draw_number, betting_strategy)
            
            if not bets:
                logger.warning(f"未生成有效投注: 机器人{robot_id}")
                return {
                    'status': 'warning',
                    'message': '未生成有效投注',
                    'data': None
                }
            
            # 执行投注
            successful_bets = []
            total_amount = Decimal('0.00')
            
            for bet_data in bets:
                try:
                    # 创建投注记录
                    bet = Bet.objects.create(
                        user=robot_user,
                        lottery_type=lottery_type,
                        draw_number=draw_number,
                        bet_type=bet_data['bet_type'],
                        bet_amount=bet_data['bet_amount'],
                        status='pending',
                        create_time=timezone.now(),
                        remark=f'机器人投注: {betting_strategy.get("strategy_name", "默认策略")}'
                    )
                    
                    # 创建投注选择
                    for selection_data in bet_data['selections']:
                        BetSelection.objects.create(
                            bet=bet,
                            bet_type=selection_data['bet_type'],
                            selection_data=selection_data['selection_data'],
                            odds=selection_data['odds']
                        )
                    
                    # 扣除余额
                    result = balance_service.subtract_balance(
                        user=robot_user,
                        amount=bet_data['bet_amount'],
                        balance_type='available',
                        flow_type='betting',
                        related_id=str(bet.id),
                        related_type='robot_bet',
                        remark=f'机器人投注: {bet.id}'
                    )
                    
                    if result['success']:
                        successful_bets.append(bet.id)
                        total_amount += bet_data['bet_amount']
                        logger.info(f"机器人投注成功: 机器人{robot_id}, 投注{bet.id}, 金额{bet_data['bet_amount']}")
                    else:
                        logger.error(f"机器人投注失败: {result['error_message']}")
                        bet.delete()  # 删除失败的投注记录
                        
                except Exception as e:
                    logger.error(f"机器人投注异常: {e}")
                    continue
            
            logger.info(f"机器人投注完成: 机器人{robot_id}, 成功{len(successful_bets)}注, 总金额{total_amount}")
            
            return {
                'status': 'success',
                'message': '机器人投注完成',
                'data': {
                    'robot_id': robot_id,
                    'lottery_type': lottery_type,
                    'draw_number': draw_number,
                    'successful_bets': successful_bets,
                    'total_amount': float(total_amount),
                    'bet_count': len(successful_bets)
                }
            }
            
    except Exception as e:
        logger.error(f"机器人投注任务异常: {e}")
        raise self.retry(exc=e)


def _generate_robot_bets(robot_user: User, lottery_type: str, draw_number: str, betting_strategy: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    根据策略生成机器人投注
    
    Args:
        robot_user: 机器人用户
        lottery_type: 彩票类型
        draw_number: 期号
        betting_strategy: 投注策略
        
    Returns:
        投注数据列表
    """
    try:
        strategy_type = betting_strategy.get('strategy_type', 'random')
        bet_count = betting_strategy.get('bet_count', 1)
        bet_amount = betting_strategy.get('bet_amount', Decimal('10.00'))
        min_bet_amount = betting_strategy.get('min_bet_amount', Decimal('1.00'))
        max_bet_amount = betting_strategy.get('max_bet_amount', Decimal('100.00'))
        
        bets = []
        
        if strategy_type == 'random':
            # 随机投注策略
            bets = _generate_random_bets(lottery_type, bet_count, bet_amount, min_bet_amount, max_bet_amount)
        elif strategy_type == 'pattern':
            # 模式投注策略
            bets = _generate_pattern_bets(lottery_type, betting_strategy, bet_count, bet_amount)
        elif strategy_type == 'trend':
            # 趋势投注策略
            bets = _generate_trend_bets(lottery_type, betting_strategy, bet_count, bet_amount)
        elif strategy_type == 'hot_numbers':
            # 热门号码投注策略
            bets = _generate_hot_number_bets(lottery_type, betting_strategy, bet_count, bet_amount)
        else:
            # 默认随机策略
            bets = _generate_random_bets(lottery_type, bet_count, bet_amount, min_bet_amount, max_bet_amount)
        
        return bets
        
    except Exception as e:
        logger.error(f"生成机器人投注失败: {e}")
        return []


def _generate_random_bets(lottery_type: str, bet_count: int, bet_amount: Decimal, min_bet_amount: Decimal, max_bet_amount: Decimal) -> List[Dict[str, Any]]:
    """
    生成随机投注
    
    Args:
        lottery_type: 彩票类型
        bet_count: 投注数量
        bet_amount: 投注金额
        min_bet_amount: 最小投注金额
        max_bet_amount: 最大投注金额
        
    Returns:
        投注数据列表
    """
    bets = []
    
    for _ in range(bet_count):
        # 随机投注金额
        amount = Decimal(str(random.uniform(float(min_bet_amount), float(max_bet_amount))))
        amount = amount.quantize(Decimal('0.01'))
        
        # 根据彩票类型生成投注
        if lottery_type == 'ssc':
            # 时时彩随机投注
            bet_data = {
                'bet_type': 'direct',
                'bet_amount': amount,
                'selections': [{
                    'bet_type': 'direct',
                    'selection_data': {
                        'numbers': [str(random.randint(0, 9)) for _ in range(5)]
                    },
                    'odds': Decimal('1000.00')
                }]
            }
        elif lottery_type == 'fc3d':
            # 福彩3D随机投注
            bet_data = {
                'bet_type': 'direct',
                'bet_amount': amount,
                'selections': [{
                    'bet_type': 'direct',
                    'selection_data': {
                        'numbers': [str(random.randint(0, 9)) for _ in range(3)]
                    },
                    'odds': Decimal('1000.00')
                }]
            }
        elif lottery_type == 'pl3':
            # 排列3随机投注
            bet_data = {
                'bet_type': 'direct',
                'bet_amount': amount,
                'selections': [{
                    'bet_type': 'direct',
                    'selection_data': {
                        'numbers': [str(random.randint(0, 9)) for _ in range(3)]
                    },
                    'odds': Decimal('1000.00')
                }]
            }
        elif lottery_type == 'pl5':
            # 排列5随机投注
            bet_data = {
                'bet_type': 'direct',
                'bet_amount': amount,
                'selections': [{
                    'bet_type': 'direct',
                    'selection_data': {
                        'numbers': [str(random.randint(0, 9)) for _ in range(5)]
                    },
                    'odds': Decimal('100000.00')
                }]
            }
        else:
            continue
        
        bets.append(bet_data)
    
    return bets


def _generate_pattern_bets(lottery_type: str, betting_strategy: Dict[str, Any], bet_count: int, bet_amount: Decimal) -> List[Dict[str, Any]]:
    """
    生成模式投注
    
    Args:
        lottery_type: 彩票类型
        betting_strategy: 投注策略
        bet_count: 投注数量
        bet_amount: 投注金额
        
    Returns:
        投注数据列表
    """
    bets = []
    patterns = betting_strategy.get('patterns', [])
    
    for pattern in patterns:
        pattern_type = pattern.get('type', 'sequence')
        pattern_data = pattern.get('data', [])
        
        if pattern_type == 'sequence':
            # 序列模式
            for i in range(bet_count):
                bet_data = {
                    'bet_type': 'direct',
                    'bet_amount': bet_amount,
                    'selections': [{
                        'bet_type': 'direct',
                        'selection_data': {
                            'numbers': pattern_data
                        },
                        'odds': Decimal('1000.00')
                    }]
                }
                bets.append(bet_data)
        elif pattern_type == 'repeat':
            # 重复模式
            for i in range(bet_count):
                bet_data = {
                    'bet_type': 'direct',
                    'bet_amount': bet_amount,
                    'selections': [{
                        'bet_type': 'direct',
                        'selection_data': {
                            'numbers': [pattern_data[0]] * len(pattern_data)
                        },
                        'odds': Decimal('1000.00')
                    }]
                }
                bets.append(bet_data)
    
    return bets


def _generate_trend_bets(lottery_type: str, betting_strategy: Dict[str, Any], bet_count: int, bet_amount: Decimal) -> List[Dict[str, Any]]:
    """
    生成趋势投注
    
    Args:
        lottery_type: 彩票类型
        betting_strategy: 投注策略
        bet_count: 投注数量
        bet_amount: 投注金额
        
    Returns:
        投注数据列表
    """
    bets = []
    trend_data = betting_strategy.get('trend_data', {})
    
    # 分析历史数据趋势
    hot_numbers = trend_data.get('hot_numbers', [])
    cold_numbers = trend_data.get('cold_numbers', [])
    
    for i in range(bet_count):
        if hot_numbers:
            # 投注热门号码
            bet_data = {
                'bet_type': 'direct',
                'bet_amount': bet_amount,
                'selections': [{
                    'bet_type': 'direct',
                    'selection_data': {
                        'numbers': hot_numbers[:5] if lottery_type == 'ssc' else hot_numbers[:3]
                    },
                    'odds': Decimal('1000.00')
                }]
            }
        else:
            # 随机投注
            bet_data = {
                'bet_type': 'direct',
                'bet_amount': bet_amount,
                'selections': [{
                    'bet_type': 'direct',
                    'selection_data': {
                        'numbers': [str(random.randint(0, 9)) for _ in range(5 if lottery_type == 'ssc' else 3)]
                    },
                    'odds': Decimal('1000.00')
                }]
            }
        
        bets.append(bet_data)
    
    return bets


def _generate_hot_number_bets(lottery_type: str, betting_strategy: Dict[str, Any], bet_count: int, bet_amount: Decimal) -> List[Dict[str, Any]]:
    """
    生成热门号码投注
    
    Args:
        lottery_type: 彩票类型
        betting_strategy: 投注策略
        bet_count: 投注数量
        bet_amount: 投注金额
        
    Returns:
        投注数据列表
    """
    bets = []
    hot_numbers = betting_strategy.get('hot_numbers', [])
    
    if not hot_numbers:
        # 如果没有热门号码数据，使用随机生成
        hot_numbers = [str(random.randint(0, 9)) for _ in range(10)]
    
    for i in range(bet_count):
        # 从热门号码中选择
        selected_numbers = random.sample(hot_numbers, min(5 if lottery_type == 'ssc' else 3, len(hot_numbers)))
        
        bet_data = {
            'bet_type': 'direct',
            'bet_amount': bet_amount,
            'selections': [{
                'bet_type': 'direct',
                'selection_data': {
                    'numbers': selected_numbers
                },
                'odds': Decimal('1000.00')
            }]
        }
        
        bets.append(bet_data)
    
    return bets


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def robot_follow_task(self, robot_id: int, target_user_id: int, follow_strategy: Dict[str, Any]):
    """
    机器人跟单任务
    
    Args:
        robot_id: 机器人ID
        target_user_id: 目标用户ID
        follow_strategy: 跟单策略
        
    Returns:
        跟单结果
    """
    try:
        logger.info(f"开始机器人跟单: 机器人{robot_id}, 目标用户{target_user_id}")
        
        with transaction.atomic():
            # 获取机器人用户和目标用户
            robot_user = User.objects.get(id=robot_id)
            target_user = User.objects.get(id=target_user_id)
            
            if not robot_user.is_active or not target_user.is_active:
                logger.warning(f"用户未激活: 机器人{robot_id}, 目标用户{target_user_id}")
                return {
                    'status': 'warning',
                    'message': '用户未激活',
                    'data': None
                }
            
            # 获取目标用户的最近投注
            recent_bets = Bet.objects.filter(
                user=target_user,
                create_time__gte=timezone.now() - timedelta(hours=follow_strategy.get('follow_hours', 24))
            ).order_by('-create_time')[:follow_strategy.get('max_follow_bets', 10)]
            
            if not recent_bets:
                logger.info(f"目标用户无最近投注: {target_user_id}")
                return {
                    'status': 'info',
                    'message': '目标用户无最近投注',
                    'data': None
                }
            
            # 执行跟单
            follow_bets = []
            total_amount = Decimal('0.00')
            
            for bet in recent_bets:
                try:
                    # 计算跟单金额
                    follow_amount = _calculate_follow_amount(bet.bet_amount, follow_strategy)
                    
                    # 检查机器人余额
                    balance_service = BalanceService()
                    balance_info = balance_service.get_user_balance(robot_user)
                    
                    if balance_info['available_balance'] < follow_amount:
                        logger.warning(f"机器人余额不足: {robot_id}, 余额{balance_info['available_balance']}")
                        continue
                    
                    # 创建跟单投注
                    follow_bet = Bet.objects.create(
                        user=robot_user,
                        lottery_type=bet.lottery_type,
                        draw_number=bet.draw_number,
                        bet_type=bet.bet_type,
                        bet_amount=follow_amount,
                        status='pending',
                        create_time=timezone.now(),
                        remark=f'机器人跟单: 目标用户{target_user_id}, 原投注{bet.id}'
                    )
                    
                    # 复制投注选择
                    for selection in bet.betselection_set.all():
                        BetSelection.objects.create(
                            bet=follow_bet,
                            bet_type=selection.bet_type,
                            selection_data=selection.selection_data,
                            odds=selection.odds
                        )
                    
                    # 扣除余额
                    result = balance_service.subtract_balance(
                        user=robot_user,
                        amount=follow_amount,
                        balance_type='available',
                        flow_type='betting',
                        related_id=str(follow_bet.id),
                        related_type='robot_follow',
                        remark=f'机器人跟单: {follow_bet.id}'
                    )
                    
                    if result['success']:
                        follow_bets.append(follow_bet.id)
                        total_amount += follow_amount
                        logger.info(f"机器人跟单成功: 机器人{robot_id}, 跟单{follow_bet.id}, 金额{follow_amount}")
                    else:
                        logger.error(f"机器人跟单失败: {result['error_message']}")
                        follow_bet.delete()
                        
                except Exception as e:
                    logger.error(f"机器人跟单异常: {e}")
                    continue
            
            logger.info(f"机器人跟单完成: 机器人{robot_id}, 跟单{len(follow_bets)}注, 总金额{total_amount}")
            
            return {
                'status': 'success',
                'message': '机器人跟单完成',
                'data': {
                    'robot_id': robot_id,
                    'target_user_id': target_user_id,
                    'follow_bets': follow_bets,
                    'total_amount': float(total_amount),
                    'follow_count': len(follow_bets)
                }
            }
            
    except Exception as e:
        logger.error(f"机器人跟单任务异常: {e}")
        raise self.retry(exc=e)


def _calculate_follow_amount(original_amount: Decimal, follow_strategy: Dict[str, Any]) -> Decimal:
    """
    计算跟单金额
    
    Args:
        original_amount: 原始投注金额
        follow_strategy: 跟单策略
        
    Returns:
        跟单金额
    """
    follow_type = follow_strategy.get('follow_type', 'percentage')
    
    if follow_type == 'percentage':
        # 按百分比跟单
        percentage = follow_strategy.get('follow_percentage', 0.5)
        return original_amount * Decimal(str(percentage))
    elif follow_type == 'fixed':
        # 固定金额跟单
        fixed_amount = follow_strategy.get('follow_amount', Decimal('10.00'))
        return min(fixed_amount, original_amount)
    elif follow_type == 'range':
        # 范围跟单
        min_amount = follow_strategy.get('min_follow_amount', Decimal('1.00'))
        max_amount = follow_strategy.get('max_follow_amount', Decimal('100.00'))
        return min(max(original_amount, min_amount), max_amount)
    else:
        # 默认按百分比跟单
        return original_amount * Decimal('0.5')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def robot_analysis_task(self, lottery_type: str, analysis_type: str, analysis_params: Dict[str, Any]):
    """
    机器人分析任务
    
    Args:
        lottery_type: 彩票类型
        analysis_type: 分析类型
        analysis_params: 分析参数
        
    Returns:
        分析结果
    """
    try:
        logger.info(f"开始机器人分析: 彩票类型{lottery_type}, 分析类型{analysis_type}")
        
        if analysis_type == 'number_frequency':
            # 号码频率分析
            result = _analyze_number_frequency(lottery_type, analysis_params)
        elif analysis_type == 'pattern_analysis':
            # 模式分析
            result = _analyze_patterns(lottery_type, analysis_params)
        elif analysis_type == 'trend_analysis':
            # 趋势分析
            result = _analyze_trends(lottery_type, analysis_params)
        elif analysis_type == 'hot_cold_analysis':
            # 冷热号分析
            result = _analyze_hot_cold_numbers(lottery_type, analysis_params)
        else:
            logger.warning(f"不支持的分析类型: {analysis_type}")
            return {
                'status': 'warning',
                'message': '不支持的分析类型',
                'data': None
            }
        
        logger.info(f"机器人分析完成: 彩票类型{lottery_type}, 分析类型{analysis_type}")
        
        return {
            'status': 'success',
            'message': '机器人分析完成',
            'data': result
        }
        
    except Exception as e:
        logger.error(f"机器人分析任务异常: {e}")
        raise self.retry(exc=e)


def _analyze_number_frequency(lottery_type: str, analysis_params: Dict[str, Any]) -> Dict[str, Any]:
    """
    号码频率分析
    
    Args:
        lottery_type: 彩票类型
        analysis_params: 分析参数
        
    Returns:
        分析结果
    """
    try:
        # 获取历史开奖数据（这里使用模拟数据）
        days = analysis_params.get('days', 30)
        
        # 模拟号码频率统计
        number_frequency = {}
        for i in range(10):
            number_frequency[str(i)] = random.randint(0, 100)
        
        # 计算频率排序
        sorted_numbers = sorted(number_frequency.items(), key=lambda x: x[1], reverse=True)
        
        return {
            'analysis_type': 'number_frequency',
            'lottery_type': lottery_type,
            'analysis_period': f'{days}天',
            'number_frequency': number_frequency,
            'hot_numbers': [num for num, freq in sorted_numbers[:5]],
            'cold_numbers': [num for num, freq in sorted_numbers[-5:]],
            'analysis_time': timezone.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"号码频率分析失败: {e}")
        return {}


def _analyze_patterns(lottery_type: str, analysis_params: Dict[str, Any]) -> Dict[str, Any]:
    """
    模式分析
    
    Args:
        lottery_type: 彩票类型
        analysis_params: 分析参数
        
    Returns:
        分析结果
    """
    try:
        # 模拟模式分析
        patterns = {
            'consecutive': random.randint(0, 20),  # 连号模式
            'repeat': random.randint(0, 15),       # 重复模式
            'sequence': random.randint(0, 10),     # 序列模式
            'random': random.randint(0, 30)        # 随机模式
        }
        
        return {
            'analysis_type': 'pattern_analysis',
            'lottery_type': lottery_type,
            'patterns': patterns,
            'dominant_pattern': max(patterns.items(), key=lambda x: x[1])[0],
            'analysis_time': timezone.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"模式分析失败: {e}")
        return {}


def _analyze_trends(lottery_type: str, analysis_params: Dict[str, Any]) -> Dict[str, Any]:
    """
    趋势分析
    
    Args:
        lottery_type: 彩票类型
        analysis_params: 分析参数
        
    Returns:
        分析结果
    """
    try:
        # 模拟趋势分析
        trends = {
            'rising': random.randint(0, 10),    # 上升趋势
            'falling': random.randint(0, 10),  # 下降趋势
            'stable': random.randint(0, 20)     # 稳定趋势
        }
        
        return {
            'analysis_type': 'trend_analysis',
            'lottery_type': lottery_type,
            'trends': trends,
            'current_trend': max(trends.items(), key=lambda x: x[1])[0],
            'analysis_time': timezone.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"趋势分析失败: {e}")
        return {}


def _analyze_hot_cold_numbers(lottery_type: str, analysis_params: Dict[str, Any]) -> Dict[str, Any]:
    """
    冷热号分析
    
    Args:
        lottery_type: 彩票类型
        analysis_params: 分析参数
        
    Returns:
        分析结果
    """
    try:
        # 模拟冷热号分析
        hot_numbers = [str(random.randint(0, 9)) for _ in range(3)]
        cold_numbers = [str(random.randint(0, 9)) for _ in range(3)]
        
        return {
            'analysis_type': 'hot_cold_analysis',
            'lottery_type': lottery_type,
            'hot_numbers': hot_numbers,
            'cold_numbers': cold_numbers,
            'analysis_time': timezone.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"冷热号分析失败: {e}")
        return {}


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def robot_strategy_task(self, robot_id: int, strategy_type: str, strategy_params: Dict[str, Any]):
    """
    机器人策略任务
    
    Args:
        robot_id: 机器人ID
        strategy_type: 策略类型
        strategy_params: 策略参数
        
    Returns:
        策略结果
    """
    try:
        logger.info(f"开始机器人策略: 机器人{robot_id}, 策略类型{strategy_type}")
        
        if strategy_type == 'martingale':
            # 马丁格尔策略
            result = _execute_martingale_strategy(robot_id, strategy_params)
        elif strategy_type == 'fibonacci':
            # 斐波那契策略
            result = _execute_fibonacci_strategy(robot_id, strategy_params)
        elif strategy_type == 'd_alembert':
            # 达朗贝尔策略
            result = _execute_d_alembert_strategy(robot_id, strategy_params)
        elif strategy_type == 'labouchere':
            # 拉布谢尔策略
            result = _execute_labouchere_strategy(robot_id, strategy_params)
        else:
            logger.warning(f"不支持的策略类型: {strategy_type}")
            return {
                'status': 'warning',
                'message': '不支持的策略类型',
                'data': None
            }
        
        logger.info(f"机器人策略完成: 机器人{robot_id}, 策略类型{strategy_type}")
        
        return {
            'status': 'success',
            'message': '机器人策略完成',
            'data': result
        }
        
    except Exception as e:
        logger.error(f"机器人策略任务异常: {e}")
        raise self.retry(exc=e)


def _execute_martingale_strategy(robot_id: int, strategy_params: Dict[str, Any]) -> Dict[str, Any]:
    """
    执行马丁格尔策略
    
    Args:
        robot_id: 机器人ID
        strategy_params: 策略参数
        
    Returns:
        策略结果
    """
    try:
        base_amount = strategy_params.get('base_amount', Decimal('10.00'))
        max_multiplier = strategy_params.get('max_multiplier', 10)
        lottery_type = strategy_params.get('lottery_type', 'ssc')
        
        # 获取机器人最近的投注记录
        robot_user = User.objects.get(id=robot_id)
        recent_bets = Bet.objects.filter(
            user=robot_user,
            create_time__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-create_time')
        
        # 计算下次投注金额
        consecutive_losses = 0
        for bet in recent_bets:
            if bet.status == 'lost':
                consecutive_losses += 1
            else:
                break
        
        next_amount = base_amount * (2 ** min(consecutive_losses, max_multiplier))
        
        return {
            'strategy_type': 'martingale',
            'robot_id': robot_id,
            'consecutive_losses': consecutive_losses,
            'next_amount': float(next_amount),
            'base_amount': float(base_amount),
            'max_multiplier': max_multiplier
        }
        
    except Exception as e:
        logger.error(f"马丁格尔策略执行失败: {e}")
        return {}


def _execute_fibonacci_strategy(robot_id: int, strategy_params: Dict[str, Any]) -> Dict[str, Any]:
    """
    执行斐波那契策略
    
    Args:
        robot_id: 机器人ID
        strategy_params: 策略参数
        
    Returns:
        策略结果
    """
    try:
        base_amount = strategy_params.get('base_amount', Decimal('10.00'))
        max_steps = strategy_params.get('max_steps', 8)
        
        # 生成斐波那契序列
        fibonacci_sequence = [1, 1]
        for i in range(2, max_steps):
            fibonacci_sequence.append(fibonacci_sequence[i-1] + fibonacci_sequence[i-2])
        
        # 获取机器人最近的投注记录
        robot_user = User.objects.get(id=robot_id)
        recent_bets = Bet.objects.filter(
            user=robot_user,
            create_time__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-create_time')
        
        # 计算下次投注金额
        consecutive_losses = 0
        for bet in recent_bets:
            if bet.status == 'lost':
                consecutive_losses += 1
            else:
                break
        
        step_index = min(consecutive_losses, len(fibonacci_sequence) - 1)
        next_amount = base_amount * fibonacci_sequence[step_index]
        
        return {
            'strategy_type': 'fibonacci',
            'robot_id': robot_id,
            'consecutive_losses': consecutive_losses,
            'next_amount': float(next_amount),
            'base_amount': float(base_amount),
            'fibonacci_sequence': fibonacci_sequence,
            'current_step': step_index
        }
        
    except Exception as e:
        logger.error(f"斐波那契策略执行失败: {e}")
        return {}


def _execute_d_alembert_strategy(robot_id: int, strategy_params: Dict[str, Any]) -> Dict[str, Any]:
    """
    执行达朗贝尔策略
    
    Args:
        robot_id: 机器人ID
        strategy_params: 策略参数
        
    Returns:
        策略结果
    """
    try:
        base_amount = strategy_params.get('base_amount', Decimal('10.00'))
        increment = strategy_params.get('increment', Decimal('5.00'))
        
        # 获取机器人最近的投注记录
        robot_user = User.objects.get(id=robot_id)
        recent_bets = Bet.objects.filter(
            user=robot_user,
            create_time__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-create_time')
        
        # 计算下次投注金额
        consecutive_losses = 0
        for bet in recent_bets:
            if bet.status == 'lost':
                consecutive_losses += 1
            else:
                break
        
        next_amount = base_amount + (increment * consecutive_losses)
        
        return {
            'strategy_type': 'd_alembert',
            'robot_id': robot_id,
            'consecutive_losses': consecutive_losses,
            'next_amount': float(next_amount),
            'base_amount': float(base_amount),
            'increment': float(increment)
        }
        
    except Exception as e:
        logger.error(f"达朗贝尔策略执行失败: {e}")
        return {}


def _execute_labouchere_strategy(robot_id: int, strategy_params: Dict[str, Any]) -> Dict[str, Any]:
    """
    执行拉布谢尔策略
    
    Args:
        robot_id: 机器人ID
        strategy_params: 策略参数
        
    Returns:
        策略结果
    """
    try:
        sequence = strategy_params.get('sequence', [1, 2, 3, 4, 5])
        base_amount = strategy_params.get('base_amount', Decimal('10.00'))
        
        # 获取机器人最近的投注记录
        robot_user = User.objects.get(id=robot_id)
        recent_bets = Bet.objects.filter(
            user=robot_user,
            create_time__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-create_time')
        
        # 计算下次投注金额
        if len(sequence) >= 2:
            next_amount = base_amount * (sequence[0] + sequence[-1])
        else:
            next_amount = base_amount * sequence[0] if sequence else base_amount
        
        return {
            'strategy_type': 'labouchere',
            'robot_id': robot_id,
            'sequence': sequence,
            'next_amount': float(next_amount),
            'base_amount': float(base_amount)
        }
        
    except Exception as e:
        logger.error(f"拉布谢尔策略执行失败: {e}")
        return {}


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def robot_statistics_task(self, robot_id: int = None, start_date: datetime = None, end_date: datetime = None):
    """
    机器人统计任务
    
    Args:
        robot_id: 机器人ID，如果为None则统计所有机器人
        start_date: 开始日期
        end_date: 结束日期
        
    Returns:
        统计结果
    """
    try:
        logger.info(f"开始机器人统计: 机器人{robot_id}, 日期范围{start_date}-{end_date}")
        
        if start_date is None:
            start_date = timezone.now().date() - timedelta(days=30)
        if end_date is None:
            end_date = timezone.now().date()
        
        with transaction.atomic():
            # 构建查询条件
            query_filter = {
                'create_time__date__range': [start_date, end_date]
            }
            
            if robot_id:
                query_filter['user_id'] = robot_id
            
            # 统计机器人投注数据
            robot_bets = Bet.objects.filter(**query_filter)
            
            # 按机器人统计
            robot_stats = robot_bets.values('user__username').annotate(
                bet_count=models.Count('id'),
                bet_amount=models.Sum('bet_amount'),
                winning_count=models.Count('id', filter={'status': 'won'}),
                winning_amount=models.Sum('winning_amount', filter={'status': 'won'}),
                pending_count=models.Count('id', filter={'status': 'pending'}),
                lost_count=models.Count('id', filter={'status': 'lost'})
            ).order_by('-bet_amount')
            
            # 按彩票类型统计
            lottery_stats = robot_bets.values('lottery_type').annotate(
                bet_count=models.Count('id'),
                bet_amount=models.Sum('bet_amount'),
                winning_count=models.Count('id', filter={'status': 'won'}),
                winning_amount=models.Sum('winning_amount', filter={'status': 'won'})
            )
            
            # 总体统计
            total_stats = robot_bets.aggregate(
                total_bets=models.Count('id'),
                total_amount=models.Sum('bet_amount'),
                total_winning=models.Sum('winning_amount', filter={'status': 'won'}),
                total_pending=models.Count('id', filter={'status': 'pending'}),
                total_lost=models.Count('id', filter={'status': 'lost'}),
                avg_bet_amount=models.Avg('bet_amount'),
                avg_winning_amount=models.Avg('winning_amount', filter={'status': 'won'})
            )
            
            # 计算中奖率
            winning_rate = (total_stats['total_winning'] or 0) / (total_stats['total_bets'] or 1) * 100
            
            statistics_data = {
                'period': {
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
                'robot_stats': list(robot_stats),
                'lottery_stats': list(lottery_stats),
                'generate_time': timezone.now().isoformat()
            }
            
            logger.info(f"机器人统计完成: {statistics_data}")
            
            return {
                'status': 'success',
                'message': '机器人统计完成',
                'data': statistics_data
            }
            
    except Exception as e:
        logger.error(f"机器人统计任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def robot_workflow_task(self, robot_id: int, workflow_type: str):
    """
    机器人工作流任务（主任务）
    
    Args:
        robot_id: 机器人ID
        workflow_type: 工作流类型 (auto_betting, auto_follow, auto_analysis)
        
    Returns:
        处理结果
    """
    try:
        logger.info(f"开始机器人工作流: 机器人{robot_id}, 类型{workflow_type}")
        
        if workflow_type == 'auto_betting':
            # 自动投注工作流
            betting_strategy = {
                'strategy_type': 'random',
                'bet_count': 5,
                'bet_amount': Decimal('10.00'),
                'min_bet_amount': Decimal('1.00'),
                'max_bet_amount': Decimal('50.00'),
                'strategy_name': '自动投注策略'
            }
            
            result = robot_betting_task.delay(robot_id, 'ssc', '20250117001', betting_strategy)
            betting_result = result.get()
            
            if betting_result['status'] == 'success':
                logger.info(f"自动投注工作流完成: {betting_result['data']}")
            else:
                logger.error(f"自动投注工作流失败: {betting_result['message']}")
        
        elif workflow_type == 'auto_follow':
            # 自动跟单工作流
            follow_strategy = {
                'follow_type': 'percentage',
                'follow_percentage': 0.5,
                'follow_hours': 24,
                'max_follow_bets': 10
            }
            
            # 选择一个目标用户进行跟单
            target_users = User.objects.filter(is_active=True).exclude(id=robot_id)[:5]
            if target_users:
                target_user = random.choice(target_users)
                
                result = robot_follow_task.delay(robot_id, target_user.id, follow_strategy)
                follow_result = result.get()
                
                if follow_result['status'] == 'success':
                    logger.info(f"自动跟单工作流完成: {follow_result['data']}")
                else:
                    logger.error(f"自动跟单工作流失败: {follow_result['message']}")
        
        elif workflow_type == 'auto_analysis':
            # 自动分析工作流
            analysis_params = {
                'days': 30,
                'analysis_types': ['number_frequency', 'pattern_analysis', 'trend_analysis']
            }
            
            for analysis_type in analysis_params['analysis_types']:
                result = robot_analysis_task.delay('ssc', analysis_type, analysis_params)
                analysis_result = result.get()
                
                if analysis_result['status'] == 'success':
                    logger.info(f"自动分析工作流完成: {analysis_type}")
                else:
                    logger.error(f"自动分析工作流失败: {analysis_type}")
        
        logger.info(f"机器人工作流处理完成: 机器人{robot_id}, 类型{workflow_type}")
        
        return {
            'status': 'success',
            'message': '机器人工作流处理完成',
            'data': {
                'robot_id': robot_id,
                'workflow_type': workflow_type
            }
        }
        
    except Exception as e:
        logger.error(f"机器人工作流任务异常: {e}")
        raise self.retry(exc=e)
