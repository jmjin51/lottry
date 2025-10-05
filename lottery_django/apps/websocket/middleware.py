"""
WebSocket中间件
"""
import json
import logging
from typing import Dict, Any, Optional
from channels.middleware import BaseMiddleware
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

User = get_user_model()
logger = logging.getLogger('lottery_django.websocket')


class WebSocketAuthMiddleware(BaseMiddleware):
    """
    WebSocket认证中间件
    """
    
    def __init__(self, inner):
        super().__init__(inner)
        self.jwt_auth = JWTAuthentication()
    
    async def __call__(self, scope, receive, send):
        """
        处理WebSocket连接认证
        """
        try:
            # 获取认证信息
            user = await self.get_user_from_scope(scope)
            scope['user'] = user
            
            # 继续处理
            return await super().__call__(scope, receive, send)
            
        except Exception as e:
            logger.error(f"WebSocket认证中间件异常: {e}")
            # 设置匿名用户
            scope['user'] = AnonymousUser()
            return await super().__call__(scope, receive, send)
    
    @database_sync_to_async
    def get_user_from_scope(self, scope) -> Optional[User]:
        """
        从scope中获取用户信息
        """
        try:
            # 从查询参数获取token
            query_string = scope.get('query_string', b'').decode()
            if 'token=' in query_string:
                token = query_string.split('token=')[1].split('&')[0]
                if token:
                    # 验证JWT token
                    validated_token = self.jwt_auth.get_validated_token(token)
                    user = self.jwt_auth.get_user(validated_token)
                    return user
            
            # 从headers获取token
            headers = dict(scope.get('headers', []))
            auth_header = headers.get(b'authorization', b'').decode()
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]
                validated_token = self.jwt_auth.get_validated_token(token)
                user = self.jwt_auth.get_user(validated_token)
                return user
            
            return AnonymousUser()
            
        except (InvalidToken, TokenError) as e:
            logger.warning(f"WebSocket token验证失败: {e}")
            return AnonymousUser()
        except Exception as e:
            logger.error(f"WebSocket用户获取异常: {e}")
            return AnonymousUser()
    
    async def log_connection_info(self, scope, user):
        """
        记录连接信息
        """
        try:
            client_ip = self.get_client_ip(scope)
            path = scope.get('path', '')
            
            logger.info(f"WebSocket连接: 用户={user}, IP={client_ip}, 路径={path}")
            
        except Exception as e:
            logger.error(f"记录连接信息失败: {e}")
    
    def get_client_ip(self, scope) -> str:
        """
        获取客户端IP地址
        """
        try:
            # 从headers获取真实IP
            headers = dict(scope.get('headers', []))
            x_forwarded_for = headers.get(b'x-forwarded-for', b'').decode()
            if x_forwarded_for:
                return x_forwarded_for.split(',')[0].strip()
            
            # 从client获取IP
            client = scope.get('client', [])
            if client:
                return client[0]
            
            return 'unknown'
            
        except Exception as e:
            logger.error(f"获取客户端IP失败: {e}")
            return 'unknown'


class WebSocketRateLimitMiddleware(BaseMiddleware):
    """
    WebSocket速率限制中间件
    """
    
    def __init__(self, inner):
        super().__init__(inner)
        self.connection_counts = {}
        self.max_connections_per_ip = 10
        self.max_connections_per_user = 5
    
    async def __call__(self, scope, receive, send):
        """
        处理WebSocket连接速率限制
        """
        try:
            # 获取客户端信息
            client_ip = self.get_client_ip(scope)
            user = scope.get('user')
            
            # 检查IP连接限制
            if not await self.check_ip_limit(client_ip):
                await self.send_error_response(send, "IP连接数超限")
                return
            
            # 检查用户连接限制
            if user and user.is_authenticated:
                if not await self.check_user_limit(user.id):
                    await self.send_error_response(send, "用户连接数超限")
                    return
            
            # 继续处理
            return await super().__call__(scope, receive, send)
            
        except Exception as e:
            logger.error(f"WebSocket速率限制中间件异常: {e}")
            return await super().__call__(scope, receive, send)
    
    async def check_ip_limit(self, client_ip: str) -> bool:
        """
        检查IP连接限制
        """
        try:
            current_count = self.connection_counts.get(client_ip, 0)
            if current_count >= self.max_connections_per_ip:
                logger.warning(f"IP {client_ip} 连接数超限: {current_count}")
                return False
            
            self.connection_counts[client_ip] = current_count + 1
            return True
            
        except Exception as e:
            logger.error(f"检查IP限制失败: {e}")
            return True
    
    async def check_user_limit(self, user_id: int) -> bool:
        """
        检查用户连接限制
        """
        try:
            # 这里应该检查用户的连接数
            # 暂时返回True
            return True
            
        except Exception as e:
            logger.error(f"检查用户限制失败: {e}")
            return True
    
    async def send_error_response(self, send, message: str):
        """
        发送错误响应
        """
        try:
            await send({
                'type': 'websocket.close',
                'code': 1000,
                'reason': message.encode('utf-8')
            })
        except Exception as e:
            logger.error(f"发送错误响应失败: {e}")
    
    def get_client_ip(self, scope) -> str:
        """
        获取客户端IP地址
        """
        try:
            headers = dict(scope.get('headers', []))
            x_forwarded_for = headers.get(b'x-forwarded-for', b'').decode()
            if x_forwarded_for:
                return x_forwarded_for.split(',')[0].strip()
            
            client = scope.get('client', [])
            if client:
                return client[0]
            
            return 'unknown'
            
        except Exception as e:
            logger.error(f"获取客户端IP失败: {e}")
            return 'unknown'


