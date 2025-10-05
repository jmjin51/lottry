"""
区块链集成API视图
提供区块链相关的REST API接口
"""
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination

from .models import (
    BlockchainNetwork, DigitalWallet, Token, NFT, DeFiProtocol,
    BlockchainTransaction, SmartContract, BlockchainEvent, BlockchainMetric, BlockchainLog
)
from .services import blockchain_service
from .serializers import (
    BlockchainNetworkSerializer, DigitalWalletSerializer, TokenSerializer, NFTSerializer,
    DeFiProtocolSerializer, BlockchainTransactionSerializer, SmartContractSerializer,
    BlockchainEventSerializer, BlockchainMetricSerializer, BlockchainLogSerializer
)

User = get_user_model()
logger = logging.getLogger(__name__)


class BlockchainNetworkView(APIView):
    """区块链网络API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取区块链网络列表"""
        try:
            networks = BlockchainNetwork.objects.filter(is_active=True)
            serializer = BlockchainNetworkSerializer(networks, many=True)
            return Response({
                'code': 200,
                'message': '获取区块链网络列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取区块链网络列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取区块链网络列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DigitalWalletView(APIView):
    """数字钱包API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取数字钱包列表"""
        try:
            wallets = DigitalWallet.objects.filter(user=request.user)
            serializer = DigitalWalletSerializer(wallets, many=True)
            return Response({
                'code': 200,
                'message': '获取数字钱包列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取数字钱包列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取数字钱包列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建数字钱包"""
        try:
            wallet_data = request.data
            wallet = blockchain_service.create_digital_wallet(request.user, wallet_data)
            serializer = DigitalWalletSerializer(wallet)
            return Response({
                'code': 200,
                'message': '数字钱包创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建数字钱包失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建数字钱包失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建数字钱包失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DigitalWalletDetailView(APIView):
    """数字钱包详情API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, wallet_id):
        """获取数字钱包详情"""
        try:
            wallet = DigitalWallet.objects.get(id=wallet_id, user=request.user)
            serializer = DigitalWalletSerializer(wallet)
            return Response({
                'code': 200,
                'message': '获取数字钱包详情成功',
                'data': serializer.data
            })
        except DigitalWallet.DoesNotExist:
            return Response({
                'code': 404,
                'message': '数字钱包不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"获取数字钱包详情失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取数字钱包详情失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def delete(self, request, wallet_id):
        """删除数字钱包"""
        try:
            wallet = DigitalWallet.objects.get(id=wallet_id, user=request.user)
            wallet.delete()
            return Response({
                'code': 200,
                'message': '数字钱包删除成功'
            })
        except DigitalWallet.DoesNotExist:
            return Response({
                'code': 404,
                'message': '数字钱包不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"删除数字钱包失败: {e}")
            return Response({
                'code': 500,
                'message': f'删除数字钱包失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_wallet_balance(request, wallet_id):
    """获取钱包余额"""
    try:
        wallet = DigitalWallet.objects.get(id=wallet_id, user=request.user)
        token_address = request.GET.get('token_address')
        
        balance = blockchain_service.get_wallet_balance(wallet, token_address)
        return Response({
            'code': 200,
            'message': '获取钱包余额成功',
            'data': balance
        })
    except DigitalWallet.DoesNotExist:
        return Response({
            'code': 404,
            'message': '数字钱包不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'获取钱包余额失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"获取钱包余额失败: {e}")
        return Response({
            'code': 500,
            'message': f'获取钱包余额失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_transaction(request):
    """发送交易"""
    try:
        from_wallet_id = request.data.get('from_wallet_id')
        to_address = request.data.get('to_address')
        amount = Decimal(request.data.get('amount', 0))
        token_address = request.data.get('token_address')
        
        from_wallet = DigitalWallet.objects.get(id=from_wallet_id, user=request.user)
        
        transaction = blockchain_service.send_transaction(
            from_wallet, to_address, amount, token_address
        )
        serializer = BlockchainTransactionSerializer(transaction)
        return Response({
            'code': 200,
            'message': '交易发送成功',
            'data': serializer.data
        })
    except DigitalWallet.DoesNotExist:
        return Response({
            'code': 404,
            'message': '发送方钱包不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'发送交易失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"发送交易失败: {e}")
        return Response({
            'code': 500,
            'message': f'发送交易失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SmartContractView(APIView):
    """智能合约API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取智能合约列表"""
        try:
            contracts = SmartContract.objects.filter(created_by=request.user)
            serializer = SmartContractSerializer(contracts, many=True)
            return Response({
                'code': 200,
                'message': '获取智能合约列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取智能合约列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取智能合约列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建智能合约"""
        try:
            contract_data = request.data
            contract = blockchain_service.create_smart_contract(request.user, contract_data)
            serializer = SmartContractSerializer(contract)
            return Response({
                'code': 200,
                'message': '智能合约创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建智能合约失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建智能合约失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建智能合约失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def deploy_smart_contract(request, contract_id):
    """部署智能合约"""
    try:
        contract = SmartContract.objects.get(id=contract_id, created_by=request.user)
        wallet_id = request.data.get('wallet_id')
        
        wallet = DigitalWallet.objects.get(id=wallet_id, user=request.user)
        
        contract_address = blockchain_service.deploy_smart_contract(contract, wallet)
        return Response({
            'code': 200,
            'message': '智能合约部署成功',
            'data': {
                'contract_address': contract_address,
                'contract_id': str(contract.id)
            }
        })
    except SmartContract.DoesNotExist:
        return Response({
            'code': 404,
            'message': '智能合约不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except DigitalWallet.DoesNotExist:
        return Response({
            'code': 404,
            'message': '数字钱包不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'部署智能合约失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"部署智能合约失败: {e}")
        return Response({
            'code': 500,
            'message': f'部署智能合约失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def call_smart_contract(request, contract_id):
    """调用智能合约函数"""
    try:
        contract = SmartContract.objects.get(id=contract_id, created_by=request.user)
        function_name = request.data.get('function_name')
        parameters = request.data.get('parameters', [])
        wallet_id = request.data.get('wallet_id')
        
        wallet = DigitalWallet.objects.get(id=wallet_id, user=request.user)
        
        result = blockchain_service.call_smart_contract(contract, function_name, parameters, wallet)
        return Response({
            'code': 200,
            'message': '智能合约调用成功',
            'data': {
                'result': result,
                'function_name': function_name
            }
        })
    except SmartContract.DoesNotExist:
        return Response({
            'code': 404,
            'message': '智能合约不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except DigitalWallet.DoesNotExist:
        return Response({
            'code': 404,
            'message': '数字钱包不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'调用智能合约失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"调用智能合约失败: {e}")
        return Response({
            'code': 500,
            'message': f'调用智能合约失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class NFTView(APIView):
    """NFT API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取NFT列表"""
        try:
            nfts = NFT.objects.filter(owner=request.user)
            serializer = NFTSerializer(nfts, many=True)
            return Response({
                'code': 200,
                'message': '获取NFT列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取NFT列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取NFT列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """创建NFT"""
        try:
            nft_data = request.data
            nft = blockchain_service.create_nft(request.user, nft_data)
            serializer = NFTSerializer(nft)
            return Response({
                'code': 200,
                'message': 'NFT创建成功',
                'data': serializer.data
            })
        except ValidationError as e:
            return Response({
                'code': 400,
                'message': f'创建NFT失败: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"创建NFT失败: {e}")
            return Response({
                'code': 500,
                'message': f'创建NFT失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def transfer_nft(request, nft_id):
    """转移NFT"""
    try:
        nft = NFT.objects.get(id=nft_id, owner=request.user)
        to_user_id = request.data.get('to_user_id')
        
        to_user = User.objects.get(id=to_user_id)
        
        transaction = blockchain_service.transfer_nft(nft, request.user, to_user)
        serializer = BlockchainTransactionSerializer(transaction)
        return Response({
            'code': 200,
            'message': 'NFT转移成功',
            'data': serializer.data
        })
    except NFT.DoesNotExist:
        return Response({
            'code': 404,
            'message': 'NFT不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except User.DoesNotExist:
        return Response({
            'code': 404,
            'message': '目标用户不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except ValidationError as e:
        return Response({
            'code': 400,
            'message': f'转移NFT失败: {str(e)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"转移NFT失败: {e}")
        return Response({
            'code': 500,
            'message': f'转移NFT失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class BlockchainTransactionView(APIView):
    """区块链交易API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取交易列表"""
        try:
            transactions = BlockchainTransaction.objects.filter(from_wallet__user=request.user)
            serializer = BlockchainTransactionSerializer(transactions, many=True)
            return Response({
                'code': 200,
                'message': '获取交易列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取交易列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取交易列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_transaction_status(request, transaction_id):
    """获取交易状态"""
    try:
        transaction = BlockchainTransaction.objects.get(id=transaction_id, from_wallet__user=request.user)
        status_info = blockchain_service.get_transaction_status(transaction)
        return Response({
            'code': 200,
            'message': '获取交易状态成功',
            'data': status_info
        })
    except BlockchainTransaction.DoesNotExist:
        return Response({
            'code': 404,
            'message': '交易不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取交易状态失败: {e}")
        return Response({
            'code': 500,
            'message': f'获取交易状态失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class TokenView(APIView):
    """代币API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取代币列表"""
        try:
            tokens = Token.objects.filter(is_active=True)
            serializer = TokenSerializer(tokens, many=True)
            return Response({
                'code': 200,
                'message': '获取代币列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取代币列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取代币列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DeFiProtocolView(APIView):
    """DeFi协议API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取DeFi协议列表"""
        try:
            protocols = DeFiProtocol.objects.filter(is_active=True)
            serializer = DeFiProtocolSerializer(protocols, many=True)
            return Response({
                'code': 200,
                'message': '获取DeFi协议列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取DeFi协议列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取DeFi协议列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_network_metrics(request, network_id):
    """获取网络指标"""
    try:
        network = BlockchainNetwork.objects.get(id=network_id)
        metrics = blockchain_service.get_network_metrics(network)
        return Response({
            'code': 200,
            'message': '获取网络指标成功',
            'data': metrics
        })
    except BlockchainNetwork.DoesNotExist:
        return Response({
            'code': 404,
            'message': '区块链网络不存在'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"获取网络指标失败: {e}")
        return Response({
            'code': 500,
            'message': f'获取网络指标失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class BlockchainLogView(APIView):
    """区块链日志API视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取区块链日志列表"""
        try:
            logs = BlockchainLog.objects.all()
            serializer = BlockchainLogSerializer(logs, many=True)
            return Response({
                'code': 200,
                'message': '获取区块链日志列表成功',
                'data': serializer.data
            })
        except Exception as e:
            logger.error(f"获取区块链日志列表失败: {e}")
            return Response({
                'code': 500,
                'message': f'获取区块链日志列表失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
