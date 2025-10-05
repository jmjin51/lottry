"""
店铺管理API视图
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
    Store, StoreStaff, StorePoints, StoreRedPacket,
    StorePartnership, StoreAnnouncement, StoreTransaction,
    StoreGameplay, StoreCollection
)
from .serializers import (
    StoreSerializer, StoreCreateSerializer, StoreStaffSerializer, StoreStaffCreateSerializer,
    StorePointsSerializer, StoreRedPacketSerializer, StorePartnershipSerializer,
    StoreAnnouncementSerializer, StoreTransactionSerializer, StoreGameplaySerializer,
    StoreCollectionSerializer, StoreStatisticsSerializer, StoreDashboardSerializer
)
from .services import (
    StoreService, StoreStaffService, StorePointsService,
    StoreRedPacketService, StoreTransactionService, StoreCollectionService
)


class StoreViewSet(viewsets.ModelViewSet):
    """店铺管理视图集"""
    queryset = Store.objects.all()
    serializer_class = StoreSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'level', 'province', 'city', 'district']
    search_fields = ['store_name', 'store_code', 'contact_person', 'phone']
    ordering_fields = ['created_at', 'total_sales', 'total_commission']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return StoreCreateSerializer
        return StoreSerializer
    
    def get_queryset(self):
        """根据用户权限过滤店铺"""
        user = self.request.user
        
        if user.is_staff:
            # 管理员可以看到所有店铺
            return Store.objects.all()
        else:
            # 普通用户只能看到自己的店铺
            return Store.objects.filter(owner=user)
    
    def perform_create(self, serializer):
        """创建店铺时设置所有者"""
        serializer.save(
            owner=self.request.user,
            created_by=self.request.user
        )
    
    @action(detail=True, methods=['get'])
    def statistics(self, request, pk=None):
        """获取店铺统计信息"""
        try:
            stats = StoreService.get_store_statistics(pk)
            serializer = StoreStatisticsSerializer(stats)
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def add_staff(self, request, pk=None):
        """添加员工"""
        try:
            store = self.get_object()
            staff_data = request.data
            staff_data['store'] = store.id
            
            serializer = StoreStaffCreateSerializer(
                data=staff_data,
                context={'store': store}
            )
            if serializer.is_valid():
                staff = StoreStaffService.add_staff(pk, staff_data['user'], staff_data)
                return Response(
                    StoreStaffSerializer(staff).data,
                    status=status.HTTP_201_CREATED
                )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['get'])
    def staff(self, request, pk=None):
        """获取店铺员工列表"""
        store = self.get_object()
        staff = StoreStaff.objects.filter(store=store)
        serializer = StoreStaffSerializer(staff, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def transactions(self, request, pk=None):
        """获取店铺交易记录"""
        store = self.get_object()
        transactions = StoreTransaction.objects.filter(store=store)
        
        # 过滤参数
        transaction_type = request.query_params.get('type')
        if transaction_type:
            transactions = transactions.filter(transaction_type=transaction_type)
        
        serializer = StoreTransactionSerializer(transactions, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def red_packets(self, request, pk=None):
        """获取店铺红包列表"""
        store = self.get_object()
        red_packets = StoreRedPacket.objects.filter(store=store)
        
        # 过滤参数
        status_filter = request.query_params.get('status')
        if status_filter:
            red_packets = red_packets.filter(status=status_filter)
        
        serializer = StoreRedPacketSerializer(red_packets, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def create_red_packet(self, request, pk=None):
        """创建红包"""
        try:
            store = self.get_object()
            packet_data = request.data
            packet_data['store'] = store.id
            
            red_packet = StoreRedPacketService.create_red_packet(pk, packet_data)
            serializer = StoreRedPacketSerializer(red_packet)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class StoreStaffViewSet(viewsets.ModelViewSet):
    """店铺员工管理视图集"""
    queryset = StoreStaff.objects.all()
    serializer_class = StoreStaffSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['role', 'status', 'store']
    search_fields = ['user__username', 'user__email']
    ordering_fields = ['joined_at', 'base_salary']
    ordering = ['-joined_at']
    
    def get_queryset(self):
        """根据用户权限过滤员工"""
        user = self.request.user
        
        if user.is_staff:
            return StoreStaff.objects.all()
        else:
            # 普通用户只能看到自己店铺的员工
            return StoreStaff.objects.filter(store__owner=user)
    
    @action(detail=True, methods=['post'])
    def update_permissions(self, request, pk=None):
        """更新员工权限"""
        try:
            staff = self.get_object()
            permissions = request.data
            
            updated_staff = StoreStaffService.update_staff_permissions(pk, permissions)
            serializer = StoreStaffSerializer(updated_staff)
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """停用员工"""
        try:
            staff = self.get_object()
            staff.status = 'inactive'
            staff.left_at = timezone.now()
            staff.save()
            
            serializer = StoreStaffSerializer(staff)
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class StorePointsViewSet(viewsets.ReadOnlyModelViewSet):
    """店铺积分管理视图集"""
    queryset = StorePoints.objects.all()
    serializer_class = StorePointsSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['store', 'user', 'point_type']
    search_fields = ['user__username', 'description']
    ordering_fields = ['created_at', 'points']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """根据用户权限过滤积分记录"""
        user = self.request.user
        
        if user.is_staff:
            return StorePoints.objects.all()
        else:
            # 普通用户只能看到自己店铺的积分记录
            return StorePoints.objects.filter(store__owner=user)
    
    @action(detail=False, methods=['post'])
    def earn_points(self, request):
        """用户获得积分"""
        try:
            store_id = request.data.get('store_id')
            user_id = request.data.get('user_id')
            points = request.data.get('points')
            description = request.data.get('description', '')
            order_id = request.data.get('order_id', '')
            staff_id = request.data.get('staff_id')
            
            point_record = StorePointsService.earn_points(
                store_id, user_id, points, description, order_id, staff_id
            )
            
            serializer = StorePointsSerializer(point_record)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['post'])
    def spend_points(self, request):
        """用户消费积分"""
        try:
            store_id = request.data.get('store_id')
            user_id = request.data.get('user_id')
            points = request.data.get('points')
            description = request.data.get('description', '')
            order_id = request.data.get('order_id', '')
            staff_id = request.data.get('staff_id')
            
            point_record = StorePointsService.spend_points(
                store_id, user_id, points, description, order_id, staff_id
            )
            
            serializer = StorePointsSerializer(point_record)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class StoreRedPacketViewSet(viewsets.ModelViewSet):
    """店铺红包管理视图集"""
    queryset = StoreRedPacket.objects.all()
    serializer_class = StoreRedPacketSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['store', 'packet_type', 'status', 'is_public']
    search_fields = ['packet_name', 'description']
    ordering_fields = ['created_at', 'total_amount']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """根据用户权限过滤红包"""
        user = self.request.user
        
        if user.is_staff:
            return StoreRedPacket.objects.all()
        else:
            # 普通用户只能看到自己店铺的红包
            return StoreRedPacket.objects.filter(store__owner=user)
    
    @action(detail=True, methods=['post'])
    def use_packet(self, request, pk=None):
        """使用红包"""
        try:
            order_id = request.data.get('order_id')
            amount = Decimal(str(request.data.get('amount')))
            
            success = StoreRedPacketService.use_red_packet(pk, order_id, amount)
            
            if success:
                return Response({'message': '红包使用成功'})
            else:
                return Response(
                    {'error': '红包使用失败'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class StoreTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """店铺流水管理视图集"""
    queryset = StoreTransaction.objects.all()
    serializer_class = StoreTransactionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['store', 'transaction_type', 'status']
    search_fields = ['order_id', 'description']
    ordering_fields = ['created_at', 'amount']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """根据用户权限过滤交易记录"""
        user = self.request.user
        
        if user.is_staff:
            return StoreTransaction.objects.all()
        else:
            # 普通用户只能看到自己店铺的交易记录
            return StoreTransaction.objects.filter(store__owner=user)


class StoreCollectionViewSet(viewsets.ModelViewSet):
    """店铺收款管理视图集"""
    queryset = StoreCollection.objects.all()
    serializer_class = StoreCollectionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['store', 'payment_method', 'status']
    search_fields = ['order_id', 'transaction_id']
    ordering_fields = ['created_at', 'amount']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """根据用户权限过滤收款记录"""
        user = self.request.user
        
        if user.is_staff:
            return StoreCollection.objects.all()
        else:
            # 普通用户只能看到自己店铺的收款记录
            return StoreCollection.objects.filter(store__owner=user)
    
    @action(detail=True, methods=['post'])
    def complete_collection(self, request, pk=None):
        """完成收款"""
        try:
            transaction_id = request.data.get('transaction_id', '')
            
            collection = StoreCollectionService.complete_collection(pk, transaction_id)
            serializer = StoreCollectionSerializer(collection)
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class StoreDashboardView(viewsets.ViewSet):
    """店铺仪表板视图"""
    permission_classes = [IsAdminUser]
    
    def list(self, request):
        """获取店铺仪表板数据"""
        try:
            # 基础统计
            total_stores = Store.objects.count()
            active_stores = Store.objects.filter(status='active').count()
            
            # 销售统计
            total_sales = StoreTransaction.objects.filter(
                transaction_type='sale',
                status='completed'
            ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
            
            total_commission = StoreTransaction.objects.filter(
                transaction_type='commission',
                status='completed'
            ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
            
            # 员工统计
            total_staff = StoreStaff.objects.filter(status='active').count()
            
            # 最近店铺
            recent_stores = Store.objects.order_by('-created_at')[:5]
            
            # 销售排行
            top_stores = Store.objects.order_by('-total_sales')[:5]
            
            dashboard_data = {
                'total_stores': total_stores,
                'active_stores': active_stores,
                'total_sales': total_sales,
                'total_commission': total_commission,
                'total_staff': total_staff,
                'recent_stores': recent_stores,
                'top_stores': top_stores
            }
            
            serializer = StoreDashboardSerializer(dashboard_data)
            return Response(serializer.data)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
