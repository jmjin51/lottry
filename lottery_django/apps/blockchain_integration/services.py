"""
区块链集成服务层
提供区块链相关的业务逻辑
"""
import logging
import uuid
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import json

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model

from web3 import Web3
from eth_account import Account
from eth_utils import to_checksum_address, is_address
from eth_abi import encode, decode
from eth_typing import HexStr
from hexbytes import HexBytes

from .models import (
    BlockchainNetwork, DigitalWallet, Token, NFT, DeFiProtocol,
    BlockchainTransaction, SmartContract, BlockchainEvent, BlockchainMetric, BlockchainLog
)

User = get_user_model()
logger = logging.getLogger(__name__)


class BlockchainService:
    """区块链服务"""
    
    def __init__(self):
        self.web3_instances = {}
        self._initialize_networks()
    
    def _initialize_networks(self):
        """初始化区块链网络连接"""
        try:
            networks = BlockchainNetwork.objects.filter(is_active=True)
            for network in networks:
                if network.network_type == 'ethereum':
                    self.web3_instances[network.id] = Web3(Web3.HTTPProvider(network.rpc_url))
                elif network.network_type == 'polygon':
                    self.web3_instances[network.id] = Web3(Web3.HTTPProvider(network.rpc_url))
                elif network.network_type == 'bsc':
                    self.web3_instances[network.id] = Web3(Web3.HTTPProvider(network.rpc_url))
        except Exception as e:
            logger.error(f"初始化区块链网络失败: {e}")
    
    def create_digital_wallet(self, user: User, wallet_data: Dict[str, Any]) -> DigitalWallet:
        """创建数字钱包"""
        try:
            with transaction.atomic():
                # 生成新的以太坊账户
                account = Account.create()
                
                wallet = DigitalWallet.objects.create(
                    user=user,
                    address=account.address,
                    private_key=account.key.hex(),  # 注意：实际应用中应该加密存储
                    wallet_type=wallet_data.get('wallet_type', 'ethereum'),
                    network_id=wallet_data.get('network_id'),
                    **wallet_data
                )
                
                # 记录日志
                self._log_wallet_event(wallet, 'created', f"钱包 {wallet.address} 创建成功")
                
                return wallet
        except Exception as e:
            logger.error(f"创建数字钱包失败: {e}")
            raise ValidationError(f"创建数字钱包失败: {e}")
    
    def get_wallet_balance(self, wallet: DigitalWallet, token_address: Optional[str] = None) -> Dict[str, Any]:
        """获取钱包余额"""
        try:
            network = wallet.network
            web3 = self.web3_instances.get(network.id)
            
            if not web3:
                raise ValidationError(f"网络 {network.name} 未连接")
            
            if token_address:
                # 获取代币余额
                balance = self._get_token_balance(wallet.address, token_address, web3)
                return {
                    'wallet_address': wallet.address,
                    'token_address': token_address,
                    'balance': str(balance),
                    'network': network.name
                }
            else:
                # 获取ETH余额
                balance_wei = web3.eth.get_balance(wallet.address)
                balance_eth = web3.from_wei(balance_wei, 'ether')
                
                return {
                    'wallet_address': wallet.address,
                    'balance': str(balance_eth),
                    'balance_wei': str(balance_wei),
                    'network': network.name
                }
                
        except Exception as e:
            logger.error(f"获取钱包余额失败: {e}")
            raise ValidationError(f"获取钱包余额失败: {e}")
    
    def send_transaction(self, from_wallet: DigitalWallet, to_address: str, 
                        amount: Decimal, token_address: Optional[str] = None) -> BlockchainTransaction:
        """发送交易"""
        try:
            with transaction.atomic():
                network = from_wallet.network
                web3 = self.web3_instances.get(network.id)
                
                if not web3:
                    raise ValidationError(f"网络 {network.name} 未连接")
                
                if token_address:
                    # 发送代币交易
                    tx_hash = self._send_token_transaction(
                        from_wallet, to_address, amount, token_address, web3
                    )
                else:
                    # 发送ETH交易
                    tx_hash = self._send_eth_transaction(
                        from_wallet, to_address, amount, web3
                    )
                
                # 创建交易记录
                transaction = BlockchainTransaction.objects.create(
                    from_wallet=from_wallet,
                    to_address=to_address,
                    amount=amount,
                    token_address=token_address,
                    transaction_hash=tx_hash,
                    status='pending',
                    network=network
                )
                
                # 记录日志
                self._log_transaction_event(transaction, 'sent', f"交易 {tx_hash} 发送成功")
                
                return transaction
                
        except Exception as e:
            logger.error(f"发送交易失败: {e}")
            raise ValidationError(f"发送交易失败: {e}")
    
    def _send_eth_transaction(self, from_wallet: DigitalWallet, to_address: str, 
                             amount: Decimal, web3: Web3) -> str:
        """发送ETH交易"""
        try:
            # 构建交易
            nonce = web3.eth.get_transaction_count(from_wallet.address)
            gas_price = web3.eth.gas_price
            gas_limit = 21000  # ETH转账的标准gas限制
            
            transaction = {
                'to': to_address,
                'value': web3.to_wei(amount, 'ether'),
                'gas': gas_limit,
                'gasPrice': gas_price,
                'nonce': nonce,
                'chainId': web3.eth.chain_id
            }
            
            # 签名交易
            signed_txn = web3.eth.account.sign_transaction(transaction, from_wallet.private_key)
            
            # 发送交易
            tx_hash = web3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            return tx_hash.hex()
            
        except Exception as e:
            logger.error(f"发送ETH交易失败: {e}")
            raise ValidationError(f"发送ETH交易失败: {e}")
    
    def _send_token_transaction(self, from_wallet: DigitalWallet, to_address: str, 
                               amount: Decimal, token_address: str, web3: Web3) -> str:
        """发送代币交易"""
        try:
            # ERC-20代币转账函数签名
            transfer_function = web3.keccak(text="transfer(address,uint256)")[:4]
            
            # 编码参数
            to_address_encoded = to_address[2:].zfill(64)  # 移除0x前缀并填充到64位
            amount_encoded = hex(int(amount * 10**18))[2:].zfill(64)  # 假设18位小数
            
            # 构建交易数据
            data = transfer_function.hex() + to_address_encoded + amount_encoded
            
            # 构建交易
            nonce = web3.eth.get_transaction_count(from_wallet.address)
            gas_price = web3.eth.gas_price
            gas_limit = 100000  # 代币转账的gas限制
            
            transaction = {
                'to': token_address,
                'value': 0,
                'data': data,
                'gas': gas_limit,
                'gasPrice': gas_price,
                'nonce': nonce,
                'chainId': web3.eth.chain_id
            }
            
            # 签名交易
            signed_txn = web3.eth.account.sign_transaction(transaction, from_wallet.private_key)
            
            # 发送交易
            tx_hash = web3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            return tx_hash.hex()
            
        except Exception as e:
            logger.error(f"发送代币交易失败: {e}")
            raise ValidationError(f"发送代币交易失败: {e}")
    
    def _get_token_balance(self, wallet_address: str, token_address: str, web3: Web3) -> Decimal:
        """获取代币余额"""
        try:
            # ERC-20 balanceOf函数签名
            balance_function = web3.keccak(text="balanceOf(address)")[:4]
            
            # 编码参数
            wallet_address_encoded = wallet_address[2:].zfill(64)
            
            # 构建调用数据
            data = balance_function.hex() + wallet_address_encoded
            
            # 调用合约
            result = web3.eth.call({
                'to': token_address,
                'data': data
            })
            
            # 解码结果
            balance = int(result.hex(), 16)
            
            return Decimal(balance) / Decimal(10**18)  # 假设18位小数
            
        except Exception as e:
            logger.error(f"获取代币余额失败: {e}")
            return Decimal(0)
    
    def create_smart_contract(self, user: User, contract_data: Dict[str, Any]) -> SmartContract:
        """创建智能合约"""
        try:
            with transaction.atomic():
                contract = SmartContract.objects.create(
                    created_by=user,
                    **contract_data
                )
                
                # 记录日志
                self._log_contract_event(contract, 'created', f"智能合约 {contract.name} 创建成功")
                
                return contract
        except Exception as e:
            logger.error(f"创建智能合约失败: {e}")
            raise ValidationError(f"创建智能合约失败: {e}")
    
    def deploy_smart_contract(self, contract: SmartContract, wallet: DigitalWallet) -> str:
        """部署智能合约"""
        try:
            network = wallet.network
            web3 = self.web3_instances.get(network.id)
            
            if not web3:
                raise ValidationError(f"网络 {network.name} 未连接")
            
            # 编译合约（这里需要实际的编译器）
            # 这里简化处理，实际应用中需要集成Solidity编译器
            
            # 构建部署交易
            nonce = web3.eth.get_transaction_count(wallet.address)
            gas_price = web3.eth.gas_price
            gas_limit = 2000000  # 部署合约的gas限制
            
            transaction = {
                'from': wallet.address,
                'gas': gas_limit,
                'gasPrice': gas_price,
                'nonce': nonce,
                'chainId': web3.eth.chain_id,
                'data': contract.bytecode  # 合约字节码
            }
            
            # 签名交易
            signed_txn = web3.eth.account.sign_transaction(transaction, wallet.private_key)
            
            # 发送交易
            tx_hash = web3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # 等待交易确认
            receipt = web3.eth.wait_for_transaction_receipt(tx_hash)
            
            # 更新合约地址
            contract.contract_address = receipt.contractAddress
            contract.deployment_tx_hash = tx_hash.hex()
            contract.status = 'deployed'
            contract.save()
            
            # 记录日志
            self._log_contract_event(contract, 'deployed', f"智能合约 {contract.name} 部署成功")
            
            return receipt.contractAddress
            
        except Exception as e:
            logger.error(f"部署智能合约失败: {e}")
            raise ValidationError(f"部署智能合约失败: {e}")
    
    def call_smart_contract(self, contract: SmartContract, function_name: str, 
                           parameters: List[Any], wallet: DigitalWallet) -> Any:
        """调用智能合约函数"""
        try:
            network = wallet.network
            web3 = self.web3_instances.get(network.id)
            
            if not web3:
                raise ValidationError(f"网络 {network.name} 未连接")
            
            # 构建函数调用
            function_signature = web3.keccak(text=f"{function_name}({','.join(['uint256'] * len(parameters))})")[:4]
            
            # 编码参数
            encoded_params = b''
            for param in parameters:
                encoded_params += param.to_bytes(32, byteorder='big')
            
            # 构建调用数据
            data = function_signature + encoded_params
            
            # 调用合约
            result = web3.eth.call({
                'to': contract.contract_address,
                'data': data
            })
            
            return result.hex()
            
        except Exception as e:
            logger.error(f"调用智能合约失败: {e}")
            raise ValidationError(f"调用智能合约失败: {e}")
    
    def create_nft(self, user: User, nft_data: Dict[str, Any]) -> NFT:
        """创建NFT"""
        try:
            with transaction.atomic():
                nft = NFT.objects.create(
                    owner=user,
                    **nft_data
                )
                
                # 记录日志
                self._log_nft_event(nft, 'created', f"NFT {nft.name} 创建成功")
                
                return nft
        except Exception as e:
            logger.error(f"创建NFT失败: {e}")
            raise ValidationError(f"创建NFT失败: {e}")
    
    def transfer_nft(self, nft: NFT, from_user: User, to_user: User) -> BlockchainTransaction:
        """转移NFT"""
        try:
            with transaction.atomic():
                # 创建转移交易
                transaction = BlockchainTransaction.objects.create(
                    from_wallet=nft.owner.wallets.first(),
                    to_address=to_user.wallets.first().address,
                    amount=Decimal('0'),  # NFT转移不需要金额
                    nft=nft,
                    transaction_type='nft_transfer',
                    status='pending'
                )
                
                # 更新NFT所有者
                nft.owner = to_user
                nft.save()
                
                # 记录日志
                self._log_nft_event(nft, 'transferred', f"NFT {nft.name} 转移成功")
                
                return transaction
                
        except Exception as e:
            logger.error(f"转移NFT失败: {e}")
            raise ValidationError(f"转移NFT失败: {e}")
    
    def get_transaction_status(self, transaction: BlockchainTransaction) -> Dict[str, Any]:
        """获取交易状态"""
        try:
            network = transaction.network
            web3 = self.web3_instances.get(network.id)
            
            if not web3:
                raise ValidationError(f"网络 {network.name} 未连接")
            
            # 获取交易收据
            try:
                receipt = web3.eth.get_transaction_receipt(transaction.transaction_hash)
                
                # 更新交易状态
                if receipt.status == 1:
                    transaction.status = 'confirmed'
                else:
                    transaction.status = 'failed'
                
                transaction.confirmation_count = receipt.blockNumber
                transaction.save()
                
                return {
                    'transaction_hash': transaction.transaction_hash,
                    'status': transaction.status,
                    'block_number': receipt.blockNumber,
                    'gas_used': receipt.gasUsed,
                    'gas_price': receipt.effectiveGasPrice
                }
                
            except Exception:
                # 交易还未确认
                return {
                    'transaction_hash': transaction.transaction_hash,
                    'status': 'pending',
                    'message': '交易等待确认中'
                }
                
        except Exception as e:
            logger.error(f"获取交易状态失败: {e}")
            return {'error': str(e)}
    
    def _log_wallet_event(self, wallet: DigitalWallet, event: str, message: str) -> None:
        """记录钱包事件日志"""
        try:
            BlockchainLog.objects.create(
                network=wallet.network,
                level='info',
                message=message,
                source='blockchain_service',
                component='wallet'
            )
        except Exception as e:
            logger.error(f"记录钱包事件日志失败: {e}")
    
    def _log_transaction_event(self, transaction: BlockchainTransaction, event: str, message: str) -> None:
        """记录交易事件日志"""
        try:
            BlockchainLog.objects.create(
                network=transaction.network,
                level='info',
                message=message,
                source='blockchain_service',
                component='transaction'
            )
        except Exception as e:
            logger.error(f"记录交易事件日志失败: {e}")
    
    def _log_contract_event(self, contract: SmartContract, event: str, message: str) -> None:
        """记录合约事件日志"""
        try:
            BlockchainLog.objects.create(
                network=contract.network,
                level='info',
                message=message,
                source='blockchain_service',
                component='contract'
            )
        except Exception as e:
            logger.error(f"记录合约事件日志失败: {e}")
    
    def _log_nft_event(self, nft: NFT, event: str, message: str) -> None:
        """记录NFT事件日志"""
        try:
            BlockchainLog.objects.create(
                network=nft.network,
                level='info',
                message=message,
                source='blockchain_service',
                component='nft'
            )
        except Exception as e:
            logger.error(f"记录NFT事件日志失败: {e}")
    
    def get_network_metrics(self, network: BlockchainNetwork) -> Dict[str, Any]:
        """获取网络指标"""
        try:
            web3 = self.web3_instances.get(network.id)
            if not web3:
                return {'error': f"网络 {network.name} 未连接"}
            
            # 获取最新区块
            latest_block = web3.eth.get_block('latest')
            
            # 获取gas价格
            gas_price = web3.eth.gas_price
            
            return {
                'network_id': str(network.id),
                'network_name': network.name,
                'latest_block': latest_block.number,
                'gas_price': str(web3.from_wei(gas_price, 'gwei')),
                'timestamp': latest_block.timestamp
            }
        except Exception as e:
            logger.error(f"获取网络指标失败: {e}")
            return {'error': str(e)}


# 创建服务实例
blockchain_service = BlockchainService()
