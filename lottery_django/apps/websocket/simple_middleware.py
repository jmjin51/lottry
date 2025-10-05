"""
Simple WebSocket Middleware
"""
from channels.middleware import BaseMiddleware
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
import logging

logger = logging.getLogger('lottery_django.websocket')
User = get_user_model()


class SimpleWebSocketMiddleware(BaseMiddleware):
    """
    Simple WebSocket Middleware for JWT Authentication
    """
    
    def __init__(self, inner):
        super().__init__(inner)
        self.jwt_auth = JWTAuthentication()
    
    async def __call__(self, scope, receive, send):
        """
        Handle WebSocket connection
        """
        try:
            # Log request details
            logger.info(f"WebSocket connection request: {scope.get('path', 'unknown path')}")
            logger.info(f"WebSocket request headers: {dict(scope.get('headers', []))}")
            logger.info(f"WebSocket query string: {scope.get('query_string', b'').decode()}")
            
            # Try to authenticate user
            user = await self.get_user_from_scope(scope)
            scope['user'] = user
            
            # 如果用户是匿名用户且尝试连接聊天室，则允许继续处理
            if isinstance(user, AnonymousUser) and scope['path'].startswith('/chat/'):
                logger.info("Anonymous user connecting to chat websocket, allowing connection.")
                return await super().__call__(scope, receive, send)

            # 继续处理
            logger.info(f"WebSocket connection allowed for user: {getattr(user, 'username', 'anonymous')}")
            return await super().__call__(scope, receive, send)
            
        except Exception as e:
            logger.error(f"WebSocket middleware error: {e}", exc_info=True)
            scope['user'] = AnonymousUser()
            return await super().__call__(scope, receive, send)
    
    async def get_user_from_scope(self, scope):
        """
        Get user from scope
        """
        try:
            # Try to get token from query parameters
            query_string = scope.get('query_string', b'').decode()
            if 'token=' in query_string:
                token = query_string.split('token=')[1].split('&')[0]
                if token:
                    # JWT token validation (async)
                    user = await self.authenticate_token(token)
                    if user:
                        logger.info(f"WebSocket user authenticated successfully: {user.username}")
                        return user
            
            # Try to get token from headers
            headers = dict(scope.get('headers', []))
            auth_header = headers.get(b'authorization', b'').decode()
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]
                user = await self.authenticate_token(token)
                if user:
                    logger.info(f"WebSocket user authenticated successfully: {user.username}")
                    return user
            
            logger.warning("WebSocket no token found, setting anonymous user")
            return AnonymousUser()
            
        except Exception as e:
            logger.error(f"WebSocket user authentication error: {e}")
            return AnonymousUser()
    
    @database_sync_to_async
    def authenticate_token(self, token):
        """
        Authenticate token (wrap sync function as async)
        """
        try:
            validated_token = self.jwt_auth.get_validated_token(token)
            user = self.jwt_auth.get_user(validated_token)
            return user
        except (InvalidToken, TokenError) as e:
            logger.warning(f"WebSocket token validation failed: {e}")
            return None
        except Exception as e:
            logger.error(f"WebSocket token authentication error: {e}")
            return None


# Middleware stack
def WebSocketMiddlewareStack(inner):
    """
    Simple WebSocket middleware stack
    """
    return SimpleWebSocketMiddleware(inner)
