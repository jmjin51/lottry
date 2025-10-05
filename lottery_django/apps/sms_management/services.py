"""
短信管理服务层
"""
import re
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from django.db import transaction
from django.db.models import Q, Count
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.core.cache import cache

from .models import (
    SMSConfig, SMSTemplateVariable, SMSTemplate, 
    SMSSendRecord, SMSBlacklist
)

logger = logging.getLogger(__name__)


class SMSConfigService:
    """短信配置服务"""
    
    @staticmethod
    def get_active_configs():
        """获取启用的短信配置"""
        return SMSConfig.objects.filter(status='active').order_by('-is_default', '-created_at')
    
    @staticmethod
    def get_default_config():
        """获取默认短信配置"""
        try:
            return SMSConfig.objects.get(is_default=True, status='active')
        except SMSConfig.DoesNotExist:
            return SMSConfig.objects.filter(status='active').first()
    
    @staticmethod
    def create_config(config_data: Dict, created_by=None):
        """创建短信配置"""
        try:
            with transaction.atomic():
                # 如果设置为默认，先取消其他默认配置
                if config_data.get('is_default'):
                    SMSConfig.objects.filter(is_default=True).update(is_default=False)
                
                config = SMSConfig.objects.create(
                    config_name=config_data['config_name'],
                    config_type=config_data['config_type'],
                    provider_name=config_data['provider_name'],
                    access_key=config_data['access_key'],
                    secret_key=config_data['secret_key'],
                    region=config_data.get('region', ''),
                    endpoint=config_data.get('endpoint', ''),
                    sign_name=config_data['sign_name'],
                    template_code=config_data.get('template_code', ''),
                    daily_limit=config_data.get('daily_limit', 1000),
                    rate_limit=config_data.get('rate_limit', 100),
                    status=config_data.get('status', 'active'),
                    is_default=config_data.get('is_default', False),
                    created_by=created_by
                )
                
                logger.info(f"SMS config created: {config.config_id}")
                return config
        except Exception as e:
            logger.error(f"Failed to create SMS config: {e}")
            raise ValidationError(f"创建短信配置失败: {e}")
    
    @staticmethod
    def update_config(config_id: str, config_data: Dict, updated_by=None):
        """更新短信配置"""
        try:
            with transaction.atomic():
                config = SMSConfig.objects.get(config_id=config_id)
                
                # 如果设置为默认，先取消其他默认配置
                if config_data.get('is_default') and not config.is_default:
                    SMSConfig.objects.filter(is_default=True).update(is_default=False)
                
                for field, value in config_data.items():
                    if hasattr(config, field):
                        setattr(config, field, value)
                
                config.save()
                
                logger.info(f"SMS config updated: {config_id}")
                return config
        except SMSConfig.DoesNotExist:
            raise ValidationError("短信配置不存在")
        except Exception as e:
            logger.error(f"Failed to update SMS config: {e}")
            raise ValidationError(f"更新短信配置失败: {e}")
    
    @staticmethod
    def test_config(config_id: str):
        """测试短信配置"""
        try:
            config = SMSConfig.objects.get(config_id=config_id)
            
            # 这里应该调用实际的短信服务商API进行测试
            # 暂时返回模拟结果
            test_result = {
                'success': True,
                'message': '配置测试成功',
                'response_time': 150,
                'tested_at': timezone.now()
            }
            
            logger.info(f"SMS config test completed: {config_id}")
            return test_result
        except SMSConfig.DoesNotExist:
            raise ValidationError("短信配置不存在")
        except Exception as e:
            logger.error(f"SMS config test failed: {e}")
            return {
                'success': False,
                'message': f'配置测试失败: {e}',
                'response_time': 0,
                'tested_at': timezone.now()
            }


