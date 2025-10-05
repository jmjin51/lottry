"""
区块链集成URL路由配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# 创建路由器
router = DefaultRouter()
router.register(r'networks', views.BlockchainNetworkViewSet, basename='blockchain-network')
router.register(r'wallets', views.DigitalWalletViewSet, basename='digital-wallet')
router.register(r'tokens', views.TokenViewSet, basename='token')
router.register(r'nfts', views.NFTViewSet, basename='nft')
router.register(r'defi-protocols', views.DeFiProtocolViewSet, basename='defi-protocol')
router.register(r'transactions', views.BlockchainTransactionViewSet, basename='blockchain-transaction')
router.register(r'smart-contracts', views.SmartContractViewSet, basename='smart-contract')
router.register(r'events', views.BlockchainEventViewSet, basename='blockchain-event')
router.register(r'metrics', views.BlockchainMetricViewSet, basename='blockchain-metric')
router.register(r'logs', views.BlockchainLogViewSet, basename='blockchain-log')

app_name = 'blockchain_integration'

urlpatterns = [
    # 路由器URL
    path('', include(router.urls)),
    
    # 区块链网络管理
    path('networks/', views.BlockchainNetworkListView.as_view(), name='network-list'),
    path('networks/create/', views.BlockchainNetworkCreateView.as_view(), name='network-create'),
    path('networks/<uuid:network_id>/', views.BlockchainNetworkDetailView.as_view(), name='network-detail'),
    path('networks/<uuid:network_id>/update/', views.BlockchainNetworkUpdateView.as_view(), name='network-update'),
    path('networks/<uuid:network_id>/delete/', views.BlockchainNetworkDeleteView.as_view(), name='network-delete'),
    path('networks/<uuid:network_id>/status/', views.BlockchainNetworkStatusView.as_view(), name='network-status'),
    path('networks/<uuid:network_id>/connect/', views.BlockchainNetworkConnectView.as_view(), name='network-connect'),
    
    # 数字钱包管理
    path('wallets/', views.DigitalWalletListView.as_view(), name='wallet-list'),
    path('wallets/create/', views.DigitalWalletCreateView.as_view(), name='wallet-create'),
    path('wallets/<uuid:wallet_id>/', views.DigitalWalletDetailView.as_view(), name='wallet-detail'),
    path('wallets/<uuid:wallet_id>/update/', views.DigitalWalletUpdateView.as_view(), name='wallet-update'),
    path('wallets/<uuid:wallet_id>/delete/', views.DigitalWalletDeleteView.as_view(), name='wallet-delete'),
    path('wallets/<uuid:wallet_id>/balance/', views.DigitalWalletBalanceView.as_view(), name='wallet-balance'),
    path('wallets/<uuid:wallet_id>/transactions/', views.DigitalWalletTransactionsView.as_view(), name='wallet-transactions'),
    path('wallets/<uuid:wallet_id>/backup/', views.DigitalWalletBackupView.as_view(), name='wallet-backup'),
    path('wallets/<uuid:wallet_id>/restore/', views.DigitalWalletRestoreView.as_view(), name='wallet-restore'),
    
    # 代币管理
    path('tokens/', views.TokenListView.as_view(), name='token-list'),
    path('tokens/create/', views.TokenCreateView.as_view(), name='token-create'),
    path('tokens/<uuid:token_id>/', views.TokenDetailView.as_view(), name='token-detail'),
    path('tokens/<uuid:token_id>/update/', views.TokenUpdateView.as_view(), name='token-update'),
    path('tokens/<uuid:token_id>/delete/', views.TokenDeleteView.as_view(), name='token-delete'),
    path('tokens/<uuid:token_id>/transfer/', views.TokenTransferView.as_view(), name='token-transfer'),
    path('tokens/<uuid:token_id>/mint/', views.TokenMintView.as_view(), name='token-mint'),
    path('tokens/<uuid:token_id>/burn/', views.TokenBurnView.as_view(), name='token-burn'),
    
    # NFT管理
    path('nfts/', views.NFTListView.as_view(), name='nft-list'),
    path('nfts/create/', views.NFTCreateView.as_view(), name='nft-create'),
    path('nfts/<uuid:nft_id>/', views.NFTDetailView.as_view(), name='nft-detail'),
    path('nfts/<uuid:nft_id>/update/', views.NFTUpdateView.as_view(), name='nft-update'),
    path('nfts/<uuid:nft_id>/delete/', views.NFTDeleteView.as_view(), name='nft-delete'),
    path('nfts/<uuid:nft_id>/transfer/', views.NFTTransferView.as_view(), name='nft-transfer'),
    path('nfts/<uuid:nft_id>/mint/', views.NFTMintView.as_view(), name='nft-mint'),
    path('nfts/<uuid:nft_id>/burn/', views.NFTBurnView.as_view(), name='nft-burn'),
    path('nfts/<uuid:nft_id>/metadata/', views.NFTMetadataView.as_view(), name='nft-metadata'),
    
    # DeFi协议管理
    path('defi-protocols/', views.DeFiProtocolListView.as_view(), name='defi-protocol-list'),
    path('defi-protocols/create/', views.DeFiProtocolCreateView.as_view(), name='defi-protocol-create'),
    path('defi-protocols/<uuid:protocol_id>/', views.DeFiProtocolDetailView.as_view(), name='defi-protocol-detail'),
    path('defi-protocols/<uuid:protocol_id>/update/', views.DeFiProtocolUpdateView.as_view(), name='defi-protocol-update'),
    path('defi-protocols/<uuid:protocol_id>/delete/', views.DeFiProtocolDeleteView.as_view(), name='defi-protocol-delete'),
    path('defi-protocols/<uuid:protocol_id>/interact/', views.DeFiProtocolInteractView.as_view(), name='defi-protocol-interact'),
    path('defi-protocols/<uuid:protocol_id>/yield/', views.DeFiProtocolYieldView.as_view(), name='defi-protocol-yield'),
    
    # 区块链交易管理
    path('transactions/', views.BlockchainTransactionListView.as_view(), name='transaction-list'),
    path('transactions/create/', views.BlockchainTransactionCreateView.as_view(), name='transaction-create'),
    path('transactions/<uuid:transaction_id>/', views.BlockchainTransactionDetailView.as_view(), name='transaction-detail'),
    path('transactions/<uuid:transaction_id>/update/', views.BlockchainTransactionUpdateView.as_view(), name='transaction-update'),
    path('transactions/<uuid:transaction_id>/delete/', views.BlockchainTransactionDeleteView.as_view(), name='transaction-delete'),
    path('transactions/<uuid:transaction_id>/status/', views.BlockchainTransactionStatusView.as_view(), name='transaction-status'),
    path('transactions/<uuid:transaction_id>/confirm/', views.BlockchainTransactionConfirmView.as_view(), name='transaction-confirm'),
    path('transactions/<uuid:transaction_id>/cancel/', views.BlockchainTransactionCancelView.as_view(), name='transaction-cancel'),
    
    # 智能合约管理
    path('smart-contracts/', views.SmartContractListView.as_view(), name='smart-contract-list'),
    path('smart-contracts/create/', views.SmartContractCreateView.as_view(), name='smart-contract-create'),
    path('smart-contracts/<uuid:contract_id>/', views.SmartContractDetailView.as_view(), name='smart-contract-detail'),
    path('smart-contracts/<uuid:contract_id>/update/', views.SmartContractUpdateView.as_view(), name='smart-contract-update'),
    path('smart-contracts/<uuid:contract_id>/delete/', views.SmartContractDeleteView.as_view(), name='smart-contract-delete'),
    path('smart-contracts/<uuid:contract_id>/deploy/', views.SmartContractDeployView.as_view(), name='smart-contract-deploy'),
    path('smart-contracts/<uuid:contract_id>/call/', views.SmartContractCallView.as_view(), name='smart-contract-call'),
    path('smart-contracts/<uuid:contract_id>/events/', views.SmartContractEventsView.as_view(), name='smart-contract-events'),
    
    # 区块链事件管理
    path('events/', views.BlockchainEventListView.as_view(), name='event-list'),
    path('events/<uuid:event_id>/', views.BlockchainEventDetailView.as_view(), name='event-detail'),
    path('events/<uuid:event_id>/update/', views.BlockchainEventUpdateView.as_view(), name='event-update'),
    path('events/<uuid:event_id>/delete/', views.BlockchainEventDeleteView.as_view(), name='event-delete'),
    path('events/<uuid:event_id>/listen/', views.BlockchainEventListenView.as_view(), name='event-listen'),
    path('events/<uuid:event_id>/filter/', views.BlockchainEventFilterView.as_view(), name='event-filter'),
    
    # 区块链指标管理
    path('metrics/', views.BlockchainMetricListView.as_view(), name='metric-list'),
    path('metrics/<uuid:metric_id>/', views.BlockchainMetricDetailView.as_view(), name='metric-detail'),
    path('metrics/collect/', views.BlockchainMetricCollectView.as_view(), name='metric-collect'),
    path('metrics/analyze/', views.BlockchainMetricAnalyzeView.as_view(), name='metric-analyze'),
    path('metrics/export/', views.BlockchainMetricExportView.as_view(), name='metric-export'),
    
    # 区块链日志管理
    path('logs/', views.BlockchainLogListView.as_view(), name='log-list'),
    path('logs/<uuid:log_id>/', views.BlockchainLogDetailView.as_view(), name='log-detail'),
    path('logs/export/', views.BlockchainLogExportView.as_view(), name='log-export'),
    path('logs/clear/', views.BlockchainLogClearView.as_view(), name='log-clear'),
    
    # 统计和分析
    path('statistics/', views.BlockchainStatisticsView.as_view(), name='blockchain-statistics'),
    path('statistics/networks/', views.BlockchainNetworkStatsView.as_view(), name='network-stats'),
    path('statistics/wallets/', views.DigitalWalletStatsView.as_view(), name='wallet-stats'),
    path('statistics/tokens/', views.TokenStatsView.as_view(), name='token-stats'),
    path('statistics/transactions/', views.BlockchainTransactionStatsView.as_view(), name='transaction-stats'),
    path('statistics/performance/', views.BlockchainPerformanceStatsView.as_view(), name='performance-stats'),
    
    # 区块链服务
    path('services/transfer/', views.BlockchainTransferServiceView.as_view(), name='blockchain-transfer'),
    path('services/swap/', views.BlockchainSwapServiceView.as_view(), name='blockchain-swap'),
    path('services/stake/', views.BlockchainStakeServiceView.as_view(), name='blockchain-stake'),
    path('services/yield/', views.BlockchainYieldServiceView.as_view(), name='blockchain-yield'),
    
    # 区块链工具
    path('tools/explorer/', views.BlockchainExplorerView.as_view(), name='blockchain-explorer'),
    path('tools/analyzer/', views.BlockchainAnalyzerView.as_view(), name='blockchain-analyzer'),
    path('tools/validator/', views.BlockchainValidatorView.as_view(), name='blockchain-validator'),
    path('tools/converter/', views.BlockchainConverterView.as_view(), name='blockchain-converter'),
    
    # 区块链API
    path('api/transfer/', views.BlockchainTransferAPIView.as_view(), name='blockchain-transfer-api'),
    path('api/swap/', views.BlockchainSwapAPIView.as_view(), name='blockchain-swap-api'),
    path('api/stake/', views.BlockchainStakeAPIView.as_view(), name='blockchain-stake-api'),
    path('api/yield/', views.BlockchainYieldAPIView.as_view(), name='blockchain-yield-api'),
]