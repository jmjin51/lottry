"""
区块链集成管理界面
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    BlockchainNetwork, BlockchainWallet, BlockchainBlockchainToken, NFT, DeFiProtocol,
    BlockchainTransaction, SmartContract, BlockchainEvent, BlockchainMetric, BlockchainLog
)


@admin.register(BlockchainNetwork)
class BlockchainNetworkAdmin(admin.ModelAdmin):
    """区块链网络管理"""
    list_display = [
        'name', 'network_type', 'chain_id', 'rpc_url', 'status', 'created_at'
    ]
    list_filter = ['network_type', 'status', 'created_at']
    search_fields = ['name', 'description', 'rpc_url']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'network_type']
        }),
        ('网络配置', {
            'fields': ['chain_id', 'rpc_url', 'ws_url', 'explorer_url']
        }),
        ('状态信息', {
            'fields': ['status', 'is_active']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]


@admin.register(BlockchainWallet)
class BlockchainWalletAdmin(admin.ModelAdmin):
    """数字钱包管理"""
    list_display = [
        'name', 'user', 'wallet_type', 'network', 'address', 'status', 'created_at'
    ]
    list_filter = ['wallet_type', 'status', 'created_at', 'network']
    search_fields = ['name', 'user__username', 'address']
    readonly_fields = ['created_at', 'updated_at', 'address', 'private_key']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'user', 'wallet_type']
        }),
        ('网络信息', {
            'fields': ['network', 'address', 'private_key']
        }),
        ('状态信息', {
            'fields': ['status', 'is_active']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'network')


@admin.register(BlockchainToken)
class BlockchainTokenAdmin(admin.ModelAdmin):
    """代币管理"""
    list_display = [
        'name', 'symbol', 'network', 'total_supply', 'decimals', 'created_at'
    ]
    list_filter = ['network', 'decimals', 'created_at']
    search_fields = ['name', 'symbol', 'contract_address']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'symbol', 'description', 'network']
        }),
        ('代币信息', {
            'fields': ['contract_address', 'total_supply', 'decimals', 'price']
        }),
        ('状态信息', {
            'fields': ['is_active', 'is_verified']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('network')


@admin.register(NFT)
class NFTAdmin(admin.ModelAdmin):
    """NFT管理"""
    list_display = [
        'name', 'owner', 'nft_type', 'network', 'token_id', 'created_at'
    ]
    list_filter = ['nft_type', 'network', 'created_at']
    search_fields = ['name', 'description', 'owner__username']
    readonly_fields = ['created_at', 'updated_at', 'token_id']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'owner', 'nft_type']
        }),
        ('NFT信息', {
            'fields': ['network', 'token_id', 'contract_address', 'metadata']
        }),
        ('媒体信息', {
            'fields': ['image_url', 'animation_url', 'external_url']
        }),
        ('状态信息', {
            'fields': ['is_active', 'is_verified']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('owner', 'network')


@admin.register(DeFiProtocol)
class DeFiProtocolAdmin(admin.ModelAdmin):
    """DeFi协议管理"""
    list_display = [
        'name', 'protocol_type', 'network', 'contract_address', 'status', 'created_at'
    ]
    list_filter = ['protocol_type', 'status', 'created_at', 'network']
    search_fields = ['name', 'description', 'contract_address']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'protocol_type']
        }),
        ('网络信息', {
            'fields': ['network', 'contract_address', 'abi']
        }),
        ('状态信息', {
            'fields': ['status', 'is_active']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('network')


@admin.register(BlockchainTransaction)
class BlockchainTransactionAdmin(admin.ModelAdmin):
    """区块链交易管理"""
    list_display = [
        'transaction_hash', 'from_wallet', 'to_address', 'amount', 'status', 'created_at'
    ]
    list_filter = ['status', 'transaction_type', 'created_at']
    search_fields = ['transaction_hash', 'from_wallet__address', 'to_address']
    readonly_fields = ['created_at', 'updated_at', 'transaction_hash']
    fieldsets = [
        ('基本信息', {
            'fields': ['from_wallet', 'to_address', 'amount', 'token_address']
        }),
        ('交易信息', {
            'fields': ['transaction_hash', 'transaction_type', 'gas_limit', 'gas_price']
        }),
        ('状态信息', {
            'fields': ['status', 'block_number', 'block_hash']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('from_wallet', 'network')


@admin.register(SmartContract)
class SmartContractAdmin(admin.ModelAdmin):
    """智能合约管理"""
    list_display = [
        'name', 'contract_type', 'network', 'contract_address', 'status', 'created_by', 'created_at'
    ]
    list_filter = ['contract_type', 'status', 'created_at', 'created_by']
    search_fields = ['name', 'description', 'contract_address']
    readonly_fields = ['created_at', 'updated_at', 'contract_address', 'deployment_tx_hash']
    fieldsets = [
        ('基本信息', {
            'fields': ['name', 'description', 'created_by', 'contract_type']
        }),
        ('合约信息', {
            'fields': ['network', 'contract_address', 'deployment_tx_hash', 'source_code', 'bytecode', 'abi']
        }),
        ('状态信息', {
            'fields': ['status', 'is_active']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('network', 'created_by')


@admin.register(BlockchainEvent)
class BlockchainEventAdmin(admin.ModelAdmin):
    """区块链事件管理"""
    list_display = [
        'event_name', 'network', 'block_number', 'transaction_hash', 'created_at'
    ]
    list_filter = ['network', 'created_at']
    search_fields = ['event_name', 'transaction_hash']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['event_name', 'network', 'contract_address']
        }),
        ('事件信息', {
            'fields': ['block_number', 'transaction_hash', 'log_index', 'data']
        }),
        ('时间信息', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('network')


@admin.register(BlockchainMetric)
class BlockchainMetricAdmin(admin.ModelAdmin):
    """区块链指标管理"""
    list_display = [
        'network', 'metric_name', 'value', 'timestamp'
    ]
    list_filter = ['metric_name', 'timestamp', 'network']
    search_fields = ['network__name', 'metric_name']
    readonly_fields = ['timestamp']
    fieldsets = [
        ('基本信息', {
            'fields': ['network', 'metric_name', 'value']
        }),
        ('时间信息', {
            'fields': ['timestamp']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('network')


@admin.register(BlockchainLog)
class BlockchainLogAdmin(admin.ModelAdmin):
    """区块链日志管理"""
    list_display = [
        'network', 'level', 'message', 'created_at'
    ]
    list_filter = ['level', 'created_at', 'network']
    search_fields = ['message', 'network__name']
    readonly_fields = ['created_at']
    fieldsets = [
        ('基本信息', {
            'fields': ['network', 'level', 'message']
        }),
        ('详细信息', {
            'fields': ['details', 'context']
        }),
        ('时间信息', {
            'fields': ['created_at']
        })
    ]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('network')


# 自定义管理界面
class BlockchainAdminSite(admin.AdminSite):
    """区块链管理站点"""
    site_header = "区块链集成管理系统"
    site_title = "区块链管理"
    index_title = "区块链管理首页"
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('blockchain-dashboard/', self.blockchain_dashboard, name='blockchain-dashboard'),
            path('blockchain-statistics/', self.blockchain_statistics, name='blockchain-statistics'),
            path('blockchain-monitoring/', self.blockchain_monitoring, name='blockchain-monitoring'),
        ]
        return custom_urls + urls
    
    def blockchain_dashboard(self, request):
        """区块链仪表板"""
        from django.shortcuts import render
        from django.db.models import Count, Sum, Avg
        
        # 统计信息
        stats = {
            'total_networks': BlockchainNetwork.objects.count(),
            'total_wallets': BlockchainWallet.objects.count(),
            'total_tokens': BlockchainToken.objects.count(),
            'total_nfts': NFT.objects.count(),
            'total_transactions': BlockchainTransaction.objects.count(),
            'total_contracts': SmartContract.objects.count(),
            'active_wallets': BlockchainWallet.objects.filter(status='active').count(),
            'pending_transactions': BlockchainTransaction.objects.filter(status='pending').count(),
        }
        
        # 最近的交易
        recent_transactions = BlockchainTransaction.objects.select_related(
            'from_wallet', 'network'
        ).order_by('-created_at')[:10]
        
        # 网络状态
        network_status = BlockchainNetwork.objects.values('status').annotate(count=Count('id'))
        
        # 代币统计
        token_stats = BlockchainToken.objects.values('network__name').annotate(count=Count('id'))
        
        context = {
            'stats': stats,
            'recent_transactions': recent_transactions,
            'network_status': network_status,
            'token_stats': token_stats,
        }
        
        return render(request, 'admin/blockchain_dashboard.html', context)
    
    def blockchain_statistics(self, request):
        """区块链统计"""
        from django.shortcuts import render
        from django.db.models import Count, Sum, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 时间范围
        now = timezone.now()
        last_24h = now - timedelta(hours=24)
        last_7d = now - timedelta(days=7)
        last_30d = now - timedelta(days=30)
        
        # 统计信息
        stats = {
            'transactions_24h': BlockchainTransaction.objects.filter(created_at__gte=last_24h).count(),
            'transactions_7d': BlockchainTransaction.objects.filter(created_at__gte=last_7d).count(),
            'transactions_30d': BlockchainTransaction.objects.filter(created_at__gte=last_30d).count(),
            'total_volume': BlockchainTransaction.objects.filter(
                status='completed'
            ).aggregate(total=Sum('amount'))['total'],
            'avg_transaction_value': BlockchainTransaction.objects.filter(
                status='completed'
            ).aggregate(avg=Avg('amount'))['avg'],
            'success_rate': BlockchainTransaction.objects.filter(
                created_at__gte=last_7d
            ).aggregate(
                success_rate=Count('id', filter=Q(status='completed')) / Count('id') * 100
            )['success_rate'],
        }
        
        # 按网络统计交易
        network_stats = BlockchainTransaction.objects.values('network__name').annotate(
            count=Count('id'),
            total_volume=Sum('amount')
        )
        
        # 按状态统计交易
        transaction_status_stats = BlockchainTransaction.objects.values('status').annotate(count=Count('id'))
        
        context = {
            'stats': stats,
            'network_stats': network_stats,
            'transaction_status_stats': transaction_status_stats,
        }
        
        return render(request, 'admin/blockchain_statistics.html', context)
    
    def blockchain_monitoring(self, request):
        """区块链监控"""
        from django.shortcuts import render
        from django.db.models import Count, Avg
        from django.utils import timezone
        from datetime import timedelta
        
        # 当前时间
        now = timezone.now()
        last_hour = now - timedelta(hours=1)
        
        # 监控数据
        monitoring_data = {
            'active_networks': BlockchainNetwork.objects.filter(status='active').count(),
            'active_wallets': BlockchainWallet.objects.filter(status='active').count(),
            'pending_transactions': BlockchainTransaction.objects.filter(status='pending').count(),
            'recent_errors': BlockchainLog.objects.filter(
                level='error', created_at__gte=last_hour
            ).count(),
            'avg_gas_price': BlockchainTransaction.objects.aggregate(avg_gas=Avg('gas_price'))['avg_gas'],
        }
        
        # 最近的错误
        recent_errors = BlockchainLog.objects.filter(level='error').order_by('-created_at')[:10]
        
        # 网络性能
        network_performance = BlockchainNetwork.objects.annotate(
            transaction_count=Count('blockchaintransaction'),
            avg_gas_price=Avg('blockchaintransaction__gas_price')
        ).filter(transaction_count__gt=0)
        
        context = {
            'monitoring_data': monitoring_data,
            'recent_errors': recent_errors,
            'network_performance': network_performance,
        }
        
        return render(request, 'admin/blockchain_monitoring.html', context)


# 注册管理界面
admin.site.register(BlockchainNetwork, BlockchainNetworkAdmin)
admin.site.register(BlockchainWallet, BlockchainWalletAdmin)
admin.site.register(BlockchainToken, BlockchainTokenAdmin)
admin.site.register(NFT, NFTAdmin)
admin.site.register(DeFiProtocol, DeFiProtocolAdmin)
admin.site.register(BlockchainTransaction, BlockchainTransactionAdmin)
admin.site.register(SmartContract, SmartContractAdmin)
admin.site.register(BlockchainEvent, BlockchainEventAdmin)
admin.site.register(BlockchainMetric, BlockchainMetricAdmin)
admin.site.register(BlockchainLog, BlockchainLogAdmin)
