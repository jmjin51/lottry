"""
实时数据推送器
"""
import json
import logging
import asyncio
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timezone
from enum import Enum
from dataclasses import dataclass
from channels.layers import get_channel_layer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.utils import timezone as django_timezone

User = get_user_model()
logger = logging.getLogger('lottery_django.websocket')


class PushPriority(Enum):
    """推送优先级"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4


class PushType(Enum):
    """推送类型"""
    LOTTERY_RESULT = "lottery_result"
    BETTING_STATUS = "betting_status"
    SPORTS_SCORE = "sports_score"
    SYSTEM_NOTIFICATION = "system_notification"
    USER_MESSAGE = "user_message"
    BALANCE_UPDATE = "balance_update"
    ODDS_UPDATE = "odds_update"


@dataclass
class PushMessage:
    """推送消息数据类"""
    type: PushType
    priority: PushPriority
    data: Dict[str, Any]
    target_users: Optional[List[int]] = None
    target_groups: Optional[List[str]] = None
    target_channels: Optional[List[str]] = None
    timestamp: Optional[datetime] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = django_timezone.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'type': self.type.value,
            'priority': self.priority.value,
            'data': self.data,
            'target_users': self.target_users,
            'target_groups': self.target_groups,
            'target_channels': self.target_channels,
            'timestamp': self.timestamp.isoformat()
        }


class BasePusher:
    """推送器基类"""
    
    def __init__(self):
        self.channel_layer = get_channel_layer()
        self.push_queue = asyncio.Queue()
        self.is_running = False
        self.push_stats = {
            'total_pushes': 0,
            'successful_pushes': 0,
            'failed_pushes': 0,
            'by_type': {},
            'by_priority': {}
        }
    
    async def start(self):
        """启动推送器"""
        if not self.is_running:
            self.is_running = True
            asyncio.create_task(self._process_push_queue())
            logger.info("推送器已启动")
    
    async def stop(self):
        """停止推送器"""
        self.is_running = False
        logger.info("推送器已停止")
    
    async def push(self, message: PushMessage):
        """推送消息"""
        try:
            await self.push_queue.put(message)
            self.push_stats['total_pushes'] += 1
            
            # 更新类型统计
            push_type = message.type.value
            if push_type not in self.push_stats['by_type']:
                self.push_stats['by_type'][push_type] = 0
            self.push_stats['by_type'][push_type] += 1
            
            # 更新优先级统计
            priority = message.priority.value
            if priority not in self.push_stats['by_priority']:
                self.push_stats['by_priority'][priority] = 0
            self.push_stats['by_priority'][priority] += 1
            
            logger.debug(f"消息已加入推送队列: {message.type.value}")
            
        except Exception as e:
            logger.error(f"推送消息失败: {e}")
            self.push_stats['failed_pushes'] += 1
    
    async def _process_push_queue(self):
        """处理推送队列"""
        while self.is_running:
            try:
                # 获取消息（带超时）
                message = await asyncio.wait_for(
                    self.push_queue.get(), 
                    timeout=1.0
                )
                
                # 处理消息
                await self._handle_message(message)
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"处理推送队列异常: {e}")
    
    async def _handle_message(self, message: PushMessage):
        """处理单个消息"""
        try:
            # 根据目标类型推送
            if message.target_channels:
                await self._push_to_channels(message)
            elif message.target_users:
                await self._push_to_users(message)
            elif message.target_groups:
                await self._push_to_groups(message)
            else:
                await self._push_to_all(message)
            
            self.push_stats['successful_pushes'] += 1
            logger.debug(f"消息推送成功: {message.type.value}")
            
        except Exception as e:
            logger.error(f"处理消息失败: {e}")
            self.push_stats['failed_pushes'] += 1
    
    async def _push_to_channels(self, message: PushMessage):
        """推送到指定通道"""
        for channel_name in message.target_channels:
            await self.channel_layer.send(channel_name, {
                'type': 'websocket.send',
                'text': json.dumps(message.to_dict())
            })
    
    async def _push_to_users(self, message: PushMessage):
        """推送到指定用户"""
        for user_id in message.target_users:
            group_name = f"user_{user_id}"
            await self.channel_layer.group_send(group_name, {
                'type': 'websocket.send',
                'text': json.dumps(message.to_dict())
            })
    
    async def _push_to_groups(self, message: PushMessage):
        """推送到指定组"""
        for group_name in message.target_groups:
            await self.channel_layer.group_send(group_name, {
                'type': 'websocket.send',
                'text': json.dumps(message.to_dict())
            })
    
    async def _push_to_all(self, message: PushMessage):
        """推送到所有连接"""
        await self.channel_layer.group_send("all_connections", {
            'type': 'websocket.send',
            'text': json.dumps(message.to_dict())
        })
    
    def get_stats(self) -> Dict[str, Any]:
        """获取推送统计信息"""
        return {
            **self.push_stats,
            'is_running': self.is_running,
            'queue_size': self.push_queue.qsize(),
            'timestamp': django_timezone.now().isoformat()
        }


class LotteryPusher(BasePusher):
    """彩票推送器"""
    
    async def push_lottery_result(self, lottery_type: str, draw_number: str, 
                                results: Dict[str, Any], target_users: Optional[List[int]] = None):
        """推送彩票开奖结果"""
        message = PushMessage(
            type=PushType.LOTTERY_RESULT,
            priority=PushPriority.HIGH,
            data={
                'lottery_type': lottery_type,
                'draw_number': draw_number,
                'results': results,
                'draw_time': django_timezone.now().isoformat()
            },
            target_users=target_users
        )
        await self.push(message)
    
    async def push_lottery_status(self, lottery_type: str, status: str, 
                               target_users: Optional[List[int]] = None):
        """推送彩票状态更新"""
        message = PushMessage(
            type=PushType.SYSTEM_NOTIFICATION,
            priority=PushPriority.NORMAL,
            data={
                'lottery_type': lottery_type,
                'status': status,
                'message': f'{lottery_type} 状态更新: {status}'
            },
            target_users=target_users
        )
        await self.push(message)


class BettingPusher(BasePusher):
    """投注推送器"""
    
    async def push_betting_status(self, bet_id: int, user_id: int, 
                                status: str, details: Optional[Dict[str, Any]] = None):
        """推送投注状态更新"""
        message = PushMessage(
            type=PushType.BETTING_STATUS,
            priority=PushPriority.HIGH,
            data={
                'bet_id': bet_id,
                'status': status,
                'details': details or {},
                'update_time': django_timezone.now().isoformat()
            },
            target_users=[user_id]
        )
        await self.push(message)
    
    async def push_balance_update(self, user_id: int, balance_change: float, 
                                new_balance: float, reason: str):
        """推送余额更新"""
        message = PushMessage(
            type=PushType.BALANCE_UPDATE,
            priority=PushPriority.HIGH,
            data={
                'balance_change': balance_change,
                'new_balance': new_balance,
                'reason': reason,
                'update_time': django_timezone.now().isoformat()
            },
            target_users=[user_id]
        )
        await self.push(message)
    
    async def push_odds_update(self, match_id: int, market_type: str, 
                             odds: Dict[str, float], target_users: Optional[List[int]] = None):
        """推送赔率更新"""
        message = PushMessage(
            type=PushType.ODDS_UPDATE,
            priority=PushPriority.NORMAL,
            data={
                'match_id': match_id,
                'market_type': market_type,
                'odds': odds,
                'update_time': django_timezone.now().isoformat()
            },
            target_users=target_users
        )
        await self.push(message)


class SportsPusher(BasePusher):
    """体育数据推送器"""
    
    async def push_score_update(self, match_id: int, home_score: int, 
                              away_score: int, match_status: str,
                              target_users: Optional[List[int]] = None):
        """推送比分更新"""
        message = PushMessage(
            type=PushType.SPORTS_SCORE,
            priority=PushPriority.HIGH,
            data={
                'match_id': match_id,
                'home_score': home_score,
                'away_score': away_score,
                'match_status': match_status,
                'update_time': django_timezone.now().isoformat()
            },
            target_users=target_users
        )
        await self.push(message)
    
    async def push_match_status(self, match_id: int, status: str, 
                              target_users: Optional[List[int]] = None):
        """推送比赛状态更新"""
        message = PushMessage(
            type=PushType.SYSTEM_NOTIFICATION,
            priority=PushPriority.NORMAL,
            data={
                'match_id': match_id,
                'status': status,
                'message': f'比赛 {match_id} 状态更新: {status}'
            },
            target_users=target_users
        )
        await self.push(message)


class NotificationPusher(BasePusher):
    """通知推送器"""
    
    async def push_system_notification(self, title: str, content: str, 
                                    notification_type: str = 'info',
                                    target_users: Optional[List[int]] = None,
                                    priority: PushPriority = PushPriority.NORMAL):
        """推送系统通知"""
        message = PushMessage(
            type=PushType.SYSTEM_NOTIFICATION,
            priority=priority,
            data={
                'title': title,
                'content': content,
                'type': notification_type,
                'create_time': django_timezone.now().isoformat()
            },
            target_users=target_users
        )
        await self.push(message)
    
    async def push_user_message(self, user_id: int, title: str, content: str, 
                              message_type: str = 'info'):
        """推送用户消息"""
        message = PushMessage(
            type=PushType.USER_MESSAGE,
            priority=PushPriority.NORMAL,
            data={
                'title': title,
                'content': content,
                'type': message_type,
                'create_time': django_timezone.now().isoformat()
            },
            target_users=[user_id]
        )
        await self.push(message)
    
    async def push_broadcast_message(self, title: str, content: str, 
                                   message_type: str = 'info',
                                   priority: PushPriority = PushPriority.NORMAL):
        """推送广播消息"""
        message = PushMessage(
            type=PushType.SYSTEM_NOTIFICATION,
            priority=priority,
            data={
                'title': title,
                'content': content,
                'type': message_type,
                'create_time': django_timezone.now().isoformat()
            }
        )
        await self.push(message)


class PushManager:
    """推送管理器"""
    
    def __init__(self):
        self.pushers = {
            'lottery': LotteryPusher(),
            'betting': BettingPusher(),
            'sports': SportsPusher(),
            'notification': NotificationPusher()
        }
        self.is_running = False
    
    async def start(self):
        """启动所有推送器"""
        if not self.is_running:
            self.is_running = True
            for pusher in self.pushers.values():
                await pusher.start()
            logger.info("推送管理器已启动")
    
    async def stop(self):
        """停止所有推送器"""
        if self.is_running:
            self.is_running = False
            for pusher in self.pushers.values():
                await pusher.stop()
            logger.info("推送管理器已停止")
    
    def get_pusher(self, pusher_type: str) -> Optional[BasePusher]:
        """获取指定类型的推送器"""
        return self.pushers.get(pusher_type)
    
    def get_all_stats(self) -> Dict[str, Any]:
        """获取所有推送器统计信息"""
        stats = {
            'manager_running': self.is_running,
            'pushers': {}
        }
        
        for name, pusher in self.pushers.items():
            stats['pushers'][name] = pusher.get_stats()
        
        return stats


# 全局推送管理器实例
push_manager = PushManager()
