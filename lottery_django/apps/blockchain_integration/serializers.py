"""
区块链集成序列化器
"""
from rest_framework import serializers
from .models import (
    BlockchainNetwork, DigitalWallet, Token, NFT, DeFiProtocol,
    BlockchainTransaction, SmartContract, BlockchainEvent, BlockchainMetric, BlockchainLog
)


class BlockchainNetworkSerializer(serializers.ModelSerializer):
    """区块链网络序列化器"""
    
    class Meta:
        model = BlockchainNetwork
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_network_type(self, value):
        """验证网络类型"""
        valid_types = ['ethereum', 'polygon', 'bsc', 'arbitrum', 'optimism', 'avalanche']
        if value not in valid_types:
            raise serializers.ValidationError(f"网络类型必须是以下之一: {', '.join(valid_types)}")
        return value
    
    def validate_chain_id(self, value):
        """验证链ID"""
        if value <= 0:
            raise serializers.ValidationError("链ID必须大于0")
        return value


class DigitalWalletSerializer(serializers.ModelSerializer):
    """数字钱包序列化器"""
    user_username = serializers.CharField(source='user.username', read_only=True)
    network_name = serializers.CharField(source='network.name', read_only=True)
    
    class Meta:
        model = DigitalWallet
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'address', 'private_key')
    
    def validate_wallet_type(self, value):
        """验证钱包类型"""
        valid_types = ['ethereum', 'bitcoin', 'polygon', 'bsc']
        if value not in valid_types:
            raise serializers.ValidationError(f"钱包类型必须是以下之一: {', '.join(valid_types)}")
        return value


class TokenSerializer(serializers.ModelSerializer):
    """代币序列化器"""
    network_name = serializers.CharField(source='network.name', read_only=True)
    
    class Meta:
        model = Token
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_symbol(self, value):
        """验证代币符号"""
        if len(value) < 2 or len(value) > 10:
            raise serializers.ValidationError("代币符号长度必须在2-10个字符之间")
        return value.upper()
    
    def validate_decimals(self, value):
        """验证小数位数"""
        if not (0 <= value <= 18):
            raise serializers.ValidationError("小数位数必须在0-18之间")
        return value


class NFTSerializer(serializers.ModelSerializer):
    """NFT序列化器"""
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    network_name = serializers.CharField(source='network.name', read_only=True)
    
    class Meta:
        model = NFT
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'token_id')
    
    def validate_nft_type(self, value):
        """验证NFT类型"""
        valid_types = ['image', 'video', 'audio', 'document', 'game', 'art']
        if value not in valid_types:
            raise serializers.ValidationError(f"NFT类型必须是以下之一: {', '.join(valid_types)}")
        return value


class DeFiProtocolSerializer(serializers.ModelSerializer):
    """DeFi协议序列化器"""
    network_name = serializers.CharField(source='network.name', read_only=True)
    
    class Meta:
        model = DeFiProtocol
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_protocol_type(self, value):
        """验证协议类型"""
        valid_types = ['lending', 'borrowing', 'staking', 'yield_farming', 'swap', 'liquidity']
        if value not in valid_types:
            raise serializers.ValidationError(f"协议类型必须是以下之一: {', '.join(valid_types)}")
        return value


class BlockchainTransactionSerializer(serializers.ModelSerializer):
    """区块链交易序列化器"""
    from_wallet_address = serializers.CharField(source='from_wallet.address', read_only=True)
    network_name = serializers.CharField(source='network.name', read_only=True)
    
    class Meta:
        model = BlockchainTransaction
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'transaction_hash')
    
    def validate_amount(self, value):
        """验证交易金额"""
        if value < 0:
            raise serializers.ValidationError("交易金额不能为负数")
        return value
    
    def validate_transaction_type(self, value):
        """验证交易类型"""
        valid_types = ['transfer', 'contract_call', 'nft_transfer', 'token_transfer', 'defi_interaction']
        if value not in valid_types:
            raise serializers.ValidationError(f"交易类型必须是以下之一: {', '.join(valid_types)}")
        return value


