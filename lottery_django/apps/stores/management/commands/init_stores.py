"""
初始化店铺数据管理命令
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.stores.models import Store, StoreStaff, StoreRedPacket, StoreGameplay
from django.utils import timezone
from decimal import Decimal

User = get_user_model()


class Command(BaseCommand):
    help = '初始化店铺示例数据'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='清除现有店铺数据',
        )
    
    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('清除现有店铺数据...')
            Store.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('店铺数据已清除'))
        
        # 创建示例用户
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'is_staff': True,
                'is_superuser': True
            }
        )
        
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS('创建管理员用户: admin'))
        
        # 创建示例店铺
        stores_data = [
            {
                'store_code': 'ST001',
                'store_name': '幸运彩票店',
                'contact_person': '张三',
                'phone': '13800138000',
                'email': 'zhangsan@example.com',
                'address': '深圳市南山区科技园南区',
                'province': '广东省',
                'city': '深圳市',
                'district': '南山区',
                'business_hours': '09:00-21:00',
                'status': 'active',
                'level': 'gold',
                'commission_rate': Decimal('5.00'),
                'min_withdraw_amount': Decimal('100.00'),
                'max_withdraw_amount': Decimal('10000.00'),
                'description': '专业的彩票销售店铺，提供各种彩票游戏'
            },
            {
                'store_code': 'ST002',
                'store_name': '福彩中心',
                'contact_person': '李四',
                'phone': '13900139000',
                'email': 'lisi@example.com',
                'address': '广州市天河区珠江新城',
                'province': '广东省',
                'city': '广州市',
                'district': '天河区',
                'business_hours': '08:00-22:00',
                'status': 'active',
                'level': 'platinum',
                'commission_rate': Decimal('6.00'),
                'min_withdraw_amount': Decimal('200.00'),
                'max_withdraw_amount': Decimal('20000.00'),
                'description': '大型彩票销售中心，提供全方位彩票服务'
            },
            {
                'store_code': 'ST003',
                'store_name': '体彩专营店',
                'contact_person': '王五',
                'phone': '13700137000',
                'email': 'wangwu@example.com',
                'address': '上海市浦东新区陆家嘴',
                'province': '上海市',
                'city': '上海市',
                'district': '浦东新区',
                'business_hours': '09:00-20:00',
                'status': 'active',
                'level': 'silver',
                'commission_rate': Decimal('4.50'),
                'min_withdraw_amount': Decimal('50.00'),
                'max_withdraw_amount': Decimal('5000.00'),
                'description': '专业体育彩票销售店铺'
            },
            {
                'store_code': 'ST004',
                'store_name': '便民彩票点',
                'contact_person': '赵六',
                'phone': '13600136000',
                'email': 'zhaoliu@example.com',
                'address': '北京市朝阳区三里屯',
                'province': '北京市',
                'city': '北京市',
                'district': '朝阳区',
                'business_hours': '10:00-19:00',
                'status': 'pending',
                'level': 'bronze',
                'commission_rate': Decimal('3.00'),
                'min_withdraw_amount': Decimal('100.00'),
                'max_withdraw_amount': Decimal('3000.00'),
                'description': '便民彩票销售点'
            }
        ]
        
        created_stores = []
        for store_data in stores_data:
            store, created = Store.objects.get_or_create(
                store_code=store_data['store_code'],
                defaults={
                    **store_data,
                    'owner': admin_user,
                    'created_by': admin_user
                }
            )
            
            if created:
                created_stores.append(store)
                self.stdout.write(
                    self.style.SUCCESS(f'创建店铺: {store.store_name} ({store.store_code})')
                )
                
                # 自动创建店长员工
                StoreStaff.objects.create(
                    store=store,
                    user=admin_user,
                    role='manager',
                    can_sell=True,
                    can_withdraw=True,
                    can_manage_staff=True,
                    can_view_reports=True,
                    base_salary=Decimal('5000.00'),
                    commission_rate=Decimal('1.00')
                )
                
                # 创建示例红包
                StoreRedPacket.objects.create(
                    store=store,
                    packet_name=f'{store.store_name}开业红包',
                    packet_type='fixed',
                    description=f'{store.store_name}开业庆典红包',
                    total_amount=Decimal('1000.00'),
                    min_amount=Decimal('1.00'),
                    max_amount=Decimal('10.00'),
                    min_order_amount=Decimal('50.00'),
                    max_use_count=100,
                    start_time=timezone.now(),
                    end_time=timezone.now() + timezone.timedelta(days=30),
                    is_public=True
                )
                
                # 创建示例玩法
                gameplay_types = [
                    ('lottery', '彩票游戏'),
                    ('sports', '体育竞猜'),
                    ('casino', '娱乐场游戏')
                ]
                
                for gameplay_type, description in gameplay_types:
                    StoreGameplay.objects.create(
                        store=store,
                        gameplay_name=f'{store.store_name}-{description}',
                        gameplay_type=gameplay_type,
                        description=f'{store.store_name}的{description}',
                        min_bet_amount=Decimal('1.00'),
                        max_bet_amount=Decimal('10000.00'),
                        commission_rate=Decimal('2.00'),
                        status='active',
                        is_featured=True,
                        sort_order=1
                    )
        
        if not created_stores:
            self.stdout.write(self.style.WARNING('所有店铺已存在，未创建新店铺'))
        
        self.stdout.write(
            self.style.SUCCESS(f'店铺初始化完成，共处理 {len(stores_data)} 个店铺')
        )
