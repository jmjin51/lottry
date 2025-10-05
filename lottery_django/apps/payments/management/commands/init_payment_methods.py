"""
初始化支付方式数据
"""
from django.core.management.base import BaseCommand
from apps.payments.models import PaymentMethod, PaymentConfig


class Command(BaseCommand):
    help = '初始化支付方式数据'

    def handle(self, *args, **options):
        """初始化支付方式"""
        
        # 支付宝
        alipay, created = PaymentMethod.objects.get_or_create(
            name='支付宝',
            defaults={
                'name_en': 'Alipay',
                'payment_type': 'alipay',
                'description': '支付宝快捷支付，安全便捷',
                'icon': 'alipay',
                'min_amount': 1.00,
                'max_amount': 50000.00,
                'commission_rate': 0.006,  # 0.6%
                'fixed_commission': 0.00,
                'status': 'active',
                'is_default': True,
                'sort_order': 1
            }
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS('创建支付宝支付方式'))
            
            # 支付宝配置
            PaymentConfig.objects.create(
                payment_method=alipay,
                config_key='app_id',
                config_value='your_alipay_app_id',
                config_type='string',
                description='支付宝应用ID',
                is_encrypted=True
            )
            
            PaymentConfig.objects.create(
                payment_method=alipay,
                config_key='private_key',
                config_value='your_alipay_private_key',
                config_type='string',
                description='支付宝私钥',
                is_encrypted=True
            )
        
        # 微信支付
        wechat, created = PaymentMethod.objects.get_or_create(
            name='微信支付',
            defaults={
                'name_en': 'WeChat Pay',
                'payment_type': 'wechat',
                'description': '微信支付，快速安全',
                'icon': 'wechat',
                'min_amount': 1.00,
                'max_amount': 50000.00,
                'commission_rate': 0.006,  # 0.6%
                'fixed_commission': 0.00,
                'status': 'active',
                'is_default': False,
                'sort_order': 2
            }
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS('创建微信支付方式'))
            
            # 微信支付配置
            PaymentConfig.objects.create(
                payment_method=wechat,
                config_key='app_id',
                config_value='your_wechat_app_id',
                config_type='string',
                description='微信应用ID',
                is_encrypted=True
            )
            
            PaymentConfig.objects.create(
                payment_method=wechat,
                config_key='mch_id',
                config_value='your_wechat_mch_id',
                config_type='string',
                description='微信商户号',
                is_encrypted=True
            )
        
        # 银行卡支付
        bank_card, created = PaymentMethod.objects.get_or_create(
            name='银行卡支付',
            defaults={
                'name_en': 'Bank Card',
                'payment_type': 'bank_card',
                'description': '银行卡快捷支付',
                'icon': 'credit-pay',
                'min_amount': 10.00,
                'max_amount': 100000.00,
                'commission_rate': 0.008,  # 0.8%
                'fixed_commission': 2.00,
                'status': 'active',
                'is_default': False,
                'sort_order': 3
            }
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS('创建银行卡支付方式'))
            
            # 银行卡配置
            PaymentConfig.objects.create(
                payment_method=bank_card,
                config_key='gateway_url',
                config_value='https://api.bank.com/gateway',
                config_type='string',
                description='银行网关地址',
                is_encrypted=False
            )
        
        # PayPal
        paypal, created = PaymentMethod.objects.get_or_create(
            name='PayPal',
            defaults={
                'name_en': 'PayPal',
                'payment_type': 'paypal',
                'description': 'PayPal国际支付',
                'icon': 'paypal',
                'min_amount': 1.00,
                'max_amount': 10000.00,
                'commission_rate': 0.034,  # 3.4%
                'fixed_commission': 0.30,
                'status': 'active',
                'is_default': False,
                'sort_order': 4
            }
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS('创建PayPal支付方式'))
            
            # PayPal配置
            PaymentConfig.objects.create(
                payment_method=paypal,
                config_key='client_id',
                config_value='your_paypal_client_id',
                config_type='string',
                description='PayPal客户端ID',
                is_encrypted=True
            )
        
        self.stdout.write(
            self.style.SUCCESS('支付方式初始化完成')
        )