class WebSocketLoggingMiddleware(BaseMiddleware):
    """
    WebSocket日志中间件
    """
    
    def __init__(self, inner):
        super().__init__(inner)
    
    async def __call__(self, scope, receive, send):
        """
        处理WebSocket连接日志
        """
        try:
            # 记录连接建立
            await self.log_connection_established(scope)
            
            # 包装receive和send函数以记录消息
            wrapped_receive = await self.wrap_receive(receive, scope)
            wrapped_send = await self.wrap_send(send, scope)
            
            # 继续处理
            return await super().__call__(scope, wrapped_receive, wrapped_send)
            
        except Exception as e:
            logger.error(f"WebSocket日志中间件异常: {e}")
            return await super().__call__(scope, receive, send)
    
    async def log_connection_established(self, scope):
        """
        记录连接建立
        """
        try:
            user = scope.get('user', AnonymousUser())
            client_ip = self.get_client_ip(scope)
            path = scope.get('path', '')
            
            logger.info(f"WebSocket连接建立: 用户={user}, IP={client_ip}, 路径={path}")
            
        except Exception as e:
            logger.error(f"记录连接建立失败: {e}")
    
    async def wrap_receive(self, receive, scope):
        """
        包装receive函数以记录接收的消息
        """
        async def wrapped_receive():
            message = await receive()
            await self.log_received_message(scope, message)
            return message
        return wrapped_receive
    
    async def wrap_send(self, send, scope):
        """
        包装send函数以记录发送的消息
        """
        async def wrapped_send(message):
            await self.log_sent_message(scope, message)
            return await send(message)
        return wrapped_send
    
    async def log_received_message(self, scope, message):
        """
        记录接收的消息
        """
        try:
            if message.get('type') == 'websocket.receive':
                text_data = message.get('text', '')
                if text_data:
                    logger.debug(f"WebSocket接收消息: {text_data}")
            
        except Exception as e:
            logger.error(f"记录接收消息失败: {e}")
    
    async def log_sent_message(self, scope, message):
        """
        记录发送的消息
        """
        try:
            if message.get('type') == 'websocket.send':
                text_data = message.get('text', '')
                if text_data:
                    logger.debug(f"WebSocket发送消息: {text_data}")
            
        except Exception as e:
            logger.error(f"记录发送消息失败: {e}")
    
    def get_client_ip(self, scope) -> str:
        """
        获取客户端IP地址
        """
        try:
            headers = dict(scope.get('headers', []))
            x_forwarded_for = headers.get(b'x-forwarded-for', b'').decode()
            if x_forwarded_for:
                return x_forwarded_for.split(',')[0].strip()
            
            client = scope.get('client', [])
            if client:
                return client[0]
            
            return 'unknown'
            
        except Exception as e:
            logger.error(f"获取客户端IP失败: {e}")
            return 'unknown'


class WebSocketErrorMiddleware(BaseMiddleware):
    """
    WebSocket错误处理中间件
    """
    
    def __init__(self, inner):
        super().__init__(inner)
    
    async def __call__(self, scope, receive, send):
        """
        处理WebSocket错误
        """
        try:
            return await super().__call__(scope, receive, send)
            
        except Exception as e:
            logger.error(f"WebSocket错误: {e}")
            await self.handle_error(send, e)
    
    async def handle_error(self, send, error):
        """
        处理错误
        """
        try:
            error_message = {
                'type': 'websocket.send',
                'text': json.dumps({
                    'type': 'error',
                    'message': '服务器内部错误',
                    'timestamp': timezone.now().isoformat()
                })
            }
            await send(error_message)
            
            # 关闭连接
            await send({
                'type': 'websocket.close',
                'code': 1011,
                'reason': b'Internal Server Error'
            })
            
        except Exception as e:
            logger.error(f"处理WebSocket错误失败: {e}")


# 中间件栈
def WebSocketMiddlewareStack(inner):
    """
    WebSocket中间件栈
    """
    return WebSocketAuthMiddleware(inner)
