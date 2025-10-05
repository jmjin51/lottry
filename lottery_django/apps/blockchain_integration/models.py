"""
区块链集成模型
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class BlockchainNetwork(models.Model):
    """区块链网络"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='网络名称')
    description = models.TextField(verbose_name='网络描述')
    
    # 网络信息
    network_type = models.CharField(max_length=50, verbose_name='网络类型', choices=[
        ('ethereum', '以太坊'),
        ('bitcoin', '比特币'),
        ('polygon', 'Polygon'),
        ('binance_smart_chain', '币安智能链'),
        ('solana', 'Solana'),
        ('cardano', 'Cardano'),
        ('polkadot', 'Polkadot'),
        ('custom', '自定义'),
    ])
    
    # 网络配置
    rpc_url = models.URLField(verbose_name='RPC URL')
    chain_id = models.IntegerField(verbose_name='链ID')
    network_config = models.JSONField(default=dict, verbose_name='网络配置')
    
    # 网络状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('error', '错误'),
    ], default='active')
    
    # 网络统计
    block_height = models.BigIntegerField(default=0, verbose_name='区块高度')
    gas_price = models.BigIntegerField(default=0, verbose_name='Gas价格')
    last_sync = models.DateTimeField(null=True, blank=True, verbose_name='最后同步时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '区块链网络'
        verbose_name_plural = '区块链网络'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['network_type', 'status']),
            models.Index(fields=['chain_id', 'status']),
        ]


class BlockchainWallet(models.Model):
    """区块链钱包"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blockchain_wallets')
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='wallets')
    
    # 钱包信息
    address = models.CharField(max_length=100, unique=True, verbose_name='钱包地址')
    private_key = models.TextField(verbose_name='私钥')
    public_key = models.TextField(verbose_name='公钥')
    
    # 钱包类型
    wallet_type = models.CharField(max_length=50, verbose_name='钱包类型', choices=[
        ('hot', '热钱包'),
        ('cold', '冷钱包'),
        ('hardware', '硬件钱包'),
        ('multisig', '多重签名'),
    ], default='hot')
    
    # 钱包状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_verified = models.BooleanField(default=False, verbose_name='是否验证')
    
    # 余额信息
    balance = models.DecimalField(max_digits=20, decimal_places=8, default=0, verbose_name='余额')
    last_balance_update = models.DateTimeField(null=True, blank=True, verbose_name='最后余额更新')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '区块链钱包'
        verbose_name_plural = '区块链钱包'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'network']),
            models.Index(fields=['address', 'is_active']),
            models.Index(fields=['wallet_type', 'is_active']),
        ]


class BlockchainToken(models.Model):
    """区块链代币"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='tokens')
    
    # 代币信息
    name = models.CharField(max_length=100, verbose_name='代币名称')
    symbol = models.CharField(max_length=20, verbose_name='代币符号')
    contract_address = models.CharField(max_length=100, verbose_name='合约地址')
    
    # 代币配置
    decimals = models.IntegerField(default=18, verbose_name='小数位数')
    total_supply = models.DecimalField(max_digits=20, decimal_places=8, verbose_name='总供应量')
    token_type = models.CharField(max_length=50, verbose_name='代币类型', choices=[
        ('erc20', 'ERC-20'),
        ('erc721', 'ERC-721'),
        ('erc1155', 'ERC-1155'),
        ('native', '原生代币'),
        ('custom', '自定义'),
    ])
    
    # 代币状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_verified = models.BooleanField(default=False, verbose_name='是否验证')
    
    # 价格信息
    price_usd = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True, verbose_name='USD价格')
    price_btc = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True, verbose_name='BTC价格')
    last_price_update = models.DateTimeField(null=True, blank=True, verbose_name='最后价格更新')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '区块链代币'
        verbose_name_plural = '区块链代币'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['network', 'token_type']),
            models.Index(fields=['symbol', 'is_active']),
            models.Index(fields=['contract_address']),
        ]


