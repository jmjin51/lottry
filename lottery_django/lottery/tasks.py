from celery import shared_task
from django.utils import timezone
from .models import LotteryPeriod, Bet, WinningRecord

@shared_task
def check_lottery_results():
    """检查彩票开奖结果"""
    # 获取所有待开奖的期号
    periods = LotteryPeriod.objects.filter(
        status='drawing',
        draw_time__lte=timezone.now()
    )

    for period in periods:
        # 获取该期所有投注记录
        bets = Bet.objects.filter(
            period=period,
            status='paid'
        )

        # 检查每个投注记录
        for bet in bets:
            # 验证中奖号码
            result = verify_winning_numbers(
                bet.numbers,
                period.draw_numbers,
                bet.lottery_type
            )

            if result['is_winning']:
                # 创建中奖记录
                WinningRecord.objects.create(
                    bet=bet,
                    prize_level=result['prize_level'],
                    prize_amount=result['prize_amount'],
                    status='pending'
                )

                # 更新投注状态
                bet.status = 'completed'
                bet.prize_amount = result['prize_amount']
                bet.save()

        # 更新期号状态
        period.status = 'completed'
        period.save()

@shared_task
def process_winning_payouts():
    """处理中奖派奖"""
    # 获取所有待派奖的记录
    records = WinningRecord.objects.filter(status='pending')

    for record in records:
        try:
            # 更新用户余额
            user = record.bet.user
            user.balance += record.prize_amount
            user.save()

            # 更新派奖状态
            record.status = 'completed'
            record.process_time = timezone.now()
            record.save()
        except Exception as e:
            # 记录错误并标记失败
            record.status = 'failed'
            record.save()
            raise e

@shared_task
def generate_next_period():
    """生成下一期彩票"""
    from datetime import timedelta

    # 获取所有活跃的彩票类型
    from .models import LotteryType
    lottery_types = LotteryType.objects.filter(is_active=True)

    for lottery_type in lottery_types:
        # 获取最新一期
        latest_period = LotteryPeriod.objects.filter(
            lottery_type=lottery_type
        ).order_by('-period_number').first()

        if latest_period:
            # 计算下一期开始时间（当前期结束时间）
            next_start_time = latest_period.end_time
            # 计算下一期结束时间（根据彩票类型配置）
            next_end_time = next_start_time + timedelta(hours=2)  # 示例：2小时投注时间
            # 计算下一期开奖时间
            next_draw_time = next_end_time + timedelta(minutes=30)  # 示例：结束30分钟后开奖
            # 生成下一期期号
            next_period_number = str(int(latest_period.period_number) + 1).zfill(7)

            # 创建下一期
            LotteryPeriod.objects.create(
                lottery_type=lottery_type,
                period_number=next_period_number,
                start_time=next_start_time,
                end_time=next_end_time,
                draw_time=next_draw_time,
                status='pending'
            )

def verify_winning_numbers(bet_numbers, draw_numbers, lottery_type):
    """验证中奖号码"""
    # 解析投注号码和开奖号码
    bet_nums = bet_numbers.split(',')
    draw_nums = draw_numbers.split(',')

    # 根据彩票类型验证中奖
    if lottery_type.code == 'SSQ':  # 双色球
        # 分离红球和蓝球
        bet_red = bet_nums[:-1]
        bet_blue = bet_nums[-1]
        draw_red = draw_nums[:-1]
        draw_blue = draw_nums[-1]

        # 计算匹配数量
        red_matches = len(set(bet_red) & set(draw_red))
        blue_match = bet_blue == draw_blue

        # 判断中奖等级
        if red_matches == 6 and blue_match:
            return {'is_winning': True, 'prize_level': '一等奖', 'prize_amount': 5000000}
        elif red_matches == 6:
            return {'is_winning': True, 'prize_level': '二等奖', 'prize_amount': 100000}
        elif red_matches == 5 and blue_match:
            return {'is_winning': True, 'prize_level': '三等奖', 'prize_amount': 3000}
        # ... 其他奖级判断

    return {'is_winning': False, 'prize_level': None, 'prize_amount': 0}
