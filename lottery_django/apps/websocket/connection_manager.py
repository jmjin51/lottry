"""
WebSocket连接管理器
"""
import asyncio
import logging
from typing import Dict, Set, Optional, List
from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()
logger = logging.getLogger('lottery_django.websocket')


class ConnectionManager:
    """
    WebSocket连接管理器
    """
    
    def __init__(self):
        # 存储连接信息
        self.connections: Dict[str, Dict] = {}
        # 存储用户连接
        self.user_connections: Dict[int, Set[str]] = {}
        # 存储组连接
        self.group_connections: Dict[str, Set[str]] = {}
        # 连接统计
        self.stats = {
            'total_connections': 0,
            'active_connections': 0,
            'total_users': 0,
            'active_users': 0
        }
        # 心跳检查任务
        self.heartbeat_task = None
        # 延迟启动心跳检查
        self._heartbeat_started = False
    
    async def add_connection(self, channel_name: str, user: Optional[User], group_name: str):
        """
        添加连接
        
        Args:
            channel_name: 通道名称
            user: 用户对象
            group_name: 组名称
        """
        try:
            connection_info = {
                'channel_name': channel_name,
                'user': user,
                'group_name': group_name,
                'connected_at': timezone.now(),
                'last_heartbeat': timezone.now(),
                'is_active': True
            }
            
            # 添加连接
            self.connections[channel_name] = connection_info
            
            # 添加用户连接
            if user:
                if user.id not in self.user_connections:
                    self.user_connections[user.id] = set()
                self.user_connections[user.id].add(channel_name)
            
            # 添加组连接
            if group_name not in self.group_connections:
                self.group_connections[group_name] = set()
            self.group_connections[group_name].add(channel_name)
            
            # 更新统计
            self.stats['total_connections'] += 1
            self.stats['active_connections'] += 1
            
            if user and user.id not in self.user_connections:
                self.stats['total_users'] += 1
                self.stats['active_users'] += 1
            
            logger.info(f"连接已添加: {channel_name}, 用户: {user}, 组: {group_name}")
            
        except Exception as e:
            logger.error(f"添加连接失败: {e}")
    
    async def remove_connection(self, channel_name: str):
        """
        移除连接
        
        Args:
            channel_name: 通道名称
        """
        try:
            if channel_name not in self.connections:
                return
            
            connection_info = self.connections[channel_name]
            user = connection_info.get('user')
            group_name = connection_info.get('group_name')
            
            # 移除用户连接
            if user and user.id in self.user_connections:
                self.user_connections[user.id].discard(channel_name)
                if not self.user_connections[user.id]:
                    del self.user_connections[user.id]
                    self.stats['active_users'] -= 1
            
            # 移除组连接
            if group_name and group_name in self.group_connections:
                self.group_connections[group_name].discard(channel_name)
                if not self.group_connections[group_name]:
                    del self.group_connections[group_name]
            
            # 移除连接
            del self.connections[channel_name]
            
            # 更新统计
            self.stats['active_connections'] -= 1
            
            logger.info(f"连接已移除: {channel_name}")
            
        except Exception as e:
            logger.error(f"移除连接失败: {e}")
    
    async def update_heartbeat(self, channel_name: str):
        """
        更新心跳时间
        
        Args:
            channel_name: 通道名称
        """
        try:
            if channel_name in self.connections:
                self.connections[channel_name]['last_heartbeat'] = timezone.now()
                self.connections[channel_name]['is_active'] = True
        except Exception as e:
            logger.error(f"更新心跳失败: {e}")
    
    async def get_connection_info(self, channel_name: str) -> Optional[Dict]:
        """
        获取连接信息
        
        Args:
            channel_name: 通道名称
            
        Returns:
            连接信息字典
        """
        return self.connections.get(channel_name)
    
    async def get_user_connections(self, user_id: int) -> List[str]:
        """
        获取用户的所有连接
        
        Args:
            user_id: 用户ID
            
        Returns:
            连接通道名称列表
        """
        return list(self.user_connections.get(user_id, set()))
    
    async def get_group_connections(self, group_name: str) -> List[str]:
        """
        获取组的所有连接
        
        Args:
            group_name: 组名称
            
        Returns:
            连接通道名称列表
        """
        return list(self.group_connections.get(group_name, set()))
    
    async def get_active_connections(self) -> List[Dict]:
        """
        获取所有活跃连接
        
        Returns:
            活跃连接信息列表
        """
        active_connections = []
        for channel_name, info in self.connections.items():
            if info.get('is_active', False):
                active_connections.append({
                    'channel_name': channel_name,
                    'user_id': info['user'].id if info['user'] else None,
                    'group_name': info['group_name'],
                    'connected_at': info['connected_at'].isoformat(),
                    'last_heartbeat': info['last_heartbeat'].isoformat()
                })
        return active_connections
    
    async def get_connection_stats(self) -> Dict:
        """
        获取连接统计信息
        
        Returns:
            统计信息字典
        """
        return {
            'total_connections': self.stats['total_connections'],
            'active_connections': self.stats['active_connections'],
            'total_users': self.stats['total_users'],
            'active_users': self.stats['active_users'],
            'groups_count': len(self.group_connections),
            'timestamp': timezone.now().isoformat()
        }
    
    async def cleanup_inactive_connections(self):
        """
        清理非活跃连接
        """
        try:
            inactive_threshold = timezone.now() - timedelta(minutes=5)
            inactive_connections = []
            
            for channel_name, info in self.connections.items():
                if info['last_heartbeat'] < inactive_threshold:
                    inactive_connections.append(channel_name)
            
            for channel_name in inactive_connections:
                await self.remove_connection(channel_name)
            
            if inactive_connections:
                logger.info(f"清理了 {len(inactive_connections)} 个非活跃连接")
                
        except Exception as e:
            logger.error(f"清理非活跃连接失败: {e}")
    
    def start_heartbeat_check(self):
        """
        启动心跳检查任务
        """
        if not self._heartbeat_started:
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    self.heartbeat_task = asyncio.create_task(self._heartbeat_check_loop())
                    self._heartbeat_started = True
            except RuntimeError:
                # 没有运行的事件循环，延迟启动
                pass
    
    async def _heartbeat_check_loop(self):
        """
        心跳检查循环
        """
        while True:
            try:
                await asyncio.sleep(60)  # 每分钟检查一次
                await self.cleanup_inactive_connections()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"心跳检查异常: {e}")
    
    async def broadcast_to_group(self, group_name: str, message: Dict):
        """
        向组广播消息
        
        Args:
            group_name: 组名称
            message: 消息内容
        """
        try:
            connections = await self.get_group_connections(group_name)
            if connections:
                logger.info(f"向组 {group_name} 的 {len(connections)} 个连接广播消息")
                # 这里应该通过channel layer发送消息
                # 具体实现需要根据Django Channels的配置
        except Exception as e:
            logger.error(f"组广播消息失败: {e}")
    
    async def send_to_user(self, user_id: int, message: Dict):
        """
        向用户发送消息
        
        Args:
            user_id: 用户ID
            message: 消息内容
        """
        try:
            connections = await self.get_user_connections(user_id)
            if connections:
                logger.info(f"向用户 {user_id} 的 {len(connections)} 个连接发送消息")
                # 这里应该通过channel layer发送消息
                # 具体实现需要根据Django Channels的配置
        except Exception as e:
            logger.error(f"用户消息发送失败: {e}")
    
    async def send_to_connection(self, channel_name: str, message: Dict):
        """
        向特定连接发送消息
        
        Args:
            channel_name: 通道名称
            message: 消息内容
        """
        try:
            if channel_name in self.connections:
                logger.info(f"向连接 {channel_name} 发送消息")
                # 这里应该通过channel layer发送消息
                # 具体实现需要根据Django Channels的配置
        except Exception as e:
            logger.error(f"连接消息发送失败: {e}")


# 全局连接管理器实例
connection_manager = ConnectionManager()
