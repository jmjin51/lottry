"""
初始化会员分组管理命令
"""

from django.core.management.base import BaseCommand
from apps.members.models import MemberGroup


class Command(BaseCommand):
    help = '初始化会员分组数据'
    
    def handle(self, *args, **options):
        """执行初始化"""
        self.stdout.write('开始初始化会员分组...')
        
        # 定义默认分组
        default_groups = [
            {
                'name': '铜牌会员',
                'level': 'bronze',
                'description': '新注册用户默认分组',
                'min_points': 0,
                'max_points': 999,
                'upgrade_points': 1000,
                'discount_rate': 0.00,
                'bonus_rate': 0.00,
                'withdraw_limit': 1000.00,
                'daily_bet_limit': 5000.00,
                'free_withdraw_count': 0,
                'priority_support': False,
                'exclusive_games': False,
            },
            {
                'name': '银牌会员',
                'level': 'silver',
                'description': '活跃用户分组',
                'min_points': 1000,
                'max_points': 4999,
                'upgrade_points': 5000,
                'discount_rate': 1.00,
                'bonus_rate': 2.00,
                'withdraw_limit': 5000.00,
                'daily_bet_limit': 20000.00,
                'free_withdraw_count': 1,
                'priority_support': False,
                'exclusive_games': False,
            },
            {
                'name': '金牌会员',
                'level': 'gold',
                'description': '高级用户分组',
                'min_points': 5000,
                'max_points': 19999,
                'upgrade_points': 20000,
                'discount_rate': 2.00,
                'bonus_rate': 5.00,
                'withdraw_limit': 20000.00,
                'daily_bet_limit': 100000.00,
                'free_withdraw_count': 3,
                'priority_support': True,
                'exclusive_games': False,
            },
            {
                'name': '白金会员',
                'level': 'platinum',
                'description': 'VIP用户分组',
                'min_points': 20000,
                'max_points': 99999,
                'upgrade_points': 100000,
                'discount_rate': 3.00,
                'bonus_rate': 8.00,
                'withdraw_limit': 50000.00,
                'daily_bet_limit': 500000.00,
                'free_withdraw_count': 5,
                'priority_support': True,
                'exclusive_games': True,
            },
            {
                'name': '钻石会员',
                'level': 'diamond',
                'description': '顶级用户分组',
                'min_points': 100000,
                'max_points': None,
                'upgrade_points': 0,
                'discount_rate': 5.00,
                'bonus_rate': 10.00,
                'withdraw_limit': 100000.00,
                'daily_bet_limit': 1000000.00,
                'free_withdraw_count': 10,
                'priority_support': True,
                'exclusive_games': True,
            },
        ]
        
        created_count = 0
        updated_count = 0
        
        for group_data in default_groups:
            group, created = MemberGroup.objects.get_or_create(
                name=group_data['name'],
                defaults=group_data
            )
            
            if created:
                created_count += 1
                self.stdout.write(f'创建分组: {group.name}')
            else:
                # 更新现有分组
                for key, value in group_data.items():
                    setattr(group, key, value)
                group.save()
                updated_count += 1
                self.stdout.write(f'更新分组: {group.name}')
        
        self.stdout.write(
            self.style.SUCCESS(
                f'会员分组初始化完成! 创建: {created_count}, 更新: {updated_count}'
            )
        )
