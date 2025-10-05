"""
区块链集成测试用例
"""
import uuid
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    BlockchainNetwork, DigitalWallet, Token, NFT, DeFiProtocol,
    BlockchainTransaction, SmartContract, BlockchainEvent, BlockchainMetric, BlockchainLog
)

User = get_user_model()


class BlockchainIntegrationTestCase(TestCase):
    """区块链集成基础测试"""
    
    def setUp(self):
        """设置测试数据"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client = Client()
        
        # 创建区块链网络
        self.network = BlockchainNetwork.objects.create(
            name='Test Network',
            description='Test blockchain network',
            network_type='ethereum',
            chain_id=1,
            rpc_url='https://mainnet.infura.io/v3/test',
            status='active'
        )
        
        # 创建数字钱包
        self.wallet = DigitalWallet.objects.create(
            name='Test Wallet',
            description='Test digital wallet',
            user=self.user,
            wallet_type='ethereum',
            network=self.network,
            address='0x1234567890123456789012345678901234567890',
            private_key='test_private_key',
            status='active'
        )
        
        # 创建代币
        self.token = Token.objects.create(
            name='Test Token',
            symbol='TT',
            description='Test token',
            network=self.network,
            contract_address='0xabcdef1234567890abcdef1234567890abcdef12',
            total_supply=1000000,
            decimals=18,
            price=1.0
        )
        
        # 创建NFT
        self.nft = NFT.objects.create(
            name='Test NFT',
            description='Test NFT',
            owner=self.user,
            nft_type='art',
            network=self.network,
            token_id=1,
            contract_address='0xabcdef1234567890abcdef1234567890abcdef12',
            metadata={'image': 'test_image.png'}
        )
        
        # 创建DeFi协议
        self.defi_protocol = DeFiProtocol.objects.create(
            name='Test DeFi Protocol',
            description='Test DeFi protocol',
            protocol_type='lending',
            network=self.network,
            contract_address='0xabcdef1234567890abcdef1234567890abcdef12',
            status='active'
        )
        
        # 创建智能合约
        self.smart_contract = SmartContract.objects.create(
            name='Test Smart Contract',
            description='Test smart contract',
            created_by=self.user,
            contract_type='erc20',
            network=self.network,
            contract_address='0xabcdef1234567890abcdef1234567890abcdef12',
            source_code='contract TestContract {}',
            bytecode='0xabcdef',
            abi='[{"type":"function","name":"test"}]',
            status='deployed'
        )
    
    def test_blockchain_network_creation(self):
        """测试区块链网络创建"""
        self.assertEqual(self.network.name, 'Test Network')
        self.assertEqual(self.network.network_type, 'ethereum')
        self.assertEqual(self.network.chain_id, 1)
        self.assertEqual(self.network.status, 'active')
        self.assertTrue(self.network.is_active)
    
    def test_digital_wallet_creation(self):
        """测试数字钱包创建"""
        self.assertEqual(self.wallet.name, 'Test Wallet')
        self.assertEqual(self.wallet.wallet_type, 'ethereum')
        self.assertEqual(self.wallet.user, self.user)
        self.assertEqual(self.wallet.network, self.network)
        self.assertEqual(self.wallet.status, 'active')
    
    def test_token_creation(self):
        """测试代币创建"""
        self.assertEqual(self.token.name, 'Test Token')
        self.assertEqual(self.token.symbol, 'TT')
        self.assertEqual(self.token.network, self.network)
        self.assertEqual(self.token.total_supply, 1000000)
        self.assertEqual(self.token.decimals, 18)
        self.assertEqual(self.token.price, 1.0)
    
    def test_nft_creation(self):
        """测试NFT创建"""
        self.assertEqual(self.nft.name, 'Test NFT')
        self.assertEqual(self.nft.nft_type, 'art')
        self.assertEqual(self.nft.owner, self.user)
        self.assertEqual(self.nft.network, self.network)
        self.assertEqual(self.nft.token_id, 1)
    
    def test_defi_protocol_creation(self):
        """测试DeFi协议创建"""
        self.assertEqual(self.defi_protocol.name, 'Test DeFi Protocol')
        self.assertEqual(self.defi_protocol.protocol_type, 'lending')
        self.assertEqual(self.defi_protocol.network, self.network)
        self.assertEqual(self.defi_protocol.status, 'active')
    
    def test_smart_contract_creation(self):
        """测试智能合约创建"""
        self.assertEqual(self.smart_contract.name, 'Test Smart Contract')
        self.assertEqual(self.smart_contract.contract_type, 'erc20')
        self.assertEqual(self.smart_contract.created_by, self.user)
        self.assertEqual(self.smart_contract.network, self.network)
        self.assertEqual(self.smart_contract.status, 'deployed')
    
    def test_blockchain_transaction_creation(self):
        """测试区块链交易创建"""
        transaction = BlockchainTransaction.objects.create(
            from_wallet=self.wallet,
            to_address='0x9876543210987654321098765432109876543210',
            amount=100.0,
            token_address=self.token.contract_address,
            transaction_type='transfer',
            gas_limit=21000,
            gas_price=20,
            status='pending'
        )
        
        self.assertEqual(transaction.from_wallet, self.wallet)
        self.assertEqual(transaction.amount, 100.0)
        self.assertEqual(transaction.transaction_type, 'transfer')
        self.assertEqual(transaction.status, 'pending')
    
    def test_blockchain_event_creation(self):
        """测试区块链事件创建"""
        event = BlockchainEvent.objects.create(
            event_name='Transfer',
            network=self.network,
            contract_address=self.smart_contract.contract_address,
            block_number=12345,
            transaction_hash='0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890',
            log_index=0,
            data={'from': '0x123', 'to': '0x456', 'value': 100}
        )
        
        self.assertEqual(event.event_name, 'Transfer')
        self.assertEqual(event.network, self.network)
        self.assertEqual(event.block_number, 12345)
    
    def test_blockchain_metric_creation(self):
        """测试区块链指标创建"""
        metric = BlockchainMetric.objects.create(
            network=self.network,
            metric_name='gas_price',
            value=20.5
        )
        
        self.assertEqual(metric.network, self.network)
        self.assertEqual(metric.metric_name, 'gas_price')
        self.assertEqual(metric.value, 20.5)
    
    def test_blockchain_log_creation(self):
        """测试区块链日志创建"""
        log = BlockchainLog.objects.create(
            network=self.network,
            level='info',
            message='Test blockchain log',
            details={'operation': 'transaction'}
        )
        
        self.assertEqual(log.network, self.network)
        self.assertEqual(log.level, 'info')
        self.assertEqual(log.message, 'Test blockchain log')


class BlockchainIntegrationAPITestCase(APITestCase):
    """区块链集成API测试"""
    
    def setUp(self):
        """设置测试数据"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # 获取JWT token
        refresh = RefreshToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        # 创建测试数据
        self.network = BlockchainNetwork.objects.create(
            name='Test Network',
            network_type='ethereum',
            chain_id=1,
            status='active'
        )
        
        self.wallet = DigitalWallet.objects.create(
            name='Test Wallet',
            user=self.user,
            wallet_type='ethereum',
            network=self.network,
            address='0x1234567890123456789012345678901234567890',
            status='active'
        )
        
        self.token = Token.objects.create(
            name='Test Token',
            symbol='TT',
            network=self.network,
            contract_address='0xabcdef1234567890abcdef1234567890abcdef12',
            total_supply=1000000,
            decimals=18
        )
        
        self.smart_contract = SmartContract.objects.create(
            name='Test Smart Contract',
            created_by=self.user,
            contract_type='erc20',
            network=self.network,
            contract_address='0xabcdef1234567890abcdef1234567890abcdef12',
            status='deployed'
        )
    
    def test_blockchain_network_list_api(self):
        """测试区块链网络列表API"""
        url = reverse('blockchain_integration:blockchain_network_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_blockchain_network_create_api(self):
        """测试区块链网络创建API"""
        url = reverse('blockchain_integration:blockchain_network_create')
        data = {
            'name': 'New Network',
            'description': 'New blockchain network',
            'network_type': 'polygon',
            'chain_id': 137,
            'rpc_url': 'https://polygon-rpc.com',
            'status': 'active'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(BlockchainNetwork.objects.count(), 2)
    
    def test_digital_wallet_list_api(self):
        """测试数字钱包列表API"""
        url = reverse('blockchain_integration:digital_wallet_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_digital_wallet_create_api(self):
        """测试数字钱包创建API"""
        url = reverse('blockchain_integration:digital_wallet_create')
        data = {
            'name': 'New Wallet',
            'description': 'New digital wallet',
            'wallet_type': 'ethereum',
            'network': self.network.id,
            'address': '0x9876543210987654321098765432109876543210',
            'status': 'active'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(DigitalWallet.objects.count(), 2)
    
    def test_token_list_api(self):
        """测试代币列表API"""
        url = reverse('blockchain_integration:token_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_token_create_api(self):
        """测试代币创建API"""
        url = reverse('blockchain_integration:token_create')
        data = {
            'name': 'New Token',
            'symbol': 'NT',
            'description': 'New token',
            'network': self.network.id,
            'contract_address': '0x9876543210987654321098765432109876543210',
            'total_supply': 2000000,
            'decimals': 18,
            'price': 2.0
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Token.objects.count(), 2)
    
    def test_nft_list_api(self):
        """测试NFT列表API"""
        url = reverse('blockchain_integration:nft_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_nft_create_api(self):
        """测试NFT创建API"""
        url = reverse('blockchain_integration:nft_create')
        data = {
            'name': 'New NFT',
            'description': 'New NFT',
            'nft_type': 'art',
            'network': self.network.id,
            'token_id': 2,
            'contract_address': '0x9876543210987654321098765432109876543210',
            'metadata': {'image': 'new_image.png'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(NFT.objects.count(), 1)
    
    def test_defi_protocol_list_api(self):
        """测试DeFi协议列表API"""
        url = reverse('blockchain_integration:defi_protocol_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_defi_protocol_create_api(self):
        """测试DeFi协议创建API"""
        url = reverse('blockchain_integration:defi_protocol_create')
        data = {
            'name': 'New DeFi Protocol',
            'description': 'New DeFi protocol',
            'protocol_type': 'dex',
            'network': self.network.id,
            'contract_address': '0x9876543210987654321098765432109876543210',
            'status': 'active'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(DeFiProtocol.objects.count(), 1)
    
    def test_blockchain_transaction_list_api(self):
        """测试区块链交易列表API"""
        url = reverse('blockchain_integration:blockchain_transaction_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_blockchain_transaction_create_api(self):
        """测试区块链交易创建API"""
        url = reverse('blockchain_integration:blockchain_transaction_create')
        data = {
            'from_wallet': self.wallet.id,
            'to_address': '0x9876543210987654321098765432109876543210',
            'amount': 100.0,
            'token_address': self.token.contract_address,
            'transaction_type': 'transfer',
            'gas_limit': 21000,
            'gas_price': 20
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(BlockchainTransaction.objects.count(), 1)
    
    def test_smart_contract_list_api(self):
        """测试智能合约列表API"""
        url = reverse('blockchain_integration:smart_contract_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_smart_contract_create_api(self):
        """测试智能合约创建API"""
        url = reverse('blockchain_integration:smart_contract_create')
        data = {
            'name': 'New Smart Contract',
            'description': 'New smart contract',
            'contract_type': 'erc721',
            'network': self.network.id,
            'contract_address': '0x9876543210987654321098765432109876543210',
            'source_code': 'contract NewContract {}',
            'bytecode': '0x987654',
            'abi': '[{"type":"function","name":"newFunction"}]',
            'status': 'deployed'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(SmartContract.objects.count(), 2)
    
    def test_blockchain_transaction_send_api(self):
        """测试区块链交易发送API"""
        url = reverse('blockchain_integration:blockchain_transaction_send')
        data = {
            'from_wallet': self.wallet.id,
            'to_address': '0x9876543210987654321098765432109876543210',
            'amount': 100.0,
            'token_address': self.token.contract_address,
            'gas_limit': 21000,
            'gas_price': 20
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('transaction_hash', response.data)
    
    def test_blockchain_transaction_status_api(self):
        """测试区块链交易状态API"""
        transaction = BlockchainTransaction.objects.create(
            from_wallet=self.wallet,
            to_address='0x9876543210987654321098765432109876543210',
            amount=100.0,
            transaction_hash='0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890',
            status='pending'
        )
        
        url = reverse('blockchain_integration:blockchain_transaction_status', kwargs={'transaction_id': transaction.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_digital_wallet_balance_api(self):
        """测试数字钱包余额API"""
        url = reverse('blockchain_integration:digital_wallet_balance', kwargs={'wallet_id': self.wallet.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('balance', response.data)
    
    def test_token_balance_api(self):
        """测试代币余额API"""
        url = reverse('blockchain_integration:token_balance', kwargs={'wallet_id': self.wallet.id, 'token_id': self.token.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('balance', response.data)
    
    def test_nft_balance_api(self):
        """测试NFT余额API"""
        url = reverse('blockchain_integration:nft_balance', kwargs={'wallet_id': self.wallet.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('nfts', response.data)
    
    def test_smart_contract_deploy_api(self):
        """测试智能合约部署API"""
        url = reverse('blockchain_integration:smart_contract_deploy')
        data = {
            'name': 'New Contract',
            'description': 'New smart contract',
            'contract_type': 'erc20',
            'network': self.network.id,
            'source_code': 'contract NewContract {}',
            'bytecode': '0x987654',
            'abi': '[{"type":"function","name":"newFunction"}]'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('contract_address', response.data)
    
    def test_smart_contract_call_api(self):
        """测试智能合约调用API"""
        url = reverse('blockchain_integration:smart_contract_call', kwargs={'contract_id': self.smart_contract.id})
        data = {
            'function_name': 'transfer',
            'parameters': ['0x9876543210987654321098765432109876543210', 100],
            'gas_limit': 100000,
            'gas_price': 20
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('result', response.data)
    
    def test_blockchain_network_status_api(self):
        """测试区块链网络状态API"""
        url = reverse('blockchain_integration:blockchain_network_status', kwargs={'network_id': self.network.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_blockchain_network_metrics_api(self):
        """测试区块链网络指标API"""
        url = reverse('blockchain_integration:blockchain_network_metrics', kwargs={'network_id': self.network.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('metrics', response.data)
    
    def test_digital_wallet_transactions_api(self):
        """测试数字钱包交易API"""
        url = reverse('blockchain_integration:digital_wallet_transactions', kwargs={'wallet_id': self.wallet.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('transactions', response.data)
    
    def test_token_transactions_api(self):
        """测试代币交易API"""
        url = reverse('blockchain_integration:token_transactions', kwargs={'token_id': self.token.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('transactions', response.data)
    
    def test_nft_transactions_api(self):
        """测试NFT交易API"""
        nft = NFT.objects.create(
            name='Test NFT',
            owner=self.user,
            nft_type='art',
            network=self.network,
            token_id=1,
            contract_address='0xabcdef1234567890abcdef1234567890abcdef12'
        )
        
        url = reverse('blockchain_integration:nft_transactions', kwargs={'nft_id': nft.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('transactions', response.data)
    
    def test_smart_contract_events_api(self):
        """测试智能合约事件API"""
        url = reverse('blockchain_integration:smart_contract_events', kwargs={'contract_id': self.smart_contract.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('events', response.data)
    
    def test_blockchain_network_health_api(self):
        """测试区块链网络健康检查API"""
        url = reverse('blockchain_integration:blockchain_network_health', kwargs={'network_id': self.network.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_digital_wallet_health_api(self):
        """测试数字钱包健康检查API"""
        url = reverse('blockchain_integration:digital_wallet_health', kwargs={'wallet_id': self.wallet.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_smart_contract_health_api(self):
        """测试智能合约健康检查API"""
        url = reverse('blockchain_integration:smart_contract_health', kwargs={'contract_id': self.smart_contract.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('health', response.data)
    
    def test_blockchain_network_monitoring_api(self):
        """测试区块链网络监控API"""
        url = reverse('blockchain_integration:blockchain_network_monitoring', kwargs={'network_id': self.network.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_digital_wallet_monitoring_api(self):
        """测试数字钱包监控API"""
        url = reverse('blockchain_integration:digital_wallet_monitoring', kwargs={'wallet_id': self.wallet.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_smart_contract_monitoring_api(self):
        """测试智能合约监控API"""
        url = reverse('blockchain_integration:smart_contract_monitoring', kwargs={'contract_id': self.smart_contract.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('monitoring', response.data)
    
    def test_blockchain_network_analytics_api(self):
        """测试区块链网络分析API"""
        url = reverse('blockchain_integration:blockchain_network_analytics', kwargs={'network_id': self.network.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_digital_wallet_analytics_api(self):
        """测试数字钱包分析API"""
        url = reverse('blockchain_integration:digital_wallet_analytics', kwargs={'wallet_id': self.wallet.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_smart_contract_analytics_api(self):
        """测试智能合约分析API"""
        url = reverse('blockchain_integration:smart_contract_analytics', kwargs={'contract_id': self.smart_contract.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('analytics', response.data)
    
    def test_blockchain_network_optimization_api(self):
        """测试区块链网络优化API"""
        url = reverse('blockchain_integration:blockchain_network_optimization', kwargs={'network_id': self.network.id})
        data = {
            'optimization_type': 'gas',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_digital_wallet_optimization_api(self):
        """测试数字钱包优化API"""
        url = reverse('blockchain_integration:digital_wallet_optimization', kwargs={'wallet_id': self.wallet.id})
        data = {
            'optimization_type': 'security',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_smart_contract_optimization_api(self):
        """测试智能合约优化API"""
        url = reverse('blockchain_integration:smart_contract_optimization', kwargs={'contract_id': self.smart_contract.id})
        data = {
            'optimization_type': 'performance',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('optimization', response.data)
    
    def test_blockchain_network_troubleshooting_api(self):
        """测试区块链网络故障排除API"""
        url = reverse('blockchain_integration:blockchain_network_troubleshooting', kwargs={'network_id': self.network.id})
        data = {
            'issue_type': 'connection',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_digital_wallet_troubleshooting_api(self):
        """测试数字钱包故障排除API"""
        url = reverse('blockchain_integration:digital_wallet_troubleshooting', kwargs={'wallet_id': self.wallet.id})
        data = {
            'issue_type': 'balance',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_smart_contract_troubleshooting_api(self):
        """测试智能合约故障排除API"""
        url = reverse('blockchain_integration:smart_contract_troubleshooting', kwargs={'contract_id': self.smart_contract.id})
        data = {
            'issue_type': 'execution',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('troubleshooting', response.data)
    
    def test_blockchain_network_maintenance_api(self):
        """测试区块链网络维护API"""
        url = reverse('blockchain_integration:blockchain_network_maintenance', kwargs={'network_id': self.network.id})
        data = {
            'maintenance_type': 'routine',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_digital_wallet_maintenance_api(self):
        """测试数字钱包维护API"""
        url = reverse('blockchain_integration:digital_wallet_maintenance', kwargs={'wallet_id': self.wallet.id})
        data = {
            'maintenance_type': 'security',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_smart_contract_maintenance_api(self):
        """测试智能合约维护API"""
        url = reverse('blockchain_integration:smart_contract_maintenance', kwargs={'contract_id': self.smart_contract.id})
        data = {
            'maintenance_type': 'upgrade',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('maintenance', response.data)
    
    def test_blockchain_network_backup_api(self):
        """测试区块链网络备份API"""
        url = reverse('blockchain_integration:blockchain_network_backup', kwargs={'network_id': self.network.id})
        data = {
            'backup_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_digital_wallet_backup_api(self):
        """测试数字钱包备份API"""
        url = reverse('blockchain_integration:digital_wallet_backup', kwargs={'wallet_id': self.wallet.id})
        data = {
            'backup_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_smart_contract_backup_api(self):
        """测试智能合约备份API"""
        url = reverse('blockchain_integration:smart_contract_backup', kwargs={'contract_id': self.smart_contract.id})
        data = {
            'backup_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('backup', response.data)
    
    def test_blockchain_network_restore_api(self):
        """测试区块链网络恢复API"""
        url = reverse('blockchain_integration:blockchain_network_restore', kwargs={'network_id': self.network.id})
        data = {
            'restore_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_digital_wallet_restore_api(self):
        """测试数字钱包恢复API"""
        url = reverse('blockchain_integration:digital_wallet_restore', kwargs={'wallet_id': self.wallet.id})
        data = {
            'restore_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_smart_contract_restore_api(self):
        """测试智能合约恢复API"""
        url = reverse('blockchain_integration:smart_contract_restore', kwargs={'contract_id': self.smart_contract.id})
        data = {
            'restore_type': 'full',
            'parameters': {'param1': 'value1'}
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('restore', response.data)
    
    def test_blockchain_network_update_api(self):
        """测试区块链网络更新API"""
        url = reverse('blockchain_integration:blockchain_network_update', kwargs={'network_id': self.network.id})
        data = {
            'name': 'Updated Network',
            'description': 'Updated blockchain network',
            'rpc_url': 'https://updated-rpc.com'
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Network')
    
    def test_digital_wallet_update_api(self):
        """测试数字钱包更新API"""
        url = reverse('blockchain_integration:digital_wallet_update', kwargs={'wallet_id': self.wallet.id})
        data = {
            'name': 'Updated Wallet',
            'description': 'Updated digital wallet'
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Wallet')
    
    def test_token_update_api(self):
        """测试代币更新API"""
        url = reverse('blockchain_integration:token_update', kwargs={'token_id': self.token.id})
        data = {
            'name': 'Updated Token',
            'symbol': 'UT',
            'description': 'Updated token',
            'price': 2.0
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Token')
    
    def test_smart_contract_update_api(self):
        """测试智能合约更新API"""
        url = reverse('blockchain_integration:smart_contract_update', kwargs={'contract_id': self.smart_contract.id})
        data = {
            'name': 'Updated Smart Contract',
            'description': 'Updated smart contract',
            'source_code': 'contract UpdatedContract {}'
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Smart Contract')
    
    def test_blockchain_network_delete_api(self):
        """测试区块链网络删除API"""
        url = reverse('blockchain_integration:blockchain_network_delete', kwargs={'network_id': self.network.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(BlockchainNetwork.objects.count(), 0)
    
    def test_digital_wallet_delete_api(self):
        """测试数字钱包删除API"""
        url = reverse('blockchain_integration:digital_wallet_delete', kwargs={'wallet_id': self.wallet.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(DigitalWallet.objects.count(), 0)
    
    def test_token_delete_api(self):
        """测试代币删除API"""
        url = reverse('blockchain_integration:token_delete', kwargs={'token_id': self.token.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Token.objects.count(), 0)
    
    def test_smart_contract_delete_api(self):
        """测试智能合约删除API"""
        url = reverse('blockchain_integration:smart_contract_delete', kwargs={'contract_id': self.smart_contract.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(SmartContract.objects.count(), 0)
