"""
WebSocket消费者
"""
import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.utils import timezone
from typing import Dict, Any, Optional

from .connection_manager import ConnectionManager
from .middleware import WebSocketAuthMiddleware

User = get_user_model()
logger = logging.getLogger('lottery_django.websocket')


class BaseWebSocketConsumer(AsyncWebsocketConsumer):
    """
    WebSocket消费者基类
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.connection_manager = ConnectionManager()
        self.user = None
        self.group_name = None
    
    async def connect(self):
        """连接建立时调用"""
        try:
            # 获取用户信息
            self.user = await self.get_user_from_scope()
            
            # 设置组名
            self.group_name = await self.get_group_name()
            
            # 加入组
            await self.channel_layer.group_add(
                self.group_name,
                self.channel_name
            )
            
            # 接受连接
            await self.accept()
            
            # 注册连接
            await self.connection_manager.add_connection(
                self.channel_name,
                self.user,
                self.group_name
            )
            
            # 发送连接成功消息
            await self.send(text_data=json.dumps({
                'type': 'connection_established',
                'message': 'WebSocket连接已建立',
                'timestamp': timezone.now().isoformat(),
                'user_id': self.user.id if self.user else None
            }))
            
            logger.info(f"WebSocket连接建立: {self.channel_name}, 用户: {self.user}")
            
        except Exception as e:
            logger.error(f"WebSocket连接失败: {e}")
            await self.close()
    
    async def disconnect(self, close_code):
        """连接断开时调用"""
        try:
            # 从组中移除
            if self.group_name:
                await self.channel_layer.group_discard(
                    self.group_name,
                    self.channel_name
                )
            
            # 注销连接
            await self.connection_manager.remove_connection(self.channel_name)
            
            logger.info(f"WebSocket连接断开: {self.channel_name}, 代码: {close_code}")
            
        except Exception as e:
            logger.error(f"WebSocket断开连接异常: {e}")
    
    async def receive(self, text_data):
        """接收消息时调用"""
        try:
            data = json.loads(text_data)
            message_type = data.get('type', 'message')
            
            # 处理不同类型的消息
            if message_type == 'ping':
                await self.handle_ping(data)
            elif message_type == 'subscribe':
                await self.handle_subscribe(data)
            elif message_type == 'unsubscribe':
                await self.handle_unsubscribe(data)
            else:
                await self.handle_message(data)
                
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': '无效的JSON格式',
                'timestamp': timezone.now().isoformat()
            }))
        except Exception as e:
            logger.error(f"WebSocket消息处理异常: {e}")
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': '消息处理失败',
                'timestamp': timezone.now().isoformat()
            }))
    
    async def handle_ping(self, data):
        """处理ping消息"""
        await self.send(text_data=json.dumps({
            'type': 'pong',
            'timestamp': timezone.now().isoformat()
        }))
    
    async def handle_subscribe(self, data):
        """处理订阅消息"""
        topic = data.get('topic')
        if topic:
            await self.channel_layer.group_add(
                f"{self.group_name}_{topic}",
                self.channel_name
            )
            await self.send(text_data=json.dumps({
                'type': 'subscribed',
                'topic': topic,
                'timestamp': timezone.now().isoformat()
            }))
    
    async def handle_unsubscribe(self, data):
        """处理取消订阅消息"""
        topic = data.get('topic')
        if topic:
            await self.channel_layer.group_discard(
                f"{self.group_name}_{topic}",
                self.channel_name
            )
            await self.send(text_data=json.dumps({
                'type': 'unsubscribed',
                'topic': topic,
                'timestamp': timezone.now().isoformat()
            }))
    
    async def handle_message(self, data):
        """处理普通消息"""
        await self.send(text_data=json.dumps({
            'type': 'message_received',
            'message': '消息已接收',
            'timestamp': timezone.now().isoformat()
        }))
    
    async def send_message(self, message: Dict[str, Any]):
        """发送消息到客户端"""
        await self.send(text_data=json.dumps(message))
    
    async def send_group_message(self, group_name: str, message: Dict[str, Any]):
        """发送消息到组"""
        await self.channel_layer.group_send(
            group_name,
            {
                'type': 'group_message',
                'message': message
            }
        )
    
    async def group_message(self, event):
        """处理组消息"""
        message = event['message']
        await self.send(text_data=json.dumps(message))
    
    @database_sync_to_async
    def get_user_from_scope(self) -> Optional[User]:
        """从scope中获取用户"""
        if hasattr(self.scope, 'user') and self.scope['user'].is_authenticated:
            return self.scope['user']
        return None
    
    async def get_group_name(self) -> str:
        """获取组名"""
        return f"websocket_{self.__class__.__name__.lower()}"


class LotteryConsumer(BaseWebSocketConsumer):
    """
    彩票WebSocket消费者
    """
    
    async def get_group_name(self) -> str:
        """获取彩票组名"""
        lottery_type = self.scope['url_route']['kwargs'].get('lottery_type', 'all')
        return f"lottery_{lottery_type}"
    
    async def handle_message(self, data):
        """处理彩票相关消息"""
        message_type = data.get('type')
        
        if message_type == 'get_results':
            await self.handle_get_results(data)
        elif message_type == 'get_history':
            await self.handle_get_history(data)
        else:
            await super().handle_message(data)
    
    async def handle_get_results(self, data):
        """处理获取开奖结果请求"""
        lottery_type = data.get('lottery_type', 'ssc')
        draw_number = data.get('draw_number')
        
        # 这里应该从数据库获取开奖结果
        # 暂时返回模拟数据
        await self.send_message({
            'type': 'lottery_results',
            'lottery_type': lottery_type,
            'draw_number': draw_number,
            'results': {
                'numbers': ['1', '2', '3', '4', '5'],
                'status': 'drawn',
                'draw_time': timezone.now().isoformat()
            },
            'timestamp': timezone.now().isoformat()
        })
    
    async def handle_get_history(self, data):
        """处理获取历史记录请求"""
        lottery_type = data.get('lottery_type', 'ssc')
        limit = data.get('limit', 10)
        
        # 这里应该从数据库获取历史记录
        # 暂时返回模拟数据
        history = []
        for i in range(limit):
            history.append({
                'draw_number': f'2025011700{i}',
                'numbers': [str(j) for j in range(5)],
                'draw_time': timezone.now().isoformat()
            })
        
        await self.send_message({
            'type': 'lottery_history',
            'lottery_type': lottery_type,
            'history': history,
            'timestamp': timezone.now().isoformat()
        })


class BettingConsumer(BaseWebSocketConsumer):
    """
    投注WebSocket消费者
    """
    
    async def get_group_name(self) -> str:
        """获取投注组名"""
        user_id = self.scope['url_route']['kwargs'].get('user_id')
        if user_id:
            return f"betting_user_{user_id}"
        return f"betting_user_{self.user.id}" if self.user else "betting_all"
    
    async def handle_message(self, data):
        """处理投注相关消息"""
        message_type = data.get('type')
        
        if message_type == 'get_bets':
            await self.handle_get_bets(data)
        elif message_type == 'get_balance':
            await self.handle_get_balance(data)
        else:
            await super().handle_message(data)
    
    async def handle_get_bets(self, data):
        """处理获取投注记录请求"""
        status = data.get('status', 'all')
        limit = data.get('limit', 10)
        
        # 这里应该从数据库获取投注记录
        # 暂时返回模拟数据
        bets = []
        for i in range(limit):
            bets.append({
                'id': i + 1,
                'lottery_type': 'ssc',
                'bet_amount': 10.00,
                'status': 'pending',
                'create_time': timezone.now().isoformat()
            })
        
        await self.send_message({
            'type': 'betting_records',
            'bets': bets,
            'timestamp': timezone.now().isoformat()
        })
    
    async def handle_get_balance(self, data):
        """处理获取余额请求"""
        # 这里应该从数据库获取用户余额
        # 暂时返回模拟数据
        await self.send_message({
            'type': 'user_balance',
            'balance': {
                'available': 1000.00,
                'frozen': 50.00,
                'total': 1050.00
            },
            'timestamp': timezone.now().isoformat()
        })


class SportsConsumer(BaseWebSocketConsumer):
    """
    体育数据WebSocket消费者
    """
    
    async def get_group_name(self) -> str:
        """获取体育数据组名"""
        league_id = self.scope['url_route']['kwargs'].get('league_id')
        match_id = self.scope['url_route']['kwargs'].get('match_id')
        
        if match_id:
            return f"sports_match_{match_id}"
        elif league_id:
            return f"sports_league_{league_id}"
        return "sports_all"
    
    async def handle_message(self, data):
        """处理体育数据相关消息"""
        message_type = data.get('type')
        
        if message_type == 'get_matches':
            await self.handle_get_matches(data)
        elif message_type == 'get_odds':
            await self.handle_get_odds(data)
        else:
            await super().handle_message(data)
    
    async def handle_get_matches(self, data):
        """处理获取比赛数据请求"""
        league_id = data.get('league_id')
        status = data.get('status', 'active')
        
        # 这里应该从数据库获取比赛数据
        # 暂时返回模拟数据
        matches = []
        for i in range(5):
            matches.append({
                'id': i + 1,
                'home_team': f'主队{i+1}',
                'away_team': f'客队{i+1}',
                'status': 'active',
                'start_time': timezone.now().isoformat()
            })
        
        await self.send_message({
            'type': 'sports_matches',
            'matches': matches,
            'timestamp': timezone.now().isoformat()
        })
    
    async def handle_get_odds(self, data):
        """处理获取赔率数据请求"""
        match_id = data.get('match_id')
        market_type = data.get('market_type', 'match_winner')
        
        # 这里应该从数据库获取赔率数据
        # 暂时返回模拟数据
        await self.send_message({
            'type': 'sports_odds',
            'match_id': match_id,
            'market_type': market_type,
            'odds': {
                'home_win': 1.85,
                'draw': 3.20,
                'away_win': 4.50
            },
            'timestamp': timezone.now().isoformat()
        })


class NotificationConsumer(BaseWebSocketConsumer):
    """
    通知WebSocket消费者
    """
    
    async def get_group_name(self) -> str:
        """获取通知组名"""
        user_id = self.scope['url_route']['kwargs'].get('user_id')
        if user_id:
            return f"notifications_user_{user_id}"
        return f"notifications_user_{self.user.id}" if self.user else "notifications_all"
    
    async def handle_message(self, data):
        """处理通知相关消息"""
        message_type = data.get('type')
        
        if message_type == 'get_notifications':
            await self.handle_get_notifications(data)
        elif message_type == 'mark_read':
            await self.handle_mark_read(data)
        else:
            await super().handle_message(data)
    
    async def handle_get_notifications(self, data):
        """处理获取通知请求"""
        limit = data.get('limit', 10)
        
        # 这里应该从数据库获取通知数据
        # 暂时返回模拟数据
        notifications = []
        for i in range(limit):
            notifications.append({
                'id': i + 1,
                'title': f'通知标题{i+1}',
                'content': f'通知内容{i+1}',
                'type': 'info',
                'is_read': False,
                'create_time': timezone.now().isoformat()
            })
        
        await self.send_message({
            'type': 'notifications',
            'notifications': notifications,
            'timestamp': timezone.now().isoformat()
        })
    
    async def handle_mark_read(self, data):
        """处理标记已读请求"""
        notification_id = data.get('notification_id')
        
        # 这里应该更新数据库中的通知状态
        await self.send_message({
            'type': 'notification_marked_read',
            'notification_id': notification_id,
            'timestamp': timezone.now().isoformat()
        })


class SystemConsumer(BaseWebSocketConsumer):
    """
    系统WebSocket消费者
    """
    
    async def get_group_name(self) -> str:
        """获取系统组名"""
        return "system_all"
    
    async def handle_message(self, data):
        """处理系统相关消息"""
        message_type = data.get('type')
        
        if message_type == 'get_status':
            await self.handle_get_status(data)
        elif message_type == 'get_stats':
            await self.handle_get_stats(data)
        else:
            await super().handle_message(data)
    
    async def handle_get_status(self, data):
        """处理获取系统状态请求"""
        # 这里应该获取系统状态信息
        # 暂时返回模拟数据
        await self.send_message({
            'type': 'system_status',
            'status': {
                'server': 'online',
                'database': 'online',
                'redis': 'online',
                'celery': 'online'
            },
            'timestamp': timezone.now().isoformat()
        })
    
    async def handle_get_stats(self, data):
        """处理获取系统统计请求"""
        # 这里应该获取系统统计信息
        # 暂时返回模拟数据
        await self.send_message({
            'type': 'system_stats',
            'stats': {
                'online_users': 150,
                'total_bets': 1000,
                'total_amount': 50000.00,
                'active_matches': 25
            },
            'timestamp': timezone.now().isoformat()
        })