class SmartContractSerializer(serializers.ModelSerializer):
    """智能合约序列化器"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    network_name = serializers.CharField(source='network.name', read_only=True)
    
    class Meta:
        model = SmartContract
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'contract_address', 'deployment_tx_hash')
    
    def validate_contract_type(self, value):
        """验证合约类型"""
        valid_types = ['erc20', 'erc721', 'erc1155', 'custom', 'defi', 'nft']
        if value not in valid_types:
            raise serializers.ValidationError(f"合约类型必须是以下之一: {', '.join(valid_types)}")
        return value


class BlockchainEventSerializer(serializers.ModelSerializer):
    """区块链事件序列化器"""
    network_name = serializers.CharField(source='network.name', read_only=True)
    
    class Meta:
        model = BlockchainEvent
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class BlockchainMetricSerializer(serializers.ModelSerializer):
    """区块链指标序列化器"""
    network_name = serializers.CharField(source='network.name', read_only=True)
    
    class Meta:
        model = BlockchainMetric
        fields = '__all__'
        read_only_fields = ('timestamp',)


class BlockchainLogSerializer(serializers.ModelSerializer):
    """区块链日志序列化器"""
    network_name = serializers.CharField(source='network.name', read_only=True)
    
    class Meta:
        model = BlockchainLog
        fields = '__all__'
        read_only_fields = ('created_at',)
    
    def validate_level(self, value):
        """验证日志级别"""
        valid_levels = ['debug', 'info', 'warning', 'error', 'critical']
        if value not in valid_levels:
            raise serializers.ValidationError(f"日志级别必须是以下之一: {', '.join(valid_levels)}")
        return value


# 创建和更新序列化器
class DigitalWalletCreateSerializer(serializers.ModelSerializer):
    """数字钱包创建序列化器"""
    
    class Meta:
        model = DigitalWallet
        fields = ['wallet_type', 'network', 'name', 'description']
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class SmartContractCreateSerializer(serializers.ModelSerializer):
    """智能合约创建序列化器"""
    
    class Meta:
        model = SmartContract
        fields = ['name', 'description', 'contract_type', 'network', 'source_code', 'bytecode', 'abi']
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class NFTCreateSerializer(serializers.ModelSerializer):
    """NFT创建序列化器"""
    
    class Meta:
        model = NFT
        fields = ['name', 'description', 'nft_type', 'network', 'metadata', 'image_url', 'animation_url']
    
    def create(self, validated_data):
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)


class BlockchainTransactionCreateSerializer(serializers.ModelSerializer):
    """区块链交易创建序列化器"""
    
    class Meta:
        model = BlockchainTransaction
        fields = ['from_wallet', 'to_address', 'amount', 'token_address', 'transaction_type', 'gas_limit', 'gas_price']
    
    def validate_from_wallet(self, value):
        """验证发送方钱包"""
        if value.user != self.context['request'].user:
            raise serializers.ValidationError("您没有权限使用此钱包")
        return value
    
    def create(self, validated_data):
        validated_data['network'] = validated_data['from_wallet'].network
        return super().create(validated_data)


# 统计序列化器
class BlockchainNetworkStatsSerializer(serializers.Serializer):
    """区块链网络统计序列化器"""
    network_id = serializers.UUIDField()
    network_name = serializers.CharField()
    total_wallets = serializers.IntegerField()
    total_transactions = serializers.IntegerField()
    total_volume = serializers.DecimalField(max_digits=20, decimal_places=8)
    average_gas_price = serializers.DecimalField(max_digits=10, decimal_places=2)


class DigitalWalletStatsSerializer(serializers.Serializer):
    """数字钱包统计序列化器"""
    wallet_id = serializers.UUIDField()
    wallet_address = serializers.CharField()
    total_transactions = serializers.IntegerField()
    total_volume = serializers.DecimalField(max_digits=20, decimal_places=8)
    balance = serializers.DecimalField(max_digits=20, decimal_places=8)
    last_activity = serializers.DateTimeField()


class TokenStatsSerializer(serializers.Serializer):
    """代币统计序列化器"""
    token_id = serializers.UUIDField()
    token_name = serializers.CharField()
    token_symbol = serializers.CharField()
    total_supply = serializers.DecimalField(max_digits=20, decimal_places=8)
    market_cap = serializers.DecimalField(max_digits=20, decimal_places=8)
    price = serializers.DecimalField(max_digits=20, decimal_places=8)
    volume_24h = serializers.DecimalField(max_digits=20, decimal_places=8)