class SMSTemplateVariableService:
    """短信模板变量服务"""
    
    @staticmethod
    def get_active_variables():
        """获取启用的模板变量"""
        return SMSTemplateVariable.objects.filter(is_active=True).order_by('variable_name')
    
    @staticmethod
    def create_variable(variable_data: Dict, created_by=None):
        """创建模板变量"""
        try:
            with transaction.atomic():
                variable = SMSTemplateVariable.objects.create(
                    variable_name=variable_data['variable_name'],
                    variable_code=variable_data['variable_code'],
                    variable_type=variable_data['variable_type'],
                    default_value=variable_data.get('default_value', ''),
                    description=variable_data.get('description', ''),
                    example_value=variable_data.get('example_value', ''),
                    is_required=variable_data.get('is_required', False),
                    min_length=variable_data.get('min_length'),
                    max_length=variable_data.get('max_length'),
                    regex_pattern=variable_data.get('regex_pattern', ''),
                    is_active=variable_data.get('is_active', True),
                    created_by=created_by
                )
                
                logger.info(f"SMS template variable created: {variable.variable_id}")
                return variable
        except Exception as e:
            logger.error(f"Failed to create SMS template variable: {e}")
            raise ValidationError(f"创建模板变量失败: {e}")
    
    @staticmethod
    def validate_variable_value(variable_code: str, value: str):
        """验证变量值"""
        try:
            variable = SMSTemplateVariable.objects.get(variable_code=variable_code, is_active=True)
            
            # 检查必填
            if variable.is_required and not value:
                return False, "变量值为必填项"
            
            # 检查长度
            if variable.min_length and len(value) < variable.min_length:
                return False, f"变量值长度不能少于{variable.min_length}个字符"
            
            if variable.max_length and len(value) > variable.max_length:
                return False, f"变量值长度不能超过{variable.max_length}个字符"
            
            # 检查正则表达式
            if variable.regex_pattern and not re.match(variable.regex_pattern, value):
                return False, "变量值格式不正确"
            
            return True, "验证通过"
        except SMSTemplateVariable.DoesNotExist:
            return False, "模板变量不存在"
        except Exception as e:
            logger.error(f"Variable validation failed: {e}")
            return False, f"验证失败: {e}"


class SMSTemplateService:
    """短信模板服务"""
    
    @staticmethod
    def get_active_templates():
        """获取启用的短信模板"""
        return SMSTemplate.objects.filter(status='active').order_by('-is_default', '-created_at')
    
    @staticmethod
    def get_templates_by_type(template_type: str):
        """根据类型获取模板"""
        return SMSTemplate.objects.filter(
            template_type=template_type, 
            status='active'
        ).order_by('-is_default', '-created_at')
    
    @staticmethod
    def create_template(template_data: Dict, created_by=None):
        """创建短信模板"""
        try:
            with transaction.atomic():
                # 如果设置为默认，先取消其他默认模板
                if template_data.get('is_default'):
                    SMSTemplate.objects.filter(
                        template_type=template_data['template_type'],
                        is_default=True
                    ).update(is_default=False)
                
                template = SMSTemplate.objects.create(
                    template_name=template_data['template_name'],
                    template_code=template_data['template_code'],
                    template_type=template_data['template_type'],
                    template_content=template_data['template_content'],
                    sms_config_id=template_data['sms_config'],
                    status=template_data.get('status', 'draft'),
                    is_default=template_data.get('is_default', False),
                    created_by=created_by
                )
                
                # 添加模板变量
                if 'template_variables' in template_data:
                    template.template_variables.set(template_data['template_variables'])
                
                logger.info(f"SMS template created: {template.template_id}")
                return template
        except Exception as e:
            logger.error(f"Failed to create SMS template: {e}")
            raise ValidationError(f"创建短信模板失败: {e}")
    
    @staticmethod
    def render_template(template_code: str, variables: Dict):
        """渲染模板内容"""
        try:
            template = SMSTemplate.objects.get(template_code=template_code, status='active')
            
            # 验证变量
            for variable in template.template_variables.all():
                if variable.is_required and variable.variable_code not in variables:
                    raise ValidationError(f"缺少必填变量: {variable.variable_name}")
                
                if variable.variable_code in variables:
                    is_valid, message = SMSTemplateVariableService.validate_variable_value(
                        variable.variable_code, 
                        str(variables[variable.variable_code])
                    )
                    if not is_valid:
                        raise ValidationError(f"变量{variable.variable_name}验证失败: {message}")
            
            # 渲染模板
            content = template.template_content
            for key, value in variables.items():
                placeholder = f"{{{key}}}"
                content = content.replace(placeholder, str(value))
            
            return content
        except SMSTemplate.DoesNotExist:
            raise ValidationError("短信模板不存在")
        except Exception as e:
            logger.error(f"Template rendering failed: {e}")
            raise ValidationError(f"模板渲染失败: {e}")