class BlockchainTransaction(models.Model):
    """区块链交易"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='transactions')
    wallet = models.ForeignKey(BlockchainWallet, on_delete=models.CASCADE, related_name='transactions')
    
    # 交易信息
    tx_hash = models.CharField(max_length=100, unique=True, verbose_name='交易哈希')
    block_number = models.BigIntegerField(verbose_name='区块号')
    block_hash = models.CharField(max_length=100, verbose_name='区块哈希')
    
    # 交易详情
    from_address = models.CharField(max_length=100, verbose_name='发送地址')
    to_address = models.CharField(max_length=100, verbose_name='接收地址')
    value = models.DecimalField(max_digits=20, decimal_places=8, verbose_name='交易金额')
    token = models.ForeignKey(BlockchainToken, on_delete=models.SET_NULL, null=True, blank=True, related_name='transactions')
    
    # 交易配置
    gas_limit = models.BigIntegerField(verbose_name='Gas限制')
    gas_price = models.BigIntegerField(verbose_name='Gas价格')
    gas_used = models.BigIntegerField(null=True, blank=True, verbose_name='已使用Gas')
    nonce = models.BigIntegerField(verbose_name='Nonce')
    
    # 交易状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('pending', '待确认'),
        ('confirmed', '已确认'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ], default='pending')
    
    # 时间信息
    timestamp = models.DateTimeField(verbose_name='交易时间')
    confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='确认时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '区块链交易'
        verbose_name_plural = '区块链交易'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['network', 'status']),
            models.Index(fields=['wallet', 'status']),
            models.Index(fields=['tx_hash']),
            models.Index(fields=['block_number', 'timestamp']),
        ]


class SmartContract(models.Model):
    """智能合约"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='contracts')
    
    # 合约信息
    name = models.CharField(max_length=200, verbose_name='合约名称')
    description = models.TextField(verbose_name='合约描述')
    contract_address = models.CharField(max_length=100, unique=True, verbose_name='合约地址')
    
    # 合约配置
    abi = models.JSONField(default=dict, verbose_name='ABI')
    bytecode = models.TextField(verbose_name='字节码')
    source_code = models.TextField(verbose_name='源代码')
    
    # 合约状态
    status = models.CharField(max_length=20, verbose_name='状态', choices=[
        ('deployed', '已部署'),
        ('active', '活跃'),
        ('paused', '已暂停'),
        ('upgraded', '已升级'),
        ('destroyed', '已销毁'),
    ], default='deployed')
    
    # 部署信息
    deployer = models.CharField(max_length=100, verbose_name='部署者')
    deployment_tx = models.CharField(max_length=100, verbose_name='部署交易')
    deployment_block = models.BigIntegerField(verbose_name='部署区块')
    
    # 时间信息
    deployed_at = models.DateTimeField(verbose_name='部署时间')
    last_interaction = models.DateTimeField(null=True, blank=True, verbose_name='最后交互时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '智能合约'
        verbose_name_plural = '智能合约'
        ordering = ['-deployed_at']
        indexes = [
            models.Index(fields=['network', 'status']),
            models.Index(fields=['contract_address']),
            models.Index(fields=['deployer', 'deployed_at']),
        ]


class NFT(models.Model):
    """NFT"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    contract = models.ForeignKey(SmartContract, on_delete=models.CASCADE, related_name='nfts')
    owner = models.ForeignKey(BlockchainWallet, on_delete=models.CASCADE, related_name='nfts')
    
    # NFT信息
    token_id = models.BigIntegerField(verbose_name='代币ID')
    name = models.CharField(max_length=200, verbose_name='NFT名称')
    description = models.TextField(verbose_name='NFT描述')
    image_url = models.URLField(verbose_name='图片URL')
    metadata = models.JSONField(default=dict, verbose_name='元数据')
    
    # NFT属性
    attributes = models.JSONField(default=list, verbose_name='属性')
    rarity_score = models.FloatField(null=True, blank=True, verbose_name='稀有度分数')
    
    # NFT状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_listed = models.BooleanField(default=False, verbose_name='是否上架')
    is_transferable = models.BooleanField(default=True, verbose_name='是否可转移')
    
    # 价格信息
    price = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True, verbose_name='价格')
    currency = models.ForeignKey(BlockchainToken, on_delete=models.SET_NULL, null=True, blank=True, related_name='nft_prices')
    
    # 时间信息
    minted_at = models.DateTimeField(verbose_name='铸造时间')
    last_transfer = models.DateTimeField(null=True, blank=True, verbose_name='最后转移时间')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'NFT'
        verbose_name_plural = 'NFT'
        ordering = ['-minted_at']
        indexes = [
            models.Index(fields=['contract', 'token_id']),
            models.Index(fields=['owner', 'is_active']),
            models.Index(fields=['is_listed', 'price']),
        ]


class DeFiProtocol(models.Model):
    """DeFi协议"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='defi_protocols')
    
    # 协议信息
    name = models.CharField(max_length=200, verbose_name='协议名称')
    description = models.TextField(verbose_name='协议描述')
    protocol_type = models.CharField(max_length=50, verbose_name='协议类型', choices=[
        ('dex', '去中心化交易所'),
        ('lending', '借贷协议'),
        ('yield_farming', '收益农场'),
        ('staking', '质押协议'),
        ('insurance', '保险协议'),
        ('derivatives', '衍生品协议'),
    ])
    
    # 协议配置
    contracts = models.JSONField(default=list, verbose_name='合约列表')
    tokens = models.JSONField(default=list, verbose_name='支持的代币')
    apy = models.FloatField(null=True, blank=True, verbose_name='年化收益率')
    
    # 协议状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_verified = models.BooleanField(default=False, verbose_name='是否验证')
    
    # 统计信息
    total_value_locked = models.DecimalField(max_digits=20, decimal_places=8, default=0, verbose_name='总锁定价值')
    user_count = models.IntegerField(default=0, verbose_name='用户数量')
    transaction_count = models.BigIntegerField(default=0, verbose_name='交易数量')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'DeFi协议'
        verbose_name_plural = 'DeFi协议'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['network', 'protocol_type']),
            models.Index(fields=['is_active', 'is_verified']),
            models.Index(fields=['total_value_locked']),
        ]


