"""
聊天室WebSocket消费者
"""
import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from .models import ChatRoom, ChatRoomMember, ChatMessage
from .services import ChatMessageService

logger = logging.getLogger('lottery_django.chat')
User = get_user_model()


class ChatConsumer(AsyncWebsocketConsumer):
    """聊天室WebSocket消费者"""
    
    async def connect(self):
        """连接WebSocket"""
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'chat_{self.room_id}'
        
        try:
            # 检查用户是否已登录。如果不是认证用户，仍然允许连接，但会以匿名用户处理。
            if not self.scope['user'].is_authenticated:
                logger.info(f"未认证用户（或匿名用户）连接聊天室 {self.room_id}")
                # 对于匿名用户，不强制关闭连接，而是允许他们作为匿名用户加入。
                # 权限控制将在后续消息处理中实现。
            else: # 如果是认证用户，则检查是否是成员
                # 检查用户是否是聊天室成员
                is_member = await self.check_member()
                if not is_member:
                    logger.warning(f"用户 {self.scope['user'].username} 不是聊天室 {self.room_id} 的成员")
                    await self.close(code=4002)  # 自定义关闭代码
                    return
            
            # 加入房间组 (无论是认证用户还是匿名用户)
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            
            await self.accept()
            
            # 发送连接成功消息
            await self.send(text_data=json.dumps({
                'type': 'connection_established',
                'message': '连接成功'
            }))
            
            username = getattr(self.scope['user'], 'username', '匿名用户')
            logger.info(f"用户 {username} 成功连接到聊天室 {self.room_id}")
            
        except Exception as e:
            logger.error(f"WebSocket连接失败: {e}")
            await self.close(code=4000)  # 自定义关闭代码
    
    async def disconnect(self, close_code):
        """断开WebSocket连接"""
        try:
            # 检查是否有room_group_name属性
            if hasattr(self, 'room_group_name') and self.room_group_name:
                # 离开房间组
                await self.channel_layer.group_discard(
                    self.room_group_name,
                    self.channel_name
                )
            
            # 记录断开原因
            if close_code == 4001:
                logger.info(f"用户未认证，断开聊天室 {getattr(self, 'room_id', 'unknown')} 连接")
            elif close_code == 4002:
                logger.info(f"用户不是成员，断开聊天室 {getattr(self, 'room_id', 'unknown')} 连接")
            elif close_code == 4000:
                logger.info(f"连接异常，断开聊天室 {getattr(self, 'room_id', 'unknown')} 连接")
            else:
                username = getattr(self.scope.get('user', {}), 'username', 'unknown')
                logger.info(f"用户 {username} 断开聊天室 {getattr(self, 'room_id', 'unknown')} 连接，关闭代码: {close_code}")
                
        except Exception as e:
            logger.error(f"断开WebSocket连接时发生错误: {e}")
    
    async def receive(self, text_data):
        """接收WebSocket消息"""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            if message_type == 'chat_message':
                await self.handle_chat_message(data)
            elif message_type == 'typing':
                await self.handle_typing(data)
            elif message_type == 'ping':
                await self.handle_ping(data)
            else:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': '未知的消息类型'
                }))
                
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': '无效的JSON格式'
            }))
        except Exception as e:
            logger.error(f"处理WebSocket消息失败: {e}")
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': '处理消息失败'
            }))
    
    async def handle_chat_message(self, data):
        """处理聊天消息"""
        try:
            content = data.get('content')
            message_type = data.get('message_type', 'text')
            reply_to_id = data.get('reply_to')
            
            if not content:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': '消息内容不能为空'
                }))
                return
            
            # 获取聊天室
            chatroom = await self.get_chatroom()
            if not chatroom:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': '聊天室不存在'
                }))
                return
            
            # 获取回复消息
            reply_to = None
            if reply_to_id:
                reply_to = await self.get_message(reply_to_id)
            
            # 使用 sync_to_async 创建消息
            try:
                message = await self.create_message_sync(
                    chatroom=chatroom,
                    content=content,
                    message_type=message_type,
                    reply_to=reply_to
                )
                
                if message:
                    logger.info(f"消息创建成功: {message.id}")
                    self.message_created = True  # 设置消息创建标志
                    
                    # 序列化消息数据
                    message_data = {
                        'type': 'chat_message',
                        'id': message.id,
                        'sender': message.sender.username if message.sender else '系统',
                        'sender_id': message.sender.id if message.sender else None,
                        'content': message.content,
                        'message_type': message.message_type,
                        'created_at': message.created_at.isoformat() if message.created_at else None,
                        'reply_to': message.reply_to.id if message.reply_to else None,
                        'is_edited': message.is_edited,
                        'edited_at': message.edited_at.isoformat() if message.edited_at else None
                    }
                    
                    # 广播消息到房间组
                    await self.channel_layer.group_send(
                        self.room_group_name,
                        {
                            'type': 'chat_message',
                            'message': message_data
                        }
                    )
                    logger.info(f"消息已广播到房间组: {self.room_group_name}")
                else:
                    await self.send(text_data=json.dumps({
                        'type': 'error',
                        'message': '创建消息失败'
                    }))
                    
            except Exception as e:
                logger.error(f"创建消息失败: {e}", exc_info=True)
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': f'发送消息失败: {str(e)}'
                }))
                
        except Exception as e:
            logger.error(f"处理聊天消息失败: {e}")
            # 只在真正失败时发送错误消息
            if not hasattr(self, 'message_created') or not self.message_created:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': '发送消息失败'
                }))
    
    async def handle_typing(self, data):
        """处理正在输入状态"""
        try:
            is_typing = data.get('is_typing', False)
            
            # 广播正在输入状态
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'typing',
                    'user': self.scope['user'].username,
                    'is_typing': is_typing
                }
            )
            
        except Exception as e:
            logger.error(f"处理正在输入状态失败: {e}")
    
    async def handle_ping(self, data):
        """处理心跳包"""
        await self.send(text_data=json.dumps({
            'type': 'pong',
            'timestamp': data.get('timestamp')
        }))
    
    async def chat_message(self, event):
        """接收聊天消息"""
        try:
            message = event['message']
            
            # 如果消息已经是序列化的字典，直接发送
            if isinstance(message, dict):
                await self.send(text_data=json.dumps(message))
            else:
                # 序列化消息数据
                message_data = {
                    'type': 'chat_message',
                    'id': message.id,
                    'sender': message.sender.username if message.sender else '系统',
                    'sender_id': message.sender.id if message.sender else None,
                    'content': message.content,
                    'message_type': message.message_type,
                    'created_at': message.created_at.isoformat() if message.created_at else None,
                    'reply_to': message.reply_to.id if message.reply_to else None,
                    'is_edited': message.is_edited,
                    'edited_at': message.edited_at.isoformat() if message.edited_at else None
                }
                
                await self.send(text_data=json.dumps(message_data))
        except Exception as e:
            logger.error(f"发送聊天消息失败: {e}")
            # 发送错误消息
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': '消息发送失败'
            }))
    
    async def typing(self, event):
        """接收正在输入状态"""
        typing_data = {
            'type': 'typing',
            'user': event['user'],
            'is_typing': event['is_typing']
        }
        
        await self.send(text_data=json.dumps(typing_data))
    
    async def system_message(self, event):
        """接收系统消息"""
        await self.send(text_data=json.dumps({
            'type': 'system_message',
            'message': event['message']
        }))
    
    @database_sync_to_async
    def check_member(self):
        """检查用户是否是聊天室成员"""
        try:
            return ChatRoomMember.objects.filter(
                chatroom_id=self.room_id,
                user=self.scope['user'],
                status='active'
            ).exists()
        except Exception:
            return False
    
    @database_sync_to_async
    def get_chatroom(self):
        """获取聊天室"""
        try:
            return ChatRoom.objects.get(id=self.room_id)
        except ChatRoom.DoesNotExist:
            return None
    
    @database_sync_to_async
    def get_message(self, message_id):
        """获取消息"""
        try:
            return ChatMessage.objects.get(id=message_id)
        except ChatMessage.DoesNotExist:
            return None
    
    @database_sync_to_async
    def create_message_sync(self, chatroom, content, message_type, reply_to):
        """同步创建消息"""
        try:
            from apps.chat.models import ChatMessage
            from django.db import transaction
            
            with transaction.atomic():
                # 创建消息
                message = ChatMessage.objects.create(
                    chatroom=chatroom,
                    sender=self.scope['user'] if self.scope['user'].is_authenticated else None,
                    content=content,
                    message_type=message_type,
                    reply_to=reply_to
                )
                
                # 更新聊天室消息数量
                chatroom.message_count += 1
                chatroom.save(update_fields=['message_count'])
                
                return message
                
        except Exception as e:
            logger.error(f"创建消息失败: {e}", exc_info=True)
            return None
