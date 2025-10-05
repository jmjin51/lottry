"""
JWT认证序列化器
"""
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework import serializers
from django.contrib.auth import authenticate
from django.utils.translation import gettext_lazy as _
from apps.users.models import User


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """自定义JWT Token获取序列化器"""
    
    username_field = 'username'
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'] = serializers.CharField()
        self.fields['password'] = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        """验证用户凭据"""
        username = attrs.get('username')
        password = attrs.get('password')
        
        print(f"收到登录请求: username={username}")
        
        if not username or not password:
            raise serializers.ValidationError('用户名和密码不能为空')
        
        # 简单的用户名密码验证
        try:
            user = User.objects.get(username=username)
            if not user.check_password(password):
                raise serializers.ValidationError('用户名或密码错误')
        except User.DoesNotExist:
            raise serializers.ValidationError('用户名或密码错误')
        
        print(f"认证成功: username={username}")
        
        # 生成Token
        refresh = self.get_token(user)
        attrs['refresh'] = str(refresh)
        attrs['access'] = str(refresh.access_token)
        
        # 添加用户信息
        attrs['user'] = {
            'id': user.id,
            'username': user.username,
            'nickname': user.nickname or '',
            'email': user.email or '',
            'mobile': user.mobile or '',
            'avatar': user.avatar or '',
            'balance': float(user.money),
            'points': user.points,
            'status': user.status,
        }
        
        return attrs
    
    def _authenticate_user(self, username, password):
        """验证用户身份"""
        # 尝试用户名登录
        user = authenticate(username=username, password=password)
        if user:
            return user
        
        # 尝试邮箱登录
        try:
            user = User.objects.get(email=username)
            if user.check_password(password):
                return user
        except User.DoesNotExist:
            pass
        
        # 尝试手机号登录
        try:
            user = User.objects.get(mobile=username)
            if user.check_password(password):
                return user
        except User.DoesNotExist:
            pass
        
        return None
    
    @classmethod
    def get_token(cls, user):
        """获取Token"""
        token = super().get_token(user)
        
        # 添加自定义声明
        token['username'] = user.username
        token['nickname'] = user.nickname or ''
        token['email'] = user.email or ''
        token['mobile'] = user.mobile or ''
        token['status'] = user.status
        
        return token


class UserRegistrationSerializer(serializers.ModelSerializer):
    """用户注册序列化器"""
    password = serializers.CharField(write_only=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = [
            'username', 'email', 'mobile', 'password', 'password_confirm',
            'nickname', 'gender', 'birthday', 'motto'
        ]
        extra_kwargs = {
            'username': {'required': True},
            'email': {'required': True},
            'mobile': {'required': True},
        }
    
    def validate(self, attrs):
        """验证数据"""
        password = attrs.get('password')
        password_confirm = attrs.get('password_confirm')
        
        if password != password_confirm:
            raise serializers.ValidationError('两次输入的密码不一致')
        
        return attrs
    
    def validate_username(self, value):
        """验证用户名"""
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('用户名已存在')
        return value
    
    def validate_email(self, value):
        """验证邮箱"""
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('邮箱已被注册')
        return value
    
    def validate_mobile(self, value):
        """验证手机号"""
        if User.objects.filter(mobile=value).exists():
            raise serializers.ValidationError('手机号已被注册')
        return value
    
    def create(self, validated_data):
        """创建用户"""
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        
        user = User.objects.create_user(
            password=password,
            **validated_data
        )
        
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """用户资料序列化器"""
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'nickname', 'email', 'mobile', 'avatar',
            'gender', 'birthday', 'motto', 'money', 'points', 'status',
            'last_login_at', 'join_time'
        ]
        read_only_fields = ['id', 'username', 'money', 'points', 'status', 'last_login_at', 'join_time']
    
    def validate_mobile(self, value):
        """验证手机号"""
        if value and User.objects.filter(mobile=value).exclude(id=self.instance.id).exists():
            raise serializers.ValidationError('手机号已被其他用户使用')
        return value
    
    def validate_email(self, value):
        """验证邮箱"""
        if value and User.objects.filter(email=value).exclude(id=self.instance.id).exists():
            raise serializers.ValidationError('邮箱已被其他用户使用')
        return value


class PasswordChangeSerializer(serializers.Serializer):
    """密码修改序列化器"""
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=6)
    new_password_confirm = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        """验证数据"""
        new_password = attrs.get('new_password')
        new_password_confirm = attrs.get('new_password_confirm')
        
        if new_password != new_password_confirm:
            raise serializers.ValidationError('两次输入的新密码不一致')
        
        return attrs
    
    def validate_old_password(self, value):
        """验证旧密码"""
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('旧密码错误')
        return value
