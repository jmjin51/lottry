#!/usr/bin/env python
"""
SQLite到PostgreSQL数据迁移脚本
"""
import os
import sys
import django
from django.conf import settings
from django.db import connections
from django.core.management import execute_from_command_line

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from django.db import transaction
from apps.users.models import User
from apps.payments.models import PaymentMethod, Payment, Transaction, PaymentRecord
from apps.chat.models import ChatRoom, ChatMessage
from apps.betting.models import BetType, Bet, BettingRecord
from decimal import Decimal
import json


def migrate_users():
    """迁移用户数据"""
    print("开始迁移用户数据...")
    
    # 从SQLite读取用户数据
    sqlite_cursor = connections['sqlite'].cursor()
    sqlite_cursor.execute("SELECT * FROM users_user")
    users_data = sqlite_cursor.fetchall()
    
    # 获取字段名
    columns = [desc[0] for desc in sqlite_cursor.description]
    
    migrated_count = 0
    for user_data in users_data:
        user_dict = dict(zip(columns, user_data))
        
        try:
            # 检查用户是否已存在
            if User.objects.filter(username=user_dict['username']).exists():
                print(f"用户 {user_dict['username']} 已存在，跳过")
                continue
            
            # 创建用户
            user = User.objects.create(
                username=user_dict['username'],
                email=user_dict.get('email', ''),
                first_name=user_dict.get('first_name', ''),
                last_name=user_dict.get('last_name', ''),
                is_active=user_dict.get('is_active', True),
                is_staff=user_dict.get('is_staff', False),
                is_superuser=user_dict.get('is_superuser', False),
                date_joined=user_dict.get('date_joined'),
                last_login=user_dict.get('last_login')
            )
            
            # 设置密码
            if user_dict.get('password'):
                user.set_password(user_dict['password'])
                user.save()
            
            migrated_count += 1
            print(f"迁移用户: {user.username}")
            
        except Exception as e:
            print(f"迁移用户失败: {user_dict['username']}, 错误: {e}")
    
    print(f"用户数据迁移完成，共迁移 {migrated_count} 个用户")


def migrate_payment_methods():
    """迁移支付方式数据"""
    print("开始迁移支付方式数据...")
    
    # 检查是否已有支付方式
    if PaymentMethod.objects.exists():
        print("支付方式已存在，跳过迁移")
        return
    
    # 创建默认支付方式
    default_methods = [
        {
            'name': '支付宝',
            'name_en': 'Alipay',
            'payment_type': 'alipay',
            'description': '支付宝支付',
            'icon': 'alipay-icon',
            'min_amount': Decimal('1.00'),
            'max_amount': Decimal('50000.00'),
            'commission_rate': Decimal('0.006'),
            'fixed_commission': Decimal('0.00'),
            'is_default': True,
            'sort_order': 10,
        },
        {
            'name': '微信支付',
            'name_en': 'WeChat Pay',
            'payment_type': 'wechat',
            'description': '微信支付',
            'icon': 'wechat-icon',
            'min_amount': Decimal('1.00'),
            'max_amount': Decimal('50000.00'),
            'commission_rate': Decimal('0.006'),
            'fixed_commission': Decimal('0.00'),
            'is_default': False,
            'sort_order': 20,
        },
        {
            'name': '银行卡支付',
            'name_en': 'Bank Card',
            'payment_type': 'bank_card',
            'description': '银行卡转账',
            'icon': 'bank-card-icon',
            'min_amount': Decimal('10.00'),
            'max_amount': Decimal('100000.00'),
            'commission_rate': Decimal('0.008'),
            'fixed_commission': Decimal('2.00'),
            'is_default': False,
            'sort_order': 30,
        }
    ]
    
    for method_data in default_methods:
        PaymentMethod.objects.create(**method_data)
        print(f"创建支付方式: {method_data['name']}")
    
    print("支付方式数据迁移完成")


