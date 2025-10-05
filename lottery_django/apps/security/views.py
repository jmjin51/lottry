"""
安全API视图
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any

from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .utils import (
    PasswordValidator, TwoFactorAuth, AccountLockout, 
    SecurityAudit, DataMasking, EncryptionUtils, 
    VulnerabilityScanner, SecurityHeaders, DeviceFingerprint
)
from .models import UserLoginDevice
from .serializers import (
    UserLoginDeviceSerializer, UserLoginDeviceCreateSerializer,
    UserLoginDeviceUpdateSerializer, UserLoginDeviceListSerializer
)

User = get_user_model()
logger = logging.getLogger(__name__)


class SecurityDashboardView(APIView):
    """安全仪表板"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取安全仪表板数据"""
        try:
            user = request.user
            
            # 获取用户安全状态
            security_status = self._get_user_security_status(user)
            
            # 获取最近安全事件
            recent_events = self._get_recent_security_events(user)
            
            # 获取安全建议
            security_recommendations = self._get_security_recommendations(user)
            
            return Response({
                'code': 1,
                'msg': '获取安全仪表板数据成功',
                'data': {
                    'security_status': security_status,
                    'recent_events': recent_events,
                    'recommendations': security_recommendations
                }
            })
            
        except Exception as e:
            logger.error(f"获取安全仪表板数据失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取安全仪表板数据失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _get_user_security_status(self, user: User) -> Dict[str, Any]:
        """获取用户安全状态"""
        return {
            'two_factor_enabled': getattr(user, 'two_factor_enabled', False),
            'password_strength': self._check_password_strength(user),
            'last_login': user.last_login.isoformat() if user.last_login else None,
            'account_locked': AccountLockout.is_account_locked(user),
            'security_score': self._calculate_security_score(user)
        }
    
    def _check_password_strength(self, user: User) -> str:
        """检查密码强度"""
        # 这里需要实现密码强度检查逻辑
        return 'medium'
    
    def _calculate_security_score(self, user: User) -> int:
        """计算安全分数"""
        score = 0
        
        # 双因素认证
        if getattr(user, 'two_factor_enabled', False):
            score += 30
        
        # 强密码
        if self._check_password_strength(user) == 'strong':
            score += 25
        
        # 最近登录
        if user.last_login and (timezone.now() - user.last_login).days < 7:
            score += 20
        
        # 账户未锁定
        if not AccountLockout.is_account_locked(user):
            score += 25
        
        return min(score, 100)
    
    def _get_recent_security_events(self, user: User) -> list:
        """获取最近安全事件"""
        # 这里应该从安全日志中获取
        return []
    
    def _get_security_recommendations(self, user: User) -> list:
        """获取安全建议"""
        recommendations = []
        
        if not getattr(user, 'two_factor_enabled', False):
            recommendations.append({
                'type': 'two_factor',
                'title': '启用双因素认证',
                'description': '为您的账户添加额外的安全保护',
                'priority': 'high'
            })
        
        if self._check_password_strength(user) != 'strong':
            recommendations.append({
                'type': 'password',
                'title': '加强密码',
                'description': '使用更复杂的密码提高账户安全性',
                'priority': 'medium'
            })
        
        return recommendations


class PasswordSecurityView(APIView):
    """密码安全视图"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """验证密码强度"""
        try:
            password = request.data.get('password', '')
            
            if not password:
                return Response({
                    'code': 0,
                    'msg': '密码不能为空',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 验证密码
            validation_result = PasswordValidator.validate_password(password)
            
            return Response({
                'code': 1,
                'msg': '密码验证完成',
                'data': validation_result
            })
            
        except Exception as e:
            logger.error(f"密码验证失败: {e}")
            return Response({
                'code': 0,
                'msg': f'密码验证失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def put(self, request):
        """生成强密码"""
        try:
            length = request.data.get('length', 12)
            
            if length < 8 or length > 32:
                return Response({
                    'code': 0,
                    'msg': '密码长度必须在8-32位之间',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            strong_password = PasswordValidator.generate_strong_password(length)
            
            return Response({
                'code': 1,
                'msg': '强密码生成成功',
                'data': {
                    'password': strong_password,
                    'length': length
                }
            })
            
        except Exception as e:
            logger.error(f"生成强密码失败: {e}")
            return Response({
                'code': 0,
                'msg': f'生成强密码失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class TwoFactorAuthView(APIView):
    """双因素认证视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取双因素认证状态"""
        try:
            user = request.user
            two_factor_enabled = getattr(user, 'two_factor_enabled', False)
            
            return Response({
                'code': 1,
                'msg': '获取双因素认证状态成功',
                'data': {
                    'enabled': two_factor_enabled,
                    'secret': getattr(user, 'two_factor_secret', '') if two_factor_enabled else None
                }
            })
            
        except Exception as e:
            logger.error(f"获取双因素认证状态失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取双因素认证状态失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """启用双因素认证"""
        try:
            user = request.user
            
            # 生成密钥
            secret = TwoFactorAuth.generate_secret()
            
            # 生成二维码
            qr_code = TwoFactorAuth.generate_qr_code(user, secret)
            
            # 保存密钥（临时）
            cache.set(f"2fa_secret:{user.id}", secret, 300)  # 5分钟过期
            
            return Response({
                'code': 1,
                'msg': '双因素认证设置成功',
                'data': {
                    'secret': secret,
                    'qr_code': qr_code
                }
            })
            
        except Exception as e:
            logger.error(f"启用双因素认证失败: {e}")
            return Response({
                'code': 0,
                'msg': f'启用双因素认证失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def put(self, request):
        """验证并启用双因素认证"""
        try:
            user = request.user
            token = request.data.get('token', '')
            
            if not token:
                return Response({
                    'code': 0,
                    'msg': '验证码不能为空',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 获取临时密钥
            secret = cache.get(f"2fa_secret:{user.id}")
            if not secret:
                return Response({
                    'code': 0,
                    'msg': '验证码已过期，请重新设置',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 验证令牌
            if not TwoFactorAuth.verify_token(secret, token):
                return Response({
                    'code': 0,
                    'msg': '验证码错误',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 启用双因素认证
            user.two_factor_enabled = True
            user.two_factor_secret = secret
            user.save()
            
            # 清除临时密钥
            cache.delete(f"2fa_secret:{user.id}")
            
            # 记录安全事件
            SecurityAudit.log_security_event(
                'two_factor_enabled',
                user,
                request.META.get('REMOTE_ADDR'),
                {'timestamp': timezone.now().isoformat()}
            )
            
            return Response({
                'code': 1,
                'msg': '双因素认证启用成功',
                'data': None
            })
            
        except Exception as e:
            logger.error(f"验证双因素认证失败: {e}")
            return Response({
                'code': 0,
                'msg': f'验证双因素认证失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def delete(self, request):
        """禁用双因素认证"""
        try:
            user = request.user
            token = request.data.get('token', '')
            
            if not token:
                return Response({
                    'code': 0,
                    'msg': '验证码不能为空',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 验证当前令牌
            if not TwoFactorAuth.verify_token(user.two_factor_secret, token):
                return Response({
                    'code': 0,
                    'msg': '验证码错误',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 禁用双因素认证
            user.two_factor_enabled = False
            user.two_factor_secret = ''
            user.save()
            
            # 记录安全事件
            SecurityAudit.log_security_event(
                'two_factor_disabled',
                user,
                request.META.get('REMOTE_ADDR'),
                {'timestamp': timezone.now().isoformat()}
            )
            
            return Response({
                'code': 1,
                'msg': '双因素认证已禁用',
                'data': None
            })
            
        except Exception as e:
            logger.error(f"禁用双因素认证失败: {e}")
            return Response({
                'code': 0,
                'msg': f'禁用双因素认证失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def security_headers(request):
    """获取安全头配置"""
    try:
        headers = SecurityHeaders.get_security_headers()
        
        return Response({
            'code': 1,
            'msg': '获取安全头配置成功',
            'data': headers
        })
        
    except Exception as e:
        logger.error(f"获取安全头配置失败: {e}")
        return Response({
            'code': 0,
            'msg': f'获取安全头配置失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def vulnerability_scan(request):
    """漏洞扫描"""
    try:
        content = request.data.get('content', '')
        scan_type = request.data.get('type', 'all')
        
        if not content:
            return Response({
                'code': 0,
                'msg': '扫描内容不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        results = {}
        
        if scan_type in ['all', 'sql']:
            results['sql_injection'] = VulnerabilityScanner.scan_sql_injection(content)
        
        if scan_type in ['all', 'xss']:
            results['xss'] = VulnerabilityScanner.scan_xss(content)
        
        if scan_type in ['all', 'path']:
            results['path_traversal'] = VulnerabilityScanner.scan_path_traversal(content)
        
        # 记录扫描事件
        SecurityAudit.log_security_event(
            'vulnerability_scan',
            request.user,
            request.META.get('REMOTE_ADDR'),
            {
                'scan_type': scan_type,
                'results': results,
                'timestamp': timezone.now().isoformat()
            }
        )
        
        return Response({
            'code': 1,
            'msg': '漏洞扫描完成',
            'data': results
        })
        
    except Exception as e:
        logger.error(f"漏洞扫描失败: {e}")
        return Response({
            'code': 0,
            'msg': f'漏洞扫描失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def data_masking(request):
    """数据脱敏"""
    try:
        data_type = request.data.get('type')
        data_value = request.data.get('value', '')
        
        if not data_type or not data_value:
            return Response({
                'code': 0,
                'msg': '参数不完整',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        masked_value = None
        
        if data_type == 'phone':
            masked_value = DataMasking.mask_phone_number(data_value)
        elif data_type == 'email':
            masked_value = DataMasking.mask_email(data_value)
        elif data_type == 'id_card':
            masked_value = DataMasking.mask_id_card(data_value)
        elif data_type == 'bank_card':
            masked_value = DataMasking.mask_bank_card(data_value)
        else:
            return Response({
                'code': 0,
                'msg': '不支持的数据类型',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'code': 1,
            'msg': '数据脱敏完成',
            'data': {
                'original': data_value,
                'masked': masked_value,
                'type': data_type
            }
        })
        
    except Exception as e:
        logger.error(f"数据脱敏失败: {e}")
        return Response({
            'code': 0,
            'msg': f'数据脱敏失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DeviceManagementView(APIView):
    """设备管理视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取用户设备列表"""
        try:
            user = request.user
            devices = UserLoginDevice.objects.filter(user=user).order_by('-last_login')
            
            # 分页
            page = int(request.GET.get('page', 1))
            page_size = int(request.GET.get('page_size', 10))
            start = (page - 1) * page_size
            end = start + page_size
            
            devices_page = devices[start:end]
            serializer = UserLoginDeviceListSerializer(devices_page, many=True)
            
            return Response({
                'code': 1,
                'msg': '获取设备列表成功',
                'data': {
                    'devices': serializer.data,
                    'total': devices.count(),
                    'page': page,
                    'page_size': page_size,
                    'total_pages': (devices.count() + page_size - 1) // page_size
                }
            })
            
        except Exception as e:
            logger.error(f"获取设备列表失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取设备列表失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        """注册新设备"""
        try:
            user = request.user
            serializer = UserLoginDeviceCreateSerializer(
                data=request.data, 
                context={'request': request}
            )
            
            if serializer.is_valid():
                device = serializer.save()
                
                # 记录设备注册事件
                SecurityAudit.log_security_event(
                    'device_registered',
                    user,
                    request.META.get('REMOTE_ADDR'),
                    {
                        'device_id': str(device.id),
                        'device_name': device.device_name,
                        'device_type': device.device_type,
                        'timestamp': timezone.now().isoformat()
                    }
                )
                
                return Response({
                    'code': 1,
                    'msg': '设备注册成功',
                    'data': UserLoginDeviceSerializer(device).data
                })
            else:
                return Response({
                    'code': 0,
                    'msg': '设备注册失败',
                    'data': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"设备注册失败: {e}")
            return Response({
                'code': 0,
                'msg': f'设备注册失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DeviceDetailView(APIView):
    """设备详情视图"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, device_id):
        """获取设备详情"""
        try:
            user = request.user
            device = UserLoginDevice.objects.get(id=device_id, user=user)
            serializer = UserLoginDeviceSerializer(device)
            
            return Response({
                'code': 1,
                'msg': '获取设备详情成功',
                'data': serializer.data
            })
            
        except UserLoginDevice.DoesNotExist:
            return Response({
                'code': 0,
                'msg': '设备不存在',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"获取设备详情失败: {e}")
            return Response({
                'code': 0,
                'msg': f'获取设备详情失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def put(self, request, device_id):
        """更新设备信息"""
        try:
            user = request.user
            device = UserLoginDevice.objects.get(id=device_id, user=user)
            serializer = UserLoginDeviceUpdateSerializer(device, data=request.data)
            
            if serializer.is_valid():
                updated_device = serializer.save()
                
                # 记录设备更新事件
                SecurityAudit.log_security_event(
                    'device_updated',
                    user,
                    request.META.get('REMOTE_ADDR'),
                    {
                        'device_id': str(device.id),
                        'changes': serializer.validated_data,
                        'timestamp': timezone.now().isoformat()
                    }
                )
                
                return Response({
                    'code': 1,
                    'msg': '设备更新成功',
                    'data': UserLoginDeviceSerializer(updated_device).data
                })
            else:
                return Response({
                    'code': 0,
                    'msg': '设备更新失败',
                    'data': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except UserLoginDevice.DoesNotExist:
            return Response({
                'code': 0,
                'msg': '设备不存在',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"设备更新失败: {e}")
            return Response({
                'code': 0,
                'msg': f'设备更新失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def delete(self, request, device_id):
        """删除设备"""
        try:
            user = request.user
            device = UserLoginDevice.objects.get(id=device_id, user=user)
            
            # 记录设备删除事件
            SecurityAudit.log_security_event(
                'device_deleted',
                user,
                request.META.get('REMOTE_ADDR'),
                {
                    'device_id': str(device.id),
                    'device_name': device.device_name,
                    'timestamp': timezone.now().isoformat()
                }
            )
            
            device.delete()
            
            return Response({
                'code': 1,
                'msg': '设备删除成功',
                'data': None
            })
            
        except UserLoginDevice.DoesNotExist:
            return Response({
                'code': 0,
                'msg': '设备不存在',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"设备删除失败: {e}")
            return Response({
                'code': 0,
                'msg': f'设备删除失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DeviceSecurityView(APIView):
    """设备安全视图"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, device_id):
        """设置设备信任状态"""
        try:
            user = request.user
            device = UserLoginDevice.objects.get(id=device_id, user=user)
            
            action = request.data.get('action')
            if action not in ['trust', 'untrust', 'block', 'unblock']:
                return Response({
                    'code': 0,
                    'msg': '无效的操作类型',
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 更新设备状态
            if action == 'trust':
                device.is_trusted = True
                device.trust_level = 'trusted'
                device.status = 'active'
            elif action == 'untrust':
                device.is_trusted = False
                device.trust_level = 'unknown'
            elif action == 'block':
                device.status = 'blocked'
                device.trust_level = 'blocked'
            elif action == 'unblock':
                device.status = 'active'
                device.trust_level = 'unknown'
            
            device.save()
            
            # 记录安全操作事件
            SecurityAudit.log_security_event(
                f'device_{action}',
                user,
                request.META.get('REMOTE_ADDR'),
                {
                    'device_id': str(device.id),
                    'device_name': device.device_name,
                    'action': action,
                    'timestamp': timezone.now().isoformat()
                }
            )
            
            return Response({
                'code': 1,
                'msg': f'设备{action}操作成功',
                'data': UserLoginDeviceSerializer(device).data
            })
            
        except UserLoginDevice.DoesNotExist:
            return Response({
                'code': 0,
                'msg': '设备不存在',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"设备安全操作失败: {e}")
            return Response({
                'code': 0,
                'msg': f'设备安全操作失败: {str(e)}',
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def device_fingerprint_verify(request):
    """验证设备指纹"""
    try:
        user = request.user
        fingerprint = request.data.get('fingerprint')
        user_agent = request.data.get('user_agent', '')
        screen_resolution = request.data.get('screen_resolution', '')
        timezone_str = request.data.get('timezone', '')
        language = request.data.get('language', '')
        
        if not fingerprint:
            return Response({
                'code': 0,
                'msg': '设备指纹不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 验证指纹格式
        if not DeviceFingerprint.validate_fingerprint(fingerprint):
            return Response({
                'code': 0,
                'msg': '无效的设备指纹格式',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 查找设备
        try:
            device = UserLoginDevice.objects.get(
                user=user, 
                device_fingerprint=fingerprint
            )
            
            # 更新最后活跃时间
            device.last_seen = timezone.now()
            device.save(update_fields=['last_seen'])
            
            # 计算风险评分
            risk_score = DeviceFingerprint.get_device_risk_score(
                fingerprint, user_agent, request.META.get('REMOTE_ADDR'),
                device.login_count, device.failed_attempts
            )
            
            # 检查是否需要额外验证
            require_verification = DeviceFingerprint.should_require_verification(
                risk_score, device.trust_level
            )
            
            return Response({
                'code': 1,
                'msg': '设备指纹验证成功',
                'data': {
                    'device': UserLoginDeviceSerializer(device).data,
                    'risk_score': risk_score,
                    'require_verification': require_verification,
                    'can_login': device.can_login()
                }
            })
            
        except UserLoginDevice.DoesNotExist:
            # 新设备，需要注册
            return Response({
                'code': 2,
                'msg': '新设备，需要注册',
                'data': {
                    'is_new_device': True,
                    'require_registration': True
                }
            })
            
    except Exception as e:
        logger.error(f"设备指纹验证失败: {e}")
        return Response({
            'code': 0,
            'msg': f'设备指纹验证失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def device_statistics(request):
    """获取设备统计信息"""
    try:
        user = request.user
        devices = UserLoginDevice.objects.filter(user=user)
        
        # 统计信息
        total_devices = devices.count()
        active_devices = devices.filter(status='active').count()
        trusted_devices = devices.filter(is_trusted=True).count()
        blocked_devices = devices.filter(status='blocked').count()
        
        # 设备类型统计
        device_types = {}
        for device_type, _ in UserLoginDevice.DEVICE_TYPES:
            count = devices.filter(device_type=device_type).count()
            if count > 0:
                device_types[device_type] = count
        
        # 最近登录设备
        recent_devices = devices.filter(
            last_login__isnull=False
        ).order_by('-last_login')[:5]
        
        return Response({
            'code': 1,
            'msg': '获取设备统计成功',
            'data': {
                'total_devices': total_devices,
                'active_devices': active_devices,
                'trusted_devices': trusted_devices,
                'blocked_devices': blocked_devices,
                'device_types': device_types,
                'recent_devices': UserLoginDeviceListSerializer(recent_devices, many=True).data
            }
        })
        
    except Exception as e:
        logger.error(f"获取设备统计失败: {e}")
        return Response({
            'code': 0,
            'msg': f'获取设备统计失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)