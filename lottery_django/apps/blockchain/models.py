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
    name = models.CharField(max_length=100, verbose_name='网络名称')
    network_type = models.CharField(max_length=50, verbose_name='网络类型', choices=[
        ('ethereum', '以太坊'),
        ('bitcoin', '比特币'),
        ('polygon', 'Polygon'),
        ('bsc', '币安智能链'),
        ('solana', 'Solana'),
        ('cardano', 'Cardano'),
    ])
    
    # 网络配置
    rpc_url = models.URLField(verbose_name='RPC URL')
    chain_id = models.IntegerField(verbose_name='链ID')
    currency_symbol = models.CharField(max_length=10, verbose_name='货币符号')
    currency_decimals = models.IntegerField(default=18, verbose_name='货币精度')
    
    # 合约信息
    contract_address = models.CharField(max_length=42, verbose_name='合约地址')
    contract_abi = models.JSONField(verbose_name='合约ABI')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_testnet = models.BooleanField(default=False, verbose_name='是否测试网')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '区块链网络'
        verbose_name_plural = '区块链网络'
        ordering = ['-created_at']


class BlockchainTransaction(models.Model):
    """区块链交易"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='transactions')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blockchain_transactions')
    
    # 交易信息
    transaction_hash = models.CharField(max_length=66, unique=True, verbose_name='交易哈希')
    block_number = models.BigIntegerField(verbose_name='区块号')
    block_hash = models.CharField(max_length=66, verbose_name='区块哈希')
    
    # 交易详情
    from_address = models.CharField(max_length=42, verbose_name='发送地址')
    to_address = models.CharField(max_length=42, verbose_name='接收地址')
    value = models.DecimalField(max_digits=20, decimal_places=8, verbose_name='交易金额')
    gas_used = models.BigIntegerField(verbose_name='Gas使用量')
    gas_price = models.BigIntegerField(verbose_name='Gas价格')
    transaction_fee = models.DecimalField(max_digits=20, decimal_places=8, verbose_name='交易手续费')
    
    # 状态
    status = models.CharField(max_length=20, verbose_name='交易状态', choices=[
        ('pending', '待确认'),
        ('confirmed', '已确认'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ], default='pending')
    
    # 确认信息
    confirmations = models.IntegerField(default=0, verbose_name='确认数')
    is_confirmed = models.BooleanField(default=False, verbose_name='是否已确认')
    
    # 时间戳
    timestamp = models.DateTimeField(verbose_name='交易时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '区块链交易'
        verbose_name_plural = '区块链交易'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['transaction_hash']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['network', 'status']),
        ]


class SmartContract(models.Model):
    """智能合约"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='合约名称')
    description = models.TextField(verbose_name='合约描述')
    
    # 合约信息
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='contracts')
    contract_address = models.CharField(max_length=42, verbose_name='合约地址')
    contract_abi = models.JSONField(verbose_name='合约ABI')
    contract_bytecode = models.TextField(verbose_name='合约字节码')
    
    # 合约类型
    contract_type = models.CharField(max_length=50, verbose_name='合约类型', choices=[
        ('lottery', '彩票合约'),
        ('payment', '支付合约'),
        ('token', '代币合约'),
        ('nft', 'NFT合约'),
        ('governance', '治理合约'),
    ])
    
    # 版本信息
    version = models.CharField(max_length=20, verbose_name='版本')
    is_verified = models.BooleanField(default=False, verbose_name='是否已验证')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '智能合约'
        verbose_name_plural = '智能合约'
        ordering = ['-created_at']