class BlockchainEvent(models.Model):
    """区块链事件"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='events')
    contract = models.ForeignKey(SmartContract, on_delete=models.CASCADE, related_name='events')
    
    # 事件信息
    event_name = models.CharField(max_length=100, verbose_name='事件名称')
    event_signature = models.CharField(max_length=200, verbose_name='事件签名')
    block_number = models.BigIntegerField(verbose_name='区块号')
    transaction_hash = models.CharField(max_length=100, verbose_name='交易哈希')
    log_index = models.IntegerField(verbose_name='日志索引')
    
    # 事件数据
    topics = models.JSONField(default=list, verbose_name='主题')
    data = models.JSONField(default=dict, verbose_name='数据')
    
    # 时间信息
    timestamp = models.DateTimeField(verbose_name='时间戳')
    
    class Meta:
        verbose_name = '区块链事件'
        verbose_name_plural = '区块链事件'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['network', 'event_name']),
            models.Index(fields=['contract', 'event_name']),
            models.Index(fields=['block_number', 'timestamp']),
        ]


class BlockchainAnalytics(models.Model):
    """区块链分析"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='analytics')
    
    # 分析指标
    metric_name = models.CharField(max_length=100, verbose_name='指标名称')
    metric_value = models.FloatField(verbose_name='指标值')
    metric_type = models.CharField(max_length=50, verbose_name='指标类型', choices=[
        ('transaction_count', '交易数量'),
        ('active_addresses', '活跃地址'),
        ('gas_usage', 'Gas使用量'),
        ('block_time', '出块时间'),
        ('hash_rate', '算力'),
        ('difficulty', '难度'),
        ('price', '价格'),
        ('volume', '交易量'),
    ])
    
    # 分析维度
    dimensions = models.JSONField(default=dict, verbose_name='分析维度')
    
    # 时间信息
    date = models.DateField(verbose_name='日期')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    class Meta:
        verbose_name = '区块链分析'
        verbose_name_plural = '区块链分析'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['network', 'metric_name']),
            models.Index(fields=['metric_type', 'date']),
            models.Index(fields=['date', 'timestamp']),
        ]
