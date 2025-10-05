#!/usr/bin/env python
import os
import sys
import django

# 设置 Django 环境
sys.path.append('/Users/glod_bar/Documents/data/lottry/lottery_django')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.config.settings.base')
django.setup()

from apps.payments.models import PaymentMethod, PaymentConfig

def check_payment_methods():
    print("=== 检查支付方式数据 ===")
    
    # 检查支付方式总数
    total_count = PaymentMethod.objects.count()
    print(f"支付方式总数: {total_count}")
    
    # 检查活跃支付方式
    active_count = PaymentMethod.objects.filter(status='active').count()
    print(f"活跃支付方式数量: {active_count}")
    
    # 列出所有支付方式
    print("\n=== 所有支付方式 ===")
    for pm in PaymentMethod.objects.all():
        print(f"ID: {pm.payment_method_id}")
        print(f"名称: {pm.name}")
        print(f"类型: {pm.payment_type}")
        print(f"状态: {pm.status}")
        print(f"最小金额: {pm.min_amount}")
        print(f"最大金额: {pm.max_amount}")
        print("---")
    
    # 检查支付配置
    print("\n=== 支付配置 ===")
    config_count = PaymentConfig.objects.count()
    print(f"支付配置数量: {config_count}")
    
    for config in PaymentConfig.objects.all():
        print(f"支付方式: {config.payment_method.name}")
        print(f"配置键: {config.config_key}")
        print(f"配置值: {config.config_value}")
        print("---")

if __name__ == "__main__":
    check_payment_methods()