class BlockchainWallet(models.Model):
    """区块链钱包"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blockchain_wallets')
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='wallets')
    
    # 钱包信息
    address = models.CharField(max_length=42, verbose_name='钱包地址')
    private_key = models.TextField(verbose_name='私钥', help_text='加密存储')
    public_key = models.TextField(verbose_name='公钥')
    
    # 余额信息
    balance = models.DecimalField(max_digits=20, decimal_places=8, default=0, verbose_name='余额')
    last_balance_update = models.DateTimeField(null=True, blank=True, verbose_name='最后余额更新')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_verified = models.BooleanField(default=False, verbose_name='是否已验证')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '区块链钱包'
        verbose_name_plural = '区块链钱包'
        unique_together = ['user', 'network']
        indexes = [
            models.Index(fields=['address']),
            models.Index(fields=['user', 'network']),
        ]


class Token(models.Model):
    """代币"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='tokens')
    
    # 代币信息
    name = models.CharField(max_length=100, verbose_name='代币名称')
    symbol = models.CharField(max_length=10, verbose_name='代币符号')
    contract_address = models.CharField(max_length=42, verbose_name='合约地址')
    decimals = models.IntegerField(verbose_name='精度')
    
    # 代币类型
    token_type = models.CharField(max_length=20, verbose_name='代币类型', choices=[
        ('erc20', 'ERC-20'),
        ('erc721', 'ERC-721'),
        ('erc1155', 'ERC-1155'),
        ('native', '原生代币'),
    ])
    
    # 价格信息
    price_usd = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True, verbose_name='USD价格')
    market_cap = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True, verbose_name='市值')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_verified = models.BooleanField(default=False, verbose_name='是否已验证')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '代币'
        verbose_name_plural = '代币'
        unique_together = ['network', 'contract_address']
        ordering = ['-market_cap']


class NFT(models.Model):
    """NFT"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='nfts')
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='nfts')
    
    # NFT信息
    token_id = models.CharField(max_length=100, verbose_name='Token ID')
    contract_address = models.CharField(max_length=42, verbose_name='合约地址')
    name = models.CharField(max_length=200, verbose_name='NFT名称')
    description = models.TextField(verbose_name='描述')
    
    # 元数据
    metadata_uri = models.URLField(verbose_name='元数据URI')
    image_uri = models.URLField(verbose_name='图片URI')
    attributes = models.JSONField(default=dict, verbose_name='属性')
    
    # 价格信息
    price = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True, verbose_name='价格')
    currency = models.CharField(max_length=10, default='ETH', verbose_name='货币')
    
    # 状态
    is_listed = models.BooleanField(default=False, verbose_name='是否上架')
    is_verified = models.BooleanField(default=False, verbose_name='是否已验证')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'NFT'
        verbose_name_plural = 'NFT'
        unique_together = ['network', 'contract_address', 'token_id']
        ordering = ['-created_at']


class DeFiProtocol(models.Model):
    """DeFi协议"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='协议名称')
    description = models.TextField(verbose_name='协议描述')
    
    # 协议信息
    protocol_type = models.CharField(max_length=50, verbose_name='协议类型', choices=[
        ('dex', '去中心化交易所'),
        ('lending', '借贷协议'),
        ('yield_farming', '收益农场'),
        ('staking', '质押协议'),
        ('insurance', '保险协议'),
    ])
    
    # 网络支持
    supported_networks = models.ManyToManyField(BlockchainNetwork, related_name='defi_protocols')
    
    # 合约信息
    contracts = models.JSONField(default=dict, verbose_name='合约信息')
    
    # 统计信息
    total_value_locked = models.DecimalField(max_digits=20, decimal_places=2, default=0, verbose_name='总锁定价值')
    apy = models.FloatField(null=True, blank=True, verbose_name='年化收益率')
    
    # 状态
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_verified = models.BooleanField(default=False, verbose_name='是否已验证')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = 'DeFi协议'
        verbose_name_plural = 'DeFi协议'
        ordering = ['-total_value_locked']


class BlockchainEvent(models.Model):
    """区块链事件"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    network = models.ForeignKey(BlockchainNetwork, on_delete=models.CASCADE, related_name='events')
    contract = models.ForeignKey(SmartContract, on_delete=models.CASCADE, related_name='events')
    
    # 事件信息
    event_name = models.CharField(max_length=100, verbose_name='事件名称')
    transaction_hash = models.CharField(max_length=66, verbose_name='交易哈希')
    block_number = models.BigIntegerField(verbose_name='区块号')
    log_index = models.IntegerField(verbose_name='日志索引')
    
    # 事件数据
    event_data = models.JSONField(verbose_name='事件数据')
    topics = models.JSONField(verbose_name='主题')
    
    # 时间戳
    timestamp = models.DateTimeField(verbose_name='事件时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '区块链事件'
        verbose_name_plural = '区块链事件'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['event_name', 'timestamp']),
            models.Index(fields=['contract', 'timestamp']),
        ]
