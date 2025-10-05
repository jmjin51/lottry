"""
用户API视图
"""
from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.utils import timezone
from django.core.cache import cache
import random
import string
from .models import (
    User, UserGroup, UserBalance, UserPoints, UserDetail, 
    UserLog, UserWithdraw, UserMoneyLog
)
from .serializers import (
    UserRegistrationSerializer, UserProfileSerializer, UserGroupSerializer,
    UserBalanceSerializer, UserPointsSerializer, UserDetailSerializer,
    UserLogSerializer, UserWithdrawSerializer, UserMoneyLogSerializer
)
from apps.authentication.serializers import CustomTokenObtainPairSerializer


@api_view(['POST'])
@permission_classes([AllowAny])
def user_check_in(request):
    """
    用户签入(登录和注册)
    兼容原有API接口
    """
    data = request.data
    tab = data.get('tab')
    
    if tab not in ['login', 'register']:
        return Response({
            'code': 400,
            'msg': '未知操作',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if tab == 'login':
        return user_login(request)
    elif tab == 'register':
        return user_register(request)


@api_view(['POST'])
@permission_classes([AllowAny])
def user_login(request):
    """
    用户登录
    兼容原有API接口
    """
    data = request.data
    username = data.get('username') or data.get('email') or data.get('mobile')
    password = data.get('password')
    keep = data.get('keep', False)
    captcha = data.get('captcha')
    captcha_id = data.get('captchaId')
    machine_type = data.get('machine_type', '')
    
    # 验证必填参数
    if not username:
        return Response({
            'code': 400,
            'msg': '用户名不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if not password:
        return Response({
            'code': 400,
            'msg': '密码不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # 验证码验证（简化版，实际项目中需要实现完整的验证码系统）
    if captcha and captcha_id:
        cached_captcha = cache.get(f'captcha_{captcha_id}')
        if not cached_captcha or cached_captcha.lower() != captcha.lower():
            return Response({
                'code': 400,
                'msg': '验证码错误',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
    
    # 用户认证
    from django.contrib.auth import authenticate
    
    # 支持用户名、邮箱、手机号登录
    user = None
    
    # 尝试用户名登录
    user = authenticate(username=username, password=password)
    
    # 尝试邮箱登录
    if not user:
        try:
            user_obj = User.objects.get(email=username)
            if user_obj.check_password(password):
                user = user_obj
        except User.DoesNotExist:
            pass
    
    # 尝试手机号登录
    if not user:
        try:
            user_obj = User.objects.get(mobile=username)
            if user_obj.check_password(password):
                user = user_obj
        except User.DoesNotExist:
            pass
    
    if user:
        if not user.is_active:
            return Response({
                'code': 400,
                'msg': '用户账户已被禁用',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if user.is_locked():
            return Response({
                'code': 400,
                'msg': '用户账户已被锁定',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 生成Token
        refresh = RefreshToken.for_user(user)
        tokens = {
            'access': str(refresh.access_token),
            'refresh': str(refresh)
        }
        
        # 更新最后登录信息
        user.last_login_at = timezone.now()
        user.last_login_ip = request.META.get('REMOTE_ADDR')
        user.login_failure = 0
        user.save(update_fields=['last_login_at', 'last_login_ip', 'login_failure'])
        
        # 用户信息
        user_info = {
            'id': user.id,
            'username': user.username,
            'nickname': user.nickname,
            'email': user.email,
            'mobile': user.mobile,
            'avatar': user.avatar,
            'member_id': user.member_id,
            'points': user.points,
            'level': user.level,
            'status': user.status,
            'group_id': user.group_id if user.group else None,
            'group_name': user.group.name if user.group else None,
        }
        
        return Response({
            'code': 200,
            'msg': '登录成功',
            'data': {
                'userInfo': user_info,
                'routePath': '/user',
                'tokens': tokens
            }
        })
    else:
        # 增加登录失败次数
        try:
            user = User.objects.get(username=username)
            user.login_failure += 1
            user.save(update_fields=['login_failure'])
        except User.DoesNotExist:
            pass
        
        return Response({
            'code': 400,
            'msg': '用户名或密码错误',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def user_register(request):
    """
    用户注册
    兼容原有API接口
    """
    data = request.data
    username = data.get('username')
    password = data.get('password')
    email = data.get('email')
    mobile = data.get('mobile')
    captcha = data.get('captcha')
    register_type = data.get('registerType', 'email')
    
    # 验证必填参数
    if not username:
        return Response({
            'code': 400,
            'msg': '用户名不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if not password:
        return Response({
            'code': 400,
            'msg': '密码不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if register_type == 'email' and not email:
        return Response({
            'code': 400,
            'msg': '邮箱不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if register_type == 'mobile' and not mobile:
        return Response({
            'code': 400,
            'msg': '手机号不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # 验证码验证
    if captcha:
        captcha_key = f"{email or mobile}_user_register"
        cached_captcha = cache.get(captcha_key)
        if not cached_captcha or cached_captcha.lower() != captcha.lower():
            return Response({
                'code': 400,
                'msg': '请输入正确的验证码',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
    
    # 创建用户
    serializer = UserRegistrationSerializer(data={
        'username': username,
        'password': password,
        'password_confirm': password,  # 添加密码确认字段
        'email': email or '',
        'mobile': mobile or '',
        'nickname': username
    })
    
    if serializer.is_valid():
        user = serializer.save()
        
        # 生成Token
        refresh = RefreshToken.for_user(user)
        tokens = {
            'access': str(refresh.access_token),
            'refresh': str(refresh)
        }
        
        # 用户信息
        user_info = {
            'id': user.id,
            'username': user.username,
            'nickname': user.nickname,
            'email': user.email,
            'mobile': user.mobile,
            'avatar': user.avatar,
            'member_id': user.member_id,
            'points': user.points,
            'level': user.level,
            'status': user.status,
            'group_id': user.group_id if user.group else None,
            'group_name': user.group.name if user.group else None,
        }
        
        return Response({
            'code': 200,
            'msg': '注册成功',
            'data': {
                'userInfo': user_info,
                'routePath': '/user',
                'tokens': tokens
            }
        }, status=status.HTTP_201_CREATED)
    else:
        return Response({
            'code': 400,
            'msg': '注册失败',
            'data': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def account_type(request):
    """
    可用的验证方式
    兼容原有API接口
    """
    account_types = [
        {
            'name': 'email',
            'tip': '邮箱注册',
            'value': 'email'
        },
        {
            'name': 'mobile',
            'tip': '手机号注册',
            'value': 'mobile'
        }
    ]
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': account_types
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_info(request):
    """
    获取用户信息
    兼容原有API接口
    """
    user = request.user
    
    user_info = {
        'id': user.id,
        'username': user.username,
        'nickname': user.nickname,
        'email': user.email,
        'mobile': user.mobile,
        'avatar': user.avatar,
        'gender': user.gender,
        'birthday': user.birthday,
        'motto': user.motto,
        'member_id': user.member_id,
        'points': user.points,
        'level': user.level,
        'status': user.status,
        'group_id': user.group_id if user.group else None,
        'group_name': user.group.name if user.group else None,
        'last_login_time': user.last_login_at,
        'joined_at': user.joined_at,
        'push_key': '',  # 推送密钥，暂时为空
    }
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': user_info
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def send_captcha(request):
    """
    发送验证码
    兼容原有API接口
    """
    data = request.data
    email = data.get('email')
    mobile = data.get('mobile')
    type = data.get('type', 'register')  # register, login, reset_password
    
    if not email and not mobile:
        return Response({
            'code': 400,
            'msg': '邮箱或手机号不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # 生成验证码
    captcha = ''.join(random.choices(string.digits, k=6))
    
    # 存储验证码到缓存（5分钟有效期）
    if email:
        cache_key = f"{email}_{type}"
    else:
        cache_key = f"{mobile}_{type}"
    
    cache.set(cache_key, captcha, 300)  # 5分钟
    
    # 这里应该发送真实的邮件或短信
    # 为了测试，我们返回验证码（生产环境中不应该这样做）
    if request.data.get('debug', False):
        return Response({
            'code': 200,
            'msg': '验证码发送成功',
            'data': {
                'captcha': captcha,  # 仅用于测试
                'expires_in': 300
            }
        })
    else:
        return Response({
            'code': 200,
            'msg': '验证码发送成功',
            'data': {
                'expires_in': 300
            }
        })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_profile(request):
    """
    更新用户资料
    兼容原有API接口
    """
    serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
    
    if serializer.is_valid():
        serializer.save()
        
        # 返回更新后的用户信息
        user = serializer.instance
        user_info = {
            'id': user.id,
            'username': user.username,
            'nickname': user.nickname,
            'email': user.email,
            'mobile': user.mobile,
            'avatar': user.avatar,
            'gender': user.gender,
            'birthday': user.birthday,
            'motto': user.motto,
            'member_id': user.member_id,
            'points': user.points,
            'level': user.level,
            'status': user.status,
            'group_id': user.group_id if user.group else None,
            'group_name': user.group.name if user.group else None,
        }
        
        return Response({
            'code': 200,
            'msg': '更新成功',
            'data': user_info
        })
    else:
        return Response({
            'code': 400,
            'msg': '更新失败',
            'data': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password(request):
    """
    修改密码
    兼容原有API接口
    """
    data = request.data
    old_password = data.get('old_password')
    new_password = data.get('new_password')
    new_password_confirm = data.get('new_password_confirm')
    
    if not old_password or not new_password:
        return Response({
            'code': 400,
            'msg': '旧密码和新密码不能为空',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if new_password != new_password_confirm:
        return Response({
            'code': 400,
            'msg': '两次输入的新密码不一致',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    user = request.user
    
    if not user.check_password(old_password):
        return Response({
            'code': 400,
            'msg': '旧密码错误',
            'data': None
        }, status=status.HTTP_400_BAD_REQUEST)
    
    user.set_password(new_password)
    user.save()
    
    return Response({
        'code': 200,
        'msg': '密码修改成功',
        'data': None
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout(request):
    """
    用户登出
    兼容原有API接口
    """
    refresh_token = request.data.get('refresh_token')
    
    if refresh_token:
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            pass
    
    return Response({
        'code': 200,
        'msg': '登出成功',
        'data': None
    })


# ==================== 会员管理相关视图 ====================

from rest_framework import viewsets
from rest_framework.decorators import action
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.db.models import Q, Sum, Count
from .models import (
    UserGroup, UserBalance, UserPoints, UserDetail, 
    UserLog, UserWithdraw, UserMoneyLog
)
from .serializers import (
    UserGroupSerializer, UserSerializer, UserBalanceSerializer, UserPointsSerializer, 
    UserDetailSerializer, UserLogSerializer, UserWithdrawSerializer, 
    UserMoneyLogSerializer, UserProfileSerializer, UserStatisticsSerializer, 
    UserDashboardSerializer
)


class UserGroupViewSet(viewsets.ModelViewSet):
    """用户分组管理视图集"""
    queryset = UserGroup.objects.all()
    serializer_class = UserGroupSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['level', 'status']
    search_fields = ['name', 'description']
    ordering_fields = ['min_points', 'created_at']
    ordering = ['min_points']
    
    @action(detail=True, methods=['get'])
    def members(self, request, pk=None):
        """获取分组下的用户"""
        group = self.get_object()
        users = group.members.filter(status='active')
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)


class UserViewSet(viewsets.ModelViewSet):
    """用户管理视图集"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['group', 'level', 'status']
    search_fields = ['username', 'nickname', 'member_id']
    ordering_fields = ['joined_at', 'points', 'total_bet_amount']
    ordering = ['-joined_at']
    
    def get_queryset(self):
        """根据用户权限过滤用户"""
        user = self.request.user
        
        if user.is_staff:
            return User.objects.all()
        else:
            # 普通用户只能看到自己的信息
            return User.objects.filter(id=user.id)
    
    @action(detail=True, methods=['post'])
    def upgrade(self, request, pk=None):
        """升级用户"""
        try:
            user = self.get_object()
            new_group_id = request.data.get('new_group_id')
            
            if not new_group_id:
                return Response(
                    {'error': '请选择新分组'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            new_group = UserGroup.objects.get(id=new_group_id)
            
            if user.points < new_group.min_points:
                return Response(
                    {'error': '积分不足，无法升级'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            old_group = user.group
            user.group = new_group
            user.level = new_group.level
            user.upgraded_at = timezone.now()
            user.save()
            
            return Response(
                UserSerializer(user).data,
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['get'])
    def balances(self, request, pk=None):
        """获取用户余额"""
        user = self.get_object()
        balances = user.balances.all()
        serializer = UserBalanceSerializer(balances, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def points_history(self, request, pk=None):
        """获取积分历史"""
        user = self.get_object()
        points = user.point_records.all()
        
        # 过滤参数
        point_type = request.query_params.get('type')
        if point_type:
            points = points.filter(point_type=point_type)
        
        serializer = UserPointsSerializer(points, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def logs(self, request, pk=None):
        """获取用户日志"""
        user = self.get_object()
        logs = user.logs.all()
        
        # 过滤参数
        log_type = request.query_params.get('type')
        if log_type:
            logs = logs.filter(log_type=log_type)
        
        serializer = UserLogSerializer(logs, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def withdraws(self, request, pk=None):
        """获取提现记录"""
        user = self.get_object()
        withdraws = user.withdraws.all()
        
        # 过滤参数
        status_filter = request.query_params.get('status')
        if status_filter:
            withdraws = withdraws.filter(status=status_filter)
        
        serializer = UserWithdrawSerializer(withdraws, many=True)
        return Response(serializer.data)


class UserBalanceViewSet(viewsets.ReadOnlyModelViewSet):
    """用户余额管理视图集"""
    queryset = UserBalance.objects.all()
    serializer_class = UserBalanceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['user', 'balance_type', 'is_frozen']
    ordering_fields = ['amount', 'created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """根据用户权限过滤余额"""
        user = self.request.user
        
        if user.is_staff:
            return UserBalance.objects.all()
        else:
            # 普通用户只能看到自己的余额
            return UserBalance.objects.filter(user=user)


class UserPointsViewSet(viewsets.ReadOnlyModelViewSet):
    """用户积分管理视图集"""
    queryset = UserPoints.objects.all()
    serializer_class = UserPointsSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['user', 'point_type']
    search_fields = ['description', 'order_id']
    ordering_fields = ['points', 'created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """根据用户权限过滤积分记录"""
        user = self.request.user
        
        if user.is_staff:
            return UserPoints.objects.all()
        else:
            # 普通用户只能看到自己的积分记录
            return UserPoints.objects.filter(user=user)


class UserLogViewSet(viewsets.ReadOnlyModelViewSet):
    """用户日志管理视图集"""
    queryset = UserLog.objects.all()
    serializer_class = UserLogSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['user', 'log_type']
    search_fields = ['description', 'ip_address']
    ordering_fields = ['created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """根据用户权限过滤日志"""
        user = self.request.user
        
        if user.is_staff:
            return UserLog.objects.all()
        else:
            # 普通用户只能看到自己的日志
            return UserLog.objects.filter(user=user)


class UserWithdrawViewSet(viewsets.ModelViewSet):
    """用户提现管理视图集"""
    queryset = UserWithdraw.objects.all()
    serializer_class = UserWithdrawSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['user', 'status', 'payment_method']
    search_fields = ['withdraw_id', 'bank_account']
    ordering_fields = ['amount', 'created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """根据用户权限过滤提现记录"""
        user = self.request.user
        
        if user.is_staff:
            return UserWithdraw.objects.all()
        else:
            # 普通用户只能看到自己的提现记录
            return UserWithdraw.objects.filter(user=user)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """审核通过提现"""
        try:
            withdraw = self.get_object()
            remark = request.data.get('remark', '')
            
            withdraw.status = 'approved'
            withdraw.reviewer = request.user
            withdraw.reviewed_at = timezone.now()
            withdraw.remark = remark
            withdraw.save()
            
            return Response(
                UserWithdrawSerializer(withdraw).data,
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """拒绝提现"""
        try:
            withdraw = self.get_object()
            reject_reason = request.data.get('reject_reason', '')
            
            if not reject_reason:
                return Response(
                    {'error': '拒绝原因不能为空'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            withdraw.status = 'rejected'
            withdraw.reviewer = request.user
            withdraw.reviewed_at = timezone.now()
            withdraw.reject_reason = reject_reason
            withdraw.save()
            
            return Response(
                UserWithdrawSerializer(withdraw).data,
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """完成提现"""
        try:
            withdraw = self.get_object()
            transaction_id = request.data.get('transaction_id', '')
            
            withdraw.status = 'completed'
            withdraw.processor = request.user
            withdraw.processed_at = timezone.now()
            withdraw.transaction_id = transaction_id
            withdraw.save()
            
            # 更新用户统计
            withdraw.user.total_withdraw_amount += withdraw.amount
            withdraw.user.last_withdraw_at = timezone.now()
            withdraw.user.save()
            
            return Response(
                UserWithdrawSerializer(withdraw).data,
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class UserDashboardView(viewsets.ViewSet):
    """用户仪表板视图"""
    permission_classes = [IsAuthenticated]
    
    def list(self, request):
        """获取用户仪表板数据"""
        try:
            # 基础统计
            total_users = User.objects.count()
            active_users = User.objects.filter(status='active').count()
            total_groups = UserGroup.objects.filter(status='active').count()
            
            # 积分和余额统计
            total_points = User.objects.aggregate(total=Sum('points'))['total'] or 0
            total_balance = UserBalance.objects.aggregate(total=Sum('amount'))['total'] or 0
            
            # 最近用户
            recent_users = User.objects.order_by('-joined_at')[:5]
            
            # 热门分组
            top_groups = UserGroup.objects.annotate(
                member_count=Count('members')
            ).order_by('-member_count')[:5]
            
            # 待处理提现
            pending_withdraws = UserWithdraw.objects.filter(status='pending').order_by('-created_at')[:5]
            
            dashboard_data = {
                'total_users': total_users,
                'active_users': active_users,
                'total_groups': total_groups,
                'total_points': total_points,
                'total_balance': total_balance,
                'recent_users': recent_users,
                'top_groups': top_groups,
                'pending_withdraws': pending_withdraws
            }
            
            serializer = UserDashboardSerializer(dashboard_data)
            return Response(serializer.data)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class UserStatisticsView(viewsets.ViewSet):
    """用户统计视图"""
    permission_classes = [IsAuthenticated]
    
    def list(self, request):
        """获取用户统计数据"""
        try:
            today = timezone.now().date()
            month_start = today.replace(day=1)
            
            # 基础统计
            total_users = User.objects.count()
            active_users = User.objects.filter(status='active').count()
            
            # 新增用户统计
            new_users_today = User.objects.filter(joined_at__date=today).count()
            new_users_this_month = User.objects.filter(joined_at__date__gte=month_start).count()
            
            # 积分和余额统计
            total_points = User.objects.aggregate(total=Sum('points'))['total'] or 0
            total_balance = UserBalance.objects.aggregate(total=Sum('amount'))['total'] or 0
            
            # 提现统计
            total_withdraw_amount = User.objects.aggregate(total=Sum('total_withdraw_amount'))['total'] or 0
            pending_withdraws = UserWithdraw.objects.filter(status='pending').count()
            
            statistics_data = {
                'total_users': total_users,
                'active_users': active_users,
                'new_users_today': new_users_today,
                'new_users_this_month': new_users_this_month,
                'total_points': total_points,
                'total_balance': total_balance,
                'total_withdraw_amount': total_withdraw_amount,
                'pending_withdraws': pending_withdraws
            }
            
            serializer = UserStatisticsSerializer(statistics_data)
            return Response(serializer.data)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