class SMSSendService:
    """短信发送服务"""
    
    @staticmethod
    def send_sms(phone_number: str, template_code: str, variables: Dict, sent_by=None):
        """发送短信"""
        try:
            # 检查黑名单
            if SMSBlacklistService.is_blacklisted(phone_number):
                raise ValidationError("手机号在黑名单中")
            
            # 获取模板
            template = SMSTemplate.objects.get(template_code=template_code, status='active')
            
            # 渲染内容
            content = SMSTemplateService.render_template(template_code, variables)
            
            # 创建发送记录
            record = SMSSendRecord.objects.create(
                phone_number=phone_number,
                template=template,
                sms_config=template.sms_config,
                content=content,
                variables=variables,
                status='pending',
                sent_by=sent_by
            )
            
            # 异步发送（这里应该使用Celery等任务队列）
            # 暂时同步发送
            result = SMSSendService._send_to_provider(record)
            
            # 更新记录
            record.status = 'success' if result['success'] else 'failed'
            record.error_message = result.get('error_message', '')
            record.provider_message_id = result.get('message_id', '')
            record.provider_response = result.get('response', {})
            record.sent_at = timezone.now()
            record.completed_at = timezone.now()
            record.save()
            
            # 更新统计
            SMSSendService._update_statistics(template, result['success'])
            
            logger.info(f"SMS sent: {phone_number} - {template.template_name}")
            return record
            
        except Exception as e:
            logger.error(f"SMS send failed: {e}")
            raise ValidationError(f"发送短信失败: {e}")
    
    @staticmethod
    def _send_to_provider(record: SMSSendRecord):
        """发送到服务商"""
        try:
            config = record.sms_config
            
            # 根据配置类型调用不同的服务商API
            if config.config_type == 'aliyun':
                return SMSSendService._send_aliyun(record)
            elif config.config_type == 'tencent':
                return SMSSendService._send_tencent(record)
            elif config.config_type == 'custom':
                return SMSSendService._send_custom(record)
            else:
                return {
                    'success': False,
                    'error_message': f'不支持的服务商类型: {config.config_type}'
                }
        except Exception as e:
            logger.error(f"Provider send failed: {e}")
            return {
                'success': False,
                'error_message': f'服务商发送失败: {e}'
            }
    
    @staticmethod
    def _send_aliyun(record: SMSSendRecord):
        """阿里云短信发送"""
        # 这里应该调用阿里云短信API
        # 暂时返回模拟结果
        return {
            'success': True,
            'message_id': f'aliyun_{record.record_id}',
            'response': {'code': 'OK', 'message': '发送成功'}
        }
    
    @staticmethod
    def _send_tencent(record: SMSSendRecord):
        """腾讯云短信发送"""
        # 这里应该调用腾讯云短信API
        # 暂时返回模拟结果
        return {
            'success': True,
            'message_id': f'tencent_{record.record_id}',
            'response': {'code': 0, 'message': '发送成功'}
        }
    
    @staticmethod
    def _send_custom(record: SMSSendRecord):
        """自定义接口发送"""
        # 这里应该调用自定义接口
        # 暂时返回模拟结果
        return {
            'success': True,
            'message_id': f'custom_{record.record_id}',
            'response': {'status': 'success', 'message': '发送成功'}
        }
    
    @staticmethod
    def _update_statistics(template: SMSTemplate, success: bool):
        """更新统计信息"""
        try:
            with transaction.atomic():
                template.total_sent += 1
                if success:
                    template.success_count += 1
                else:
                    template.failure_count += 1
                template.save()
                
                # 更新配置统计
                config = template.sms_config
                config.total_sent += 1
                if success:
                    config.success_count += 1
                else:
                    config.failure_count += 1
                config.save()
        except Exception as e:
            logger.error(f"Statistics update failed: {e}")


