"""
JWT认证视图
"""
from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import logout
from django.utils import timezone
from .serializers import (
    CustomTokenObtainPairSerializer,
    UserRegistrationSerializer,
    UserProfileSerializer,
    PasswordChangeSerializer
)
from apps.users.models import User


class CustomTokenObtainPairView(TokenObtainPairView):
    """自定义JWT Token获取视图"""
    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]


class CustomTokenRefreshView(TokenRefreshView):
    """自定义JWT Token刷新视图"""
    permission_classes = [AllowAny]


@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """用户注册"""
    serializer = UserRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        
        # 生成Token
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'code': 200,
            'message': '注册成功',
            'data': {
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'nickname': user.nickname,
                    'email': user.email,
                    'mobile': user.mobile,
                },
                'tokens': {
                    'access': str(refresh.access_token),
                    'refresh': str(refresh),
                }
            }
        }, status=status.HTTP_201_CREATED)
    
    return Response({
        'code': 400,
        'message': '注册失败',
        'data': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """用户登出"""
    try:
        refresh_token = request.data.get('refresh_token')
        if refresh_token:
            token = RefreshToken(refresh_token)
            token.blacklist()
        
        logout(request)
        
        return Response({
            'code': 200,
            'message': '登出成功',
            'data': None
        })
    except Exception as e:
        return Response({
            'code': 400,
            'message': '登出失败',
            'data': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """用户资料视图"""
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        return self.request.user


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password(request):
    """修改密码"""
    serializer = PasswordChangeSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        user = request.user
        new_password = serializer.validated_data['new_password']
        user.set_password(new_password)
        user.save()
        
        return Response({
            'code': 200,
            'message': '密码修改成功',
            'data': None
        })
    
    return Response({
        'code': 400,
        'message': '密码修改失败',
        'data': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_info(request):
    """获取用户信息"""
    user = request.user
    return Response({
        'code': 200,
        'message': 'success',
        'data': {
            'id': user.id,
            'username': user.username,
            'nickname': user.nickname,
            'email': user.email,
            'mobile': user.mobile,
            'avatar': user.avatar,
            'gender': user.gender,
            'birthday': user.birthday,
            'motto': user.motto,
            'money': float(user.money),
            'points': user.points,
            'status': user.status,
            'group_id': user.group_id,
            'last_login_time': user.last_login_at,
            'join_time': user.joined_at,
        }
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def verify_token(request):
    """验证Token"""
    token = request.data.get('token')
    if not token:
        return Response({
            'code': 400,
            'message': 'Token不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        from rest_framework_simplejwt.tokens import AccessToken
        access_token = AccessToken(token)
        user_id = access_token['user_id']
        
        try:
            user = User.objects.get(id=user_id)
            return Response({
                'code': 200,
                'message': 'Token有效',
                'data': {
                    'valid': True,
                    'user_id': user_id,
                    'username': user.username,
                    'exp': access_token['exp']
                }
            })
        except User.DoesNotExist:
            return Response({
                'code': 400,
                'message': '用户不存在',
                'data': {'valid': False}
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        return Response({
            'code': 400,
            'message': 'Token无效',
            'data': {'valid': False, 'error': str(e)}
        }, status=status.HTTP_400_BAD_REQUEST)
