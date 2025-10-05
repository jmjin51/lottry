from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from django.db.models import Q
from ..models import LotteryType, LotteryPeriod, Bet, WinningRecord
from ..serializers import (
    LotteryTypeSerializer,
    LotteryPeriodSerializer,
    BetSerializer,
    WinningRecordSerializer
)

class LotteryTypeViewSet(viewsets.ReadOnlyModelViewSet):
    """彩票类型视图集"""
    queryset = LotteryType.objects.filter(is_active=True)
    serializer_class = LotteryTypeSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get('category', None)
        if category:
            queryset = queryset.filter(category=category)
        return queryset

    @action(detail=False, methods=['get'])
    def hot(self):
        """热门彩票"""
        queryset = self.get_queryset().filter(is_hot=True)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def recommended(self):
        """推荐彩票"""
        queryset = self.get_queryset().filter(is_recommended=True)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

class LotteryPeriodViewSet(viewsets.ReadOnlyModelViewSet):
    """彩票期号视图集"""
    queryset = LotteryPeriod.objects.all()
    serializer_class = LotteryPeriodSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = super().get_queryset()
        lottery_type = self.request.query_params.get('lottery_type', None)
        if lottery_type:
            queryset = queryset.filter(lottery_type_id=lottery_type)
        status = self.request.query_params.get('status', None)
        if status:
            queryset = queryset.filter(status=status)
        return queryset

    @action(detail=False, methods=['get'])
    def current(self, request):
        """当前可投注期号"""
        now = timezone.now()
        queryset = self.get_queryset().filter(
            Q(start_time__lte=now, end_time__gte=now, status='on_sale') |
            Q(status='pending', start_time__gt=now)
        ).order_by('lottery_type', 'start_time')
        
        # 每个彩票类型只返回最近的一期
        result = {}
        for period in queryset:
            if period.lottery_type_id not in result:
                result[period.lottery_type_id] = period
        
        serializer = self.get_serializer(result.values(), many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def latest_draw(self, request):
        """最新开奖期号"""
        queryset = self.get_queryset().filter(
            status='completed'
        ).order_by('lottery_type', '-draw_time')
        
        # 每个彩票类型只返回最近一期开奖结果
        result = {}
        for period in queryset:
            if period.lottery_type_id not in result:
                result[period.lottery_type_id] = period
        
        serializer = self.get_serializer(result.values(), many=True)
        return Response(serializer.data)

class BetViewSet(viewsets.ModelViewSet):
    """投注记录视图集"""
    serializer_class = BetSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Bet.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # 检查用户余额
        user = request.user
        amount = serializer.validated_data['amount']
        if user.balance < amount:
            return Response(
                {'detail': '账户余额不足'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # 创建投注记录
        bet = serializer.save()
        
        # 扣除用户余额
        user.balance -= amount
        user.save()
        
        # 更新投注状态
        bet.status = 'paid'
        bet.pay_time = timezone.now()
        bet.save()
        
        headers = self.get_success_headers(serializer.data)
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers
        )

    @action(detail=False, methods=['get'])
    def current(self, request):
        """当前投注"""
        queryset = self.get_queryset().filter(
            Q(status='pending') |
            Q(status='paid', period__status__in=['on_sale', 'closed', 'drawing'])
        )
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def history(self, request):
        """历史投注"""
        queryset = self.get_queryset().filter(
            status__in=['completed', 'cancelled']
        )
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

class WinningRecordViewSet(viewsets.ReadOnlyModelViewSet):
    """中奖记录视图集"""
    serializer_class = WinningRecordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return WinningRecord.objects.filter(bet__user=self.request.user)