def migrate_payments():
    """迁移支付数据"""
    print("开始迁移支付数据...")
    
    # 从SQLite读取支付数据
    sqlite_cursor = connections['sqlite'].cursor()
    
    # 检查是否有支付表
    try:
        sqlite_cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='payments_payment'")
        if not sqlite_cursor.fetchone():
            print("SQLite中没有支付数据，跳过迁移")
            return
    except:
        print("无法检查SQLite表，跳过支付数据迁移")
        return
    
    sqlite_cursor.execute("SELECT * FROM payments_payment")
    payments_data = sqlite_cursor.fetchall()
    
    if not payments_data:
        print("SQLite中没有支付数据，跳过迁移")
        return
    
    # 获取字段名
    columns = [desc[0] for desc in sqlite_cursor.description]
    
    migrated_count = 0
    for payment_data in payments_data:
        payment_dict = dict(zip(columns, payment_data))
        
        try:
            # 获取用户
            user = User.objects.filter(id=payment_dict['user_id']).first()
            if not user:
                print(f"用户ID {payment_dict['user_id']} 不存在，跳过支付记录")
                continue
            
            # 获取支付方式
            payment_method = PaymentMethod.objects.first()
            if not payment_method:
                print("没有可用的支付方式，跳过支付记录")
                continue
            
            # 创建支付记录
            payment = Payment.objects.create(
                user=user,
                payment_method=payment_method,
                amount=Decimal(str(payment_dict.get('amount', 0))),
                commission=Decimal(str(payment_dict.get('commission', 0))),
                actual_amount=Decimal(str(payment_dict.get('actual_amount', 0))),
                status=payment_dict.get('status', 'pending'),
                purpose=payment_dict.get('purpose', 'deposit'),
                third_party_id=payment_dict.get('third_party_id', ''),
                remark=payment_dict.get('remark', ''),
                create_time=payment_dict.get('create_time'),
                update_time=payment_dict.get('update_time')
            )
            
            migrated_count += 1
            print(f"迁移支付记录: {payment.payment_id}")
            
        except Exception as e:
            print(f"迁移支付记录失败: {e}")
    
    print(f"支付数据迁移完成，共迁移 {migrated_count} 条记录")


def migrate_chat_data():
    """迁移聊天数据"""
    print("开始迁移聊天数据...")
    
    # 从SQLite读取聊天数据
    sqlite_cursor = connections['sqlite'].cursor()
    
    # 检查是否有聊天表
    try:
        sqlite_cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='chat_chatroom'")
        if not sqlite_cursor.fetchone():
            print("SQLite中没有聊天室数据，跳过迁移")
            return
    except:
        print("无法检查SQLite表，跳过聊天数据迁移")
        return
    
    # 迁移聊天室
    sqlite_cursor.execute("SELECT * FROM chat_chatroom")
    rooms_data = sqlite_cursor.fetchall()
    
    if rooms_data:
        columns = [desc[0] for desc in sqlite_cursor.description]
        
        for room_data in rooms_data:
            room_dict = dict(zip(columns, room_data))
            
            try:
                # 检查聊天室是否已存在
                if ChatRoom.objects.filter(id=room_dict['id']).exists():
                    continue
                
                ChatRoom.objects.create(
                    id=room_dict['id'],
                    name=room_dict['name'],
                    description=room_dict.get('description', ''),
                    is_active=room_dict.get('is_active', True),
                    create_time=room_dict.get('create_time'),
                    update_time=room_dict.get('update_time')
                )
                print(f"迁移聊天室: {room_dict['name']}")
                
            except Exception as e:
                print(f"迁移聊天室失败: {e}")
    
    # 迁移聊天消息
    try:
        sqlite_cursor.execute("SELECT * FROM chat_chatmessage")
        messages_data = sqlite_cursor.fetchall()
        
        if messages_data:
            columns = [desc[0] for desc in sqlite_cursor.description]
            
            for message_data in messages_data:
                message_dict = dict(zip(columns, message_data))
                
                try:
                    # 获取用户
                    user = User.objects.filter(id=message_dict['sender_id']).first()
                    if not user:
                        continue
                    
                    # 获取聊天室
                    room = ChatRoom.objects.filter(id=message_dict['room_id']).first()
                    if not room:
                        continue
                    
                    # 检查消息是否已存在
                    if ChatMessage.objects.filter(id=message_dict['id']).exists():
                        continue
                    
                    ChatMessage.objects.create(
                        id=message_dict['id'],
                        room=room,
                        sender=user,
                        content=message_dict['content'],
                        message_type=message_dict.get('message_type', 'text'),
                        is_edited=message_dict.get('is_edited', False),
                        create_time=message_dict.get('create_time'),
                        update_time=message_dict.get('update_time')
                    )
                    print(f"迁移聊天消息: {message_dict['id']}")
                    
                except Exception as e:
                    print(f"迁移聊天消息失败: {e}")
    
    except Exception as e:
        print(f"迁移聊天消息失败: {e}")
    
    print("聊天数据迁移完成")


def main():
    """主函数"""
    print("开始SQLite到PostgreSQL数据迁移...")
    
    try:
        # 确保PostgreSQL数据库已创建
        print("检查PostgreSQL连接...")
        postgres_cursor = connections['default'].cursor()
        postgres_cursor.execute("SELECT 1")
        print("PostgreSQL连接正常")
        
        # 执行迁移
        with transaction.atomic():
            migrate_users()
            migrate_payment_methods()
            migrate_payments()
            migrate_chat_data()
        
        print("数据迁移完成！")
        
    except Exception as e:
        print(f"数据迁移失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
