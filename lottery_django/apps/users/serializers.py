"""
用户序列化器 - 整合用户和会员功能
"""
from rest_framework import serializers
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from .models import (
    User, UserGroup, UserBalance, UserPoints, UserDetail, 
    UserLog, UserWithdraw, UserMoneyLog
)


class UserRegistrationSerializer(serializers.ModelSerializer):
    """用户注册序列化器"""
    password = serializers.CharField(write_only=True, min_length=6, max_length=32)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = [
            'username', 'email', 'mobile', 'password', 'password_confirm',
            'nickname', 'gender', 'birthday', 'motto'
        ]
        extra_kwargs = {
            'username': {'required': True},
            'email': {'required': False},
            'mobile': {'required': False},
        }
    
    def validate_username(self, value):
        """验证用户名"""
        if not value:
            raise serializers.ValidationError('用户名不能为空')
        
        # 用户名格式验证：以字母开头，3-16位，只能包含字母、数字、下划线
        import re
        if not re.match(r'^[a-zA-Z][a-zA-Z0-9_]{2,15}$', value):
            raise serializers.ValidationError('用户名格式不正确，必须以字母开头，3-16位，只能包含字母、数字、下划线')
        
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('用户名已存在')
        
        return value
    
    def validate_email(self, value):
        """验证邮箱"""
        if value and User.objects.filter(email=value).exists():
            raise serializers.ValidationError('邮箱已被注册')
        return value
    
    def validate_mobile(self, value):
        """验证手机号"""
        if value:
            # 手机号格式验证
            import re
            if not re.match(r'^1[3-9]\d{9}$', value):
                raise serializers.ValidationError('手机号格式不正确')
            
            if User.objects.filter(mobile=value).exists():
                raise serializers.ValidationError('手机号已被注册')
        
        return value
    
    def validate_password(self, value):
        """验证密码"""
        if not value:
            raise serializers.ValidationError('密码不能为空')
        
        # 密码格式验证：6-32位，不能包含特殊字符
        import re
        if not re.match(r'^(?!.*[&<>"\'\n\r]).{6,32}$', value):
            raise serializers.ValidationError('密码格式不正确，6-32位，不能包含特殊字符')
        
        return value
    
    def validate(self, attrs):
        """验证数据"""
        password = attrs.get('password')
        password_confirm = attrs.get('password_confirm')
        
        if password != password_confirm:
            raise serializers.ValidationError('两次输入的密码不一致')
        
        return attrs
    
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
    group_name = serializers.CharField(source='group.name', read_only=True)
    group_level = serializers.CharField(source='group.level', read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'nickname', 'email', 'mobile', 'avatar',
            'gender', 'birthday', 'motto', 'real_name', 'id_card_number',
            'member_id', 'group', 'group_name', 'group_level', 'level',
            'points', 'total_bet_amount', 'total_win_amount', 
            'total_deposit_amount', 'total_withdraw_amount',
            'status', 'last_login_at', 'joined_at', 'invitation_code'
        ]
        read_only_fields = [
            'id', 'username', 'member_id', 'points', 'total_bet_amount', 
            'total_win_amount', 'total_deposit_amount', 'total_withdraw_amount',
            'status', 'last_login_at', 'joined_at', 'invitation_code'
        ]
    
    def validate_mobile(self, value):
        """验证手机号"""
        if value:
            import re
            if not re.match(r'^1[3-9]\d{9}$', value):
                raise serializers.ValidationError('手机号格式不正确')
            
            if User.objects.filter(mobile=value).exclude(id=self.instance.id).exists():
                raise serializers.ValidationError('手机号已被其他用户使用')
        
        return value
    
    def validate_email(self, value):
        """验证邮箱"""
        if value and User.objects.filter(email=value).exclude(id=self.instance.id).exists():
            raise serializers.ValidationError('邮箱已被其他用户使用')
        return value


class UserLoginSerializer(serializers.Serializer):
    """用户登录序列化器"""
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
    keep = serializers.BooleanField(default=False)
    captcha = serializers.CharField(required=False)
    captcha_id = serializers.CharField(required=False)
    
    def validate(self, attrs):
        """验证登录凭据"""
        username = attrs.get('username')
        password = attrs.get('password')
        
        if not username or not password:
            raise serializers.ValidationError('用户名和密码不能为空')
        
        # 支持用户名、邮箱、手机号登录
        user = self._authenticate_user(username, password)
        
        if user:
            if not user.is_active:
                raise serializers.ValidationError('用户账户已被禁用')
            
            if user.is_locked():
                raise serializers.ValidationError('用户账户已被锁定')
            
            attrs['user'] = user
            return attrs
        else:
            # 增加登录失败次数
            try:
                user = User.objects.get(username=username)
                user.login_failure += 1
                user.save(update_fields=['login_failure'])
            except User.DoesNotExist:
                pass
            
            raise serializers.ValidationError('用户名或密码错误')
    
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


