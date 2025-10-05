#!/usr/bin/env python
"""
简单的SQLite到PostgreSQL数据迁移脚本
"""
import sqlite3
import os
import sys
import django
from decimal import Decimal
from datetime import datetime

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from django.db import transaction
from django.contrib.auth import get_user_model
from apps.payments.models import PaymentMethod
from apps.chat.models import ChatRoom, ChatMessage

User = get_user_model()


def migrate_from_sqlite():
    """从SQLite迁移数据到PostgreSQL"""
    sqlite_path = '/Users/glod_bar/Documents/data/lottry/lottery_django/db.sqlite3'
    
    if not os.path.exists(sqlite_path):
        print(f"SQLite文件不存在: {sqlite_path}")
        return
    
    # 连接SQLite数据库
    conn = sqlite3.connect(sqlite_path)
    cursor = conn.cursor()
    
    try:
        with transaction.atomic():
            # 1. 迁移用户数据
            print("开始迁移用户数据...")
            cursor.execute("SELECT * FROM user")
            users = cursor.fetchall()
            
            # 获取列名
            cursor.execute("PRAGMA table_info(user)")
            columns = [row[1] for row in cursor.fetchall()]
            
            migrated_users = 0
            for user_data in users:
                user_dict = dict(zip(columns, user_data))
                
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
                
                migrated_users += 1
                print(f"迁移用户: {user.username}")
            
            print(f"用户数据迁移完成，共迁移 {migrated_users} 个用户")
            
            # 2. 创建默认支付方式
            print("创建默认支付方式...")
            if not PaymentMethod.objects.exists():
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
            
            # 3. 迁移聊天室数据
            print("开始迁移聊天室数据...")
            try:
                cursor.execute("SELECT * FROM chat_rooms")
                rooms = cursor.fetchall()
                
                if rooms:
                    cursor.execute("PRAGMA table_info(chat_rooms)")
                    room_columns = [row[1] for row in cursor.fetchall()]
                    
                    migrated_rooms = 0
                    for room_data in rooms:
                        room_dict = dict(zip(room_columns, room_data))
                        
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
                        migrated_rooms += 1
                        print(f"迁移聊天室: {room_dict['name']}")
                    
                    print(f"聊天室数据迁移完成，共迁移 {migrated_rooms} 个聊天室")
                
            except Exception as e:
                print(f"迁移聊天室数据失败: {e}")
            
            # 4. 迁移聊天消息数据
            print("开始迁移聊天消息数据...")
            try:
                cursor.execute("SELECT * FROM chat_messages")
                messages = cursor.fetchall()
                
                if messages:
                    cursor.execute("PRAGMA table_info(chat_messages)")
                    message_columns = [row[1] for row in cursor.fetchall()]
                    
                    migrated_messages = 0
                    for message_data in messages:
                        message_dict = dict(zip(message_columns, message_data))
                        
                        # 检查消息是否已存在
                        if ChatMessage.objects.filter(id=message_dict['id']).exists():
                            continue
                        
                        # 获取用户
                        user = User.objects.filter(id=message_dict['sender_id']).first()
                        if not user:
                            continue
                        
                        # 获取聊天室
                        room = ChatRoom.objects.filter(id=message_dict['room_id']).first()
                        if not room:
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
                        migrated_messages += 1
                        print(f"迁移聊天消息: {message_dict['id']}")
                    
                    print(f"聊天消息数据迁移完成，共迁移 {migrated_messages} 条消息")
                
            except Exception as e:
                print(f"迁移聊天消息数据失败: {e}")
        
        print("数据迁移完成！")
        
    except Exception as e:
        print(f"数据迁移失败: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        conn.close()


if __name__ == '__main__':
    migrate_from_sqlite()