class SMSBlacklistService:
    """短信黑名单服务"""
    
    @staticmethod
    def is_blacklisted(phone_number: str):
        """检查是否在黑名单中"""
        cache_key = f"sms_blacklist_{phone_number}"
        cached_result = cache.get(cache_key)
        
        if cached_result is not None:
            return cached_result
        
        # 检查数据库
        is_blacklisted = SMSBlacklist.objects.filter(
            blacklist_type='phone',
            blacklist_value=phone_number,
            expires_at__gt=timezone.now()
        ).exists()
        
        # 缓存结果（5分钟）
        cache.set(cache_key, is_blacklisted, 300)
        
        return is_blacklisted
    
    @staticmethod
    def add_to_blacklist(blacklist_data: Dict, created_by=None):
        """添加到黑名单"""
        try:
            with transaction.atomic():
                blacklist = SMSBlacklist.objects.create(
                    blacklist_type=blacklist_data['blacklist_type'],
                    blacklist_value=blacklist_data['blacklist_value'],
                    reason=blacklist_data['reason'],
                    expires_at=blacklist_data.get('expires_at'),
                    created_by=created_by
                )
                
                # 清除相关缓存
                cache_key = f"sms_blacklist_{blacklist_data['blacklist_value']}"
                cache.delete(cache_key)
                
                logger.info(f"Added to SMS blacklist: {blacklist.blacklist_id}")
                return blacklist
        except Exception as e:
            logger.error(f"Failed to add to blacklist: {e}")
            raise ValidationError(f"添加到黑名单失败: {e}")
    
    @staticmethod
    def remove_from_blacklist(blacklist_id: str):
        """从黑名单移除"""
        try:
            with transaction.atomic():
                blacklist = SMSBlacklist.objects.get(blacklist_id=blacklist_id)
                blacklist_value = blacklist.blacklist_value
                blacklist.delete()
                
                # 清除相关缓存
                cache_key = f"sms_blacklist_{blacklist_value}"
                cache.delete(cache_key)
                
                logger.info(f"Removed from SMS blacklist: {blacklist_id}")
                return True
        except SMSBlacklist.DoesNotExist:
            raise ValidationError("黑名单记录不存在")
        except Exception as e:
            logger.error(f"Failed to remove from blacklist: {e}")
            raise ValidationError(f"从黑名单移除失败: {e}")


class SMSAnalyticsService:
    """短信分析服务"""
    
    @staticmethod
    def get_send_statistics(days: int = 30):
        """获取发送统计"""
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        # 按日期统计
        daily_stats = SMSSendRecord.objects.filter(
            created_at__range=[start_date, end_date]
        ).extra(
            select={'date': 'DATE(created_at)'}
        ).values('date').annotate(
            total=Count('record_id'),
            success=Count('record_id', filter=Q(status='success')),
            failed=Count('record_id', filter=Q(status='failed'))
        ).order_by('date')
        
        # 按模板统计
        template_stats = SMSSendRecord.objects.filter(
            created_at__range=[start_date, end_date]
        ).values('template__template_name').annotate(
            total=Count('record_id'),
            success=Count('record_id', filter=Q(status='success')),
            failed=Count('record_id', filter=Q(status='failed'))
        ).order_by('-total')
        
        # 按配置统计
        config_stats = SMSSendRecord.objects.filter(
            created_at__range=[start_date, end_date]
        ).values('sms_config__config_name').annotate(
            total=Count('record_id'),
            success=Count('record_id', filter=Q(status='success')),
            failed=Count('record_id', filter=Q(status='failed'))
        ).order_by('-total')
        
        return {
            'daily_stats': list(daily_stats),
            'template_stats': list(template_stats),
            'config_stats': list(config_stats),
            'period': {
                'start_date': start_date,
                'end_date': end_date,
                'days': days
            }
        }
    
    @staticmethod
    def get_success_rate(days: int = 30):
        """获取成功率"""
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        total = SMSSendRecord.objects.filter(
            created_at__range=[start_date, end_date]
        ).count()
        
        success = SMSSendRecord.objects.filter(
            created_at__range=[start_date, end_date],
            status='success'
        ).count()
        
        return {
            'total': total,
            'success': success,
            'success_rate': (success / total * 100) if total > 0 else 0,
            'period': {
                'start_date': start_date,
                'end_date': end_date,
                'days': days
            }
        }