class UserGroupSerializer(serializers.ModelSerializer):
    """用户分组序列化器"""
    
    class Meta:
        model = UserGroup
        fields = [
            'id', 'name', 'level', 'description', 'status',
            'min_points', 'max_points', 'upgrade_points',
            'discount_rate', 'bonus_rate', 'withdraw_limit', 'daily_bet_limit',
            'free_withdraw_count', 'priority_support', 'exclusive_games',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class UserBalanceSerializer(serializers.ModelSerializer):
    """用户余额序列化器"""
    
    class Meta:
        model = UserBalance
        fields = [
            'id', 'balance_type', 'amount', 'is_frozen', 'frozen_reason',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class UserPointsSerializer(serializers.ModelSerializer):
    """用户积分记录序列化器"""
    
    class Meta:
        model = UserPoints
        fields = [
            'id', 'points', 'point_type', 'description', 'current_points',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class UserDetailSerializer(serializers.ModelSerializer):
    """用户详情序列化器"""
    
    class Meta:
        model = UserDetail
        fields = [
            'bank_name', 'bank_account', 'bank_branch',
            'alipay_account', 'wechat_account',
            'id_card_front_img', 'id_card_back_img', 'address',
            'security_question', 'security_answer',
            'is_email_verified', 'is_mobile_verified', 'is_real_name_verified',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class UserLogSerializer(serializers.ModelSerializer):
    """用户操作日志序列化器"""
    
    class Meta:
        model = UserLog
        fields = [
            'id', 'log_type', 'description', 'ip_address', 'device_info',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class UserWithdrawSerializer(serializers.ModelSerializer):
    """用户提现记录序列化器"""
    
    class Meta:
        model = UserWithdraw
        fields = [
            'id', 'withdraw_id', 'amount', 'fee', 'actual_amount',
            'payment_method', 'bank_name', 'bank_account', 'bank_branch',
            'account_holder', 'alipay_account', 'wechat_account',
            'status', 'remark', 'reject_reason', 'transaction_id',
            'created_at', 'updated_at', 'reviewed_at', 'processed_at',
            'reviewer', 'processor'
        ]
        read_only_fields = [
            'id', 'withdraw_id', 'created_at', 'updated_at', 
            'reviewed_at', 'processed_at', 'reviewer', 'processor'
        ]


class UserMoneyLogSerializer(serializers.ModelSerializer):
    """用户资金流水序列化器"""
    
    class Meta:
        model = UserMoneyLog
        fields = [
            'id', 'balance_type', 'transaction_type', 'amount', 
            'old_balance', 'new_balance', 'description', 'related_order_id',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class UserSerializer(serializers.ModelSerializer):
    """用户序列化器（用于管理）"""
    group_name = serializers.CharField(source='group.name', read_only=True)
    group_level = serializers.CharField(source='group.level', read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'nickname', 'email', 'mobile', 'avatar',
            'gender', 'birthday', 'motto', 'real_name', 'id_card_number',
            'member_id', 'group', 'group_name', 'group_level', 'level',
            'points', 'total_bet_amount', 'total_win_amount', 
            'total_deposit_amount', 'total_withdraw_amount',
            'status', 'last_login_at', 'joined_at', 'invitation_code',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'member_id', 'created_at', 'updated_at', 'invitation_code'
        ]


class UserStatisticsSerializer(serializers.Serializer):
    """用户统计序列化器"""
    total_users = serializers.IntegerField()
    active_users = serializers.IntegerField()
    new_users_today = serializers.IntegerField()
    new_users_this_month = serializers.IntegerField()
    total_points = serializers.IntegerField()
    total_balance = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_withdraw_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    pending_withdraws = serializers.IntegerField()


class UserDashboardSerializer(serializers.Serializer):
    """用户仪表板序列化器"""
    total_users = serializers.IntegerField()
    active_users = serializers.IntegerField()
    total_groups = serializers.IntegerField()
    total_points = serializers.IntegerField()
    total_balance = serializers.DecimalField(max_digits=12, decimal_places=2)
    recent_users = UserSerializer(many=True)
    top_groups = UserGroupSerializer(many=True)
    pending_withdraws = UserWithdrawSerializer(many=True)


class PasswordChangeSerializer(serializers.Serializer):
    """密码修改序列化器"""
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=6, max_length=32)
    new_password_confirm = serializers.CharField(write_only=True)
    
    def validate_new_password(self, value):
        """验证新密码"""
        import re
        if not re.match(r'^(?!.*[&<>"\'\n\r]).{6,32}$', value):
            raise serializers.ValidationError('密码格式不正确，6-32位，不能包含特殊字符')
        return value
    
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
