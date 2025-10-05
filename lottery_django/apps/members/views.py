"""
会员管理API视图
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.db.models import Q, Sum, Count
from django.utils import timezone
from decimal import Decimal

from .models import (
    Member, MemberGroup, MemberRule, MemberBalance,
    MemberPoints, MemberDetail, MemberLog, MemberWithdraw
)
from .serializers import (
    MemberSerializer, MemberCreateSerializer, MemberGroupSerializer, MemberRuleSerializer,
    MemberBalanceSerializer, MemberPointsSerializer, MemberDetailSerializer,
    MemberLogSerializer, MemberWithdrawSerializer, MemberWithdrawCreateSerializer,
    MemberStatisticsSerializer, MemberDashboardSerializer, MemberUpgradeSerializer,
    MemberPointsEarnSerializer, MemberPointsSpendSerializer
)
from .services import (
    MemberService, MemberBalanceService, MemberPointsService,
    MemberWithdrawService, MemberRuleService
)


class MemberGroupViewSet(viewsets.ModelViewSet):
    """会员分组管理视图集"""
    queryset = MemberGroup.objects.all()
    serializer_class = MemberGroupSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['level', 'status']
    search_fields = ['name', 'description']
    ordering_fields = ['min_points', 'created_at']
    ordering = ['min_points']
    
    @action(detail=True, methods=['get'])
    def members(self, request, pk=None):
        """获取分组下的会员"""
        group = self.get_object()
        members = group.members.filter(status='active')
        serializer = MemberSerializer(members, many=True)
        return Response(serializer.data)


class MemberRuleViewSet(viewsets.ModelViewSet):
    """会员规则管理视图集"""
    queryset = MemberRule.objects.all()
    serializer_class = MemberRuleSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['rule_type', 'status']
    search_fields = ['name', 'description']
    ordering_fields = ['priority', 'created_at']
    ordering = ['priority', 'sort_order']
    
    @action(detail=True, methods=['post'])
    def test_rule(self, request, pk=None):
        """测试规则"""
        rule = self.get_object()
        test_data = request.data
        
        # 这里可以实现规则测试逻辑
        return Response({'message': '规则测试功能开发中'})


class MemberViewSet(viewsets.ModelViewSet):
    """会员管理视图集"""
    queryset = Member.objects.all()
    serializer_class = MemberSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['group', 'level', 'status']
    search_fields = ['user__username', 'nickname', 'member_id']
    ordering_fields = ['joined_at', 'points', 'total_bet_amount']
    ordering = ['-joined_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return MemberCreateSerializer
        return MemberSerializer
    
    def get_queryset(self):
        """根据用户权限过滤会员"""
        user = self.request.user
        
        if user.is_staff:
            return Member.objects.all()
        else:
            # 普通用户只能看到自己的会员信息
            return Member.objects.filter(user=user)
    
    @action(detail=True, methods=['post'])
    def upgrade(self, request, pk=None):
        """升级会员"""
        try:
            member = self.get_object()
            serializer = MemberUpgradeSerializer(data=request.data)
            if serializer.is_valid():
                upgraded_member = MemberService.upgrade_member(
                    pk, serializer.validated_data['new_group_id']
                )
                return Response(
                    MemberSerializer(upgraded_member).data,
                    status=status.HTTP_200_OK
                )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['get'])
    def balances(self, request, pk=None):
        """获取会员余额"""
        member = self.get_object()
        balances = member.balances.all()
        serializer = MemberBalanceSerializer(balances, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def points_history(self, request, pk=None):
        """获取积分历史"""
        member = self.get_object()
        points = member.point_records.all()
        
        # 过滤参数
        point_type = request.query_params.get('type')
        if point_type:
            points = points.filter(point_type=point_type)
        
        serializer = MemberPointsSerializer(points, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def earn_points(self, request, pk=None):
        """获得积分"""
        try:
            member = self.get_object()
            serializer = MemberPointsEarnSerializer(data=request.data)
            if serializer.is_valid():
                point_record = MemberPointsService.earn_points(
                    pk,
                    serializer.validated_data['points'],
                    serializer.validated_data['point_type'],
                    serializer.validated_data['description'],
                    serializer.validated_data.get('order_id', ''),
                    serializer.validated_data.get('activity_id', '')
                )
                return Response(
                    MemberPointsSerializer(point_record).data,
                    status=status.HTTP_201_CREATED
                )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def spend_points(self, request, pk=None):
        """消费积分"""
        try:
            member = self.get_object()
            serializer = MemberPointsSpendSerializer(data=request.data)
            if serializer.is_valid():
                point_record = MemberPointsService.spend_points(
                    pk,
                    serializer.validated_data['points'],
                    serializer.validated_data['description'],
                    serializer.validated_data.get('order_id', '')
                )
                return Response(
                    MemberPointsSerializer(point_record).data,
                    status=status.HTTP_201_CREATED
                )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['get'])
    def logs(self, request, pk=None):
        """获取会员日志"""
        member = self.get_object()
        logs = member.logs.all()
        
        # 过滤参数
        log_type = request.query_params.get('type')
        if log_type:
            logs = logs.filter(log_type=log_type)
        
        serializer = MemberLogSerializer(logs, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def withdraws(self, request, pk=None):
        """获取提现记录"""
        member = self.get_object()
        withdraws = member.withdraws.all()
        
        # 过滤参数
        status_filter = request.query_params.get('status')
        if status_filter:
            withdraws = withdraws.filter(status=status_filter)
        
        serializer = MemberWithdrawSerializer(withdraws, many=True)
        return Response(serializer.data)


class MemberBalanceViewSet(viewsets.ReadOnlyModelViewSet):
    """会员余额管理视图集"""
    queryset = MemberBalance.objects.all()
    serializer_class = MemberBalanceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['member', 'balance_type', 'is_frozen']
    ordering_fields = ['amount', 'created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """根据用户权限过滤余额"""
        user = self.request.user
        
        if user.is_staff:
            return MemberBalance.objects.all()
        else:
            # 普通用户只能看到自己的余额
            return MemberBalance.objects.filter(member__user=user)


class MemberPointsViewSet(viewsets.ReadOnlyModelViewSet):
    """会员积分管理视图集"""
    queryset = MemberPoints.objects.all()
    serializer_class = MemberPointsSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['member', 'point_type']
    search_fields = ['description', 'order_id']
    ordering_fields = ['points', 'created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """根据用户权限过滤积分记录"""
        user = self.request.user
        
        if user.is_staff:
            return MemberPoints.objects.all()
        else:
            # 普通用户只能看到自己的积分记录
            return MemberPoints.objects.filter(member__user=user)


class MemberLogViewSet(viewsets.ReadOnlyModelViewSet):
    """会员日志管理视图集"""
    queryset = MemberLog.objects.all()
    serializer_class = MemberLogSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['member', 'log_type']
    search_fields = ['description', 'ip_address']
    ordering_fields = ['created_at']
    ordering = ['-created_at']


class MemberWithdrawViewSet(viewsets.ModelViewSet):
    """会员提现管理视图集"""
    queryset = MemberWithdraw.objects.all()
    serializer_class = MemberWithdrawSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['member', 'status', 'payment_method']
    search_fields = ['withdraw_id', 'bank_account']
    ordering_fields = ['amount', 'created_at']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return MemberWithdrawCreateSerializer
        return MemberWithdrawSerializer
    
    def get_queryset(self):
        """根据用户权限过滤提现记录"""
        user = self.request.user
        
        if user.is_staff:
            return MemberWithdraw.objects.all()
        else:
            # 普通用户只能看到自己的提现记录
            return MemberWithdraw.objects.filter(member__user=user)
    
    def perform_create(self, serializer):
        """创建提现申请"""
        try:
            withdraw = MemberWithdrawService.create_withdraw(
                self.request.user.member.id,
                serializer.validated_data
            )
            serializer.instance = withdraw
        except Exception as e:
            raise serializers.ValidationError(str(e))
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """审核通过提现"""
        try:
            withdraw = self.get_object()
            remark = request.data.get('remark', '')
            
            approved_withdraw = MemberWithdrawService.approve_withdraw(
                pk, request.user.id, remark
            )
            return Response(
                MemberWithdrawSerializer(approved_withdraw).data,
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
            
            rejected_withdraw = MemberWithdrawService.reject_withdraw(
                pk, request.user.id, reject_reason
            )
            return Response(
                MemberWithdrawSerializer(rejected_withdraw).data,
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
            
            completed_withdraw = MemberWithdrawService.complete_withdraw(
                pk, request.user.id, transaction_id
            )
            return Response(
                MemberWithdrawSerializer(completed_withdraw).data,
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class MemberDashboardView(viewsets.ViewSet):
    """会员仪表板视图"""
    permission_classes = [IsAdminUser]
    
    def list(self, request):
        """获取会员仪表板数据"""
        try:
            # 基础统计
            total_members = Member.objects.count()
            active_members = Member.objects.filter(status='active').count()
            total_groups = MemberGroup.objects.filter(status='active').count()
            total_rules = MemberRule.objects.filter(status='active').count()
            
            # 积分和余额统计
            total_points = Member.objects.aggregate(total=Sum('points'))['total'] or 0
            total_balance = MemberBalance.objects.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
            
            # 最近会员
            recent_members = Member.objects.order_by('-joined_at')[:5]
            
            # 热门分组
            top_groups = MemberGroup.objects.annotate(
                member_count=Count('members')
            ).order_by('-member_count')[:5]
            
            # 待处理提现
            pending_withdraws = MemberWithdraw.objects.filter(status='pending').order_by('-created_at')[:5]
            
            dashboard_data = {
                'total_members': total_members,
                'active_members': active_members,
                'total_groups': total_groups,
                'total_rules': total_rules,
                'total_points': total_points,
                'total_balance': total_balance,
                'recent_members': recent_members,
                'top_groups': top_groups,
                'pending_withdraws': pending_withdraws
            }
            
            serializer = MemberDashboardSerializer(dashboard_data)
            return Response(serializer.data)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class MemberStatisticsView(viewsets.ViewSet):
    """会员统计视图"""
    permission_classes = [IsAdminUser]
    
    def list(self, request):
        """获取会员统计数据"""
        try:
            today = timezone.now().date()
            month_start = today.replace(day=1)
            
            # 基础统计
            total_members = Member.objects.count()
            active_members = Member.objects.filter(status='active').count()
            
            # 新增会员统计
            new_members_today = Member.objects.filter(joined_at__date=today).count()
            new_members_this_month = Member.objects.filter(joined_at__date__gte=month_start).count()
            
            # 积分和余额统计
            total_points = Member.objects.aggregate(total=Sum('points'))['total'] or 0
            total_balance = MemberBalance.objects.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
            
            # 提现统计
            total_withdraw_amount = Member.objects.aggregate(total=Sum('total_withdraw_amount'))['total'] or Decimal('0.00')
            pending_withdraws = MemberWithdraw.objects.filter(status='pending').count()
            
            statistics_data = {
                'total_members': total_members,
                'active_members': active_members,
                'new_members_today': new_members_today,
                'new_members_this_month': new_members_this_month,
                'total_points': total_points,
                'total_balance': total_balance,
                'total_withdraw_amount': total_withdraw_amount,
                'pending_withdraws': pending_withdraws
            }
            
            serializer = MemberStatisticsSerializer(statistics_data)
            return Response(serializer.data)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
