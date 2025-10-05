"""
后台管理系统服务类
"""
from django.db import transaction
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.cache import cache
from decimal import Decimal
import logging
from .models import (
    AdminUser, AdminLog, AdminPermission, AdminMenu, 
    SystemConfig, AdminNotification, AdminDashboard
)
from apps.group_buying.models import GroupBuying, GroupBuyingMember, GroupBuyingStatistics

User = get_user_model()
logger = logging.getLogger('lottery_django.admin')


class AdminUserService:
    """后台管理员服务类"""
    
    @staticmethod
    def create_admin_user(user, role='operator', permissions=None):
        """创建后台管理员"""
        try:
            with transaction.atomic():
                admin_user = AdminUser.objects.create(
                    user=user,
                    role=role,
                    permissions=permissions or {}
                )
                
                # 记录操作日志
                AdminLogService.log_action(
                    admin_user=admin_user,
                    action='create',
                    module='user',
                    description=f'创建后台管理员: {user.username}',
                    target_type='AdminUser',
                    target_id=str(admin_user.id),
                    target_name=user.username
                )
                
                logger.info(f"创建后台管理员: {user.username}")
                return admin_user, None
                
        except Exception as e:
            logger.error(f"创建后台管理员失败: {e}")
            return None, str(e)
    
    @staticmethod
    def update_admin_user(admin_user, **kwargs):
        """更新后台管理员"""
        try:
            with transaction.atomic():
                old_data = {
                    'role': admin_user.role,
                    'status': admin_user.status,
                    'permissions': admin_user.permissions
                }
                
                for key, value in kwargs.items():
                    if hasattr(admin_user, key):
                        setattr(admin_user, key, value)
                
                admin_user.save()
                
                # 记录操作日志
                AdminLogService.log_action(
                    admin_user=admin_user,
                    action='update',
                    module='user',
                    description=f'更新后台管理员: {admin_user.user.username}',
                    target_type='AdminUser',
                    target_id=str(admin_user.id),
                    target_name=admin_user.user.username,
                    request_data={'old_data': old_data, 'new_data': kwargs}
                )
                
                logger.info(f"更新后台管理员: {admin_user.user.username}")
                return True, None
                
        except Exception as e:
            logger.error(f"更新后台管理员失败: {e}")
            return False, str(e)
    
    @staticmethod
    def get_admin_users(role=None, status='active', limit=20, offset=0):
        """获取后台管理员列表"""
        queryset = AdminUser.objects.select_related('user')
        
        if role:
            queryset = queryset.filter(role=role)
        
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-created_at')[offset:offset + limit]
    
    @staticmethod
    def get_admin_user_stats():
        """获取后台管理员统计"""
        stats = {
            'total': AdminUser.objects.count(),
            'active': AdminUser.objects.filter(status='active').count(),
            'inactive': AdminUser.objects.filter(status='inactive').count(),
            'suspended': AdminUser.objects.filter(status='suspended').count(),
            'by_role': {}
        }
        
        for role, _ in AdminUser.ROLE_CHOICES:
            stats['by_role'][role] = AdminUser.objects.filter(role=role).count()
        
        return stats


class AdminLogService:
    """后台日志服务类"""
    
    @staticmethod
    def log_action(admin_user, action, module, description, 
                   target_type='', target_id='', target_name='',
                   success=True, error_message='', request_data=None):
        """记录操作日志"""
        try:
            AdminLog.objects.create(
                admin_user=admin_user,
                action=action,
                module=module,
                description=description,
                target_type=target_type,
                target_id=target_id,
                target_name=target_name,
                success=success,
                error_message=error_message,
                ip_address=admin_user.last_login_ip or '127.0.0.1',
                request_data=request_data or {}
            )
        except Exception as e:
            logger.error(f"记录操作日志失败: {e}")
    
    @staticmethod
    def get_logs(admin_user=None, action=None, module=None, 
                 success=None, limit=50, offset=0):
        """获取操作日志"""
        queryset = AdminLog.objects.all()
        
        if admin_user:
            queryset = queryset.filter(admin_user=admin_user)
        
        if action:
            queryset = queryset.filter(action=action)
        
        if module:
            queryset = queryset.filter(module=module)
        
        if success is not None:
            queryset = queryset.filter(success=success)
        
        return queryset.order_by('-created_at')[offset:offset + limit]
    
    @staticmethod
    def get_log_stats():
        """获取日志统计"""
        stats = {
            'total': AdminLog.objects.count(),
            'today': AdminLog.objects.filter(
                created_at__date=timezone.now().date()
            ).count(),
            'success': AdminLog.objects.filter(success=True).count(),
            'failed': AdminLog.objects.filter(success=False).count(),
            'by_action': {},
            'by_module': {}
        }
        
        for action, _ in AdminLog.ACTION_CHOICES:
            stats['by_action'][action] = AdminLog.objects.filter(action=action).count()
        
        for module, _ in AdminLog.MODULE_CHOICES:
            stats['by_module'][module] = AdminLog.objects.filter(module=module).count()
        
        return stats


class SystemConfigService:
    """系统配置服务类"""
    
    @staticmethod
    def get_config(key, default=None):
        """获取系统配置"""
        try:
            config = SystemConfig.objects.get(key=key)
            return config.get_typed_value()
        except SystemConfig.DoesNotExist:
            return default
    
    @staticmethod
    def set_config(key, value, config_type='string', admin_user=None):
        """设置系统配置"""
        try:
            with transaction.atomic():
                config, created = SystemConfig.objects.get_or_create(
                    key=key,
                    defaults={
                        'name': key,
                        'value': str(value),
                        'config_type': config_type,
                        'updated_by': admin_user
                    }
                )
                
                if not created:
                    config.value = str(value)
                    config.config_type = config_type
                    config.updated_by = admin_user
                    config.save()
                
                # 清除缓存
                cache.delete(f'system_config_{key}')
                
                # 记录操作日志
                if admin_user:
                    AdminLogService.log_action(
                        admin_user=admin_user,
                        action='update' if not created else 'create',
                        module='system',
                        description=f'设置系统配置: {key} = {value}',
                        target_type='SystemConfig',
                        target_id=str(config.id),
                        target_name=key
                    )
                
                logger.info(f"设置系统配置: {key} = {value}")
                return True, None
                
        except Exception as e:
            logger.error(f"设置系统配置失败: {e}")
            return False, str(e)
    
    @staticmethod
    def get_configs_by_category(category):
        """按分类获取系统配置"""
        return SystemConfig.objects.filter(category=category, is_editable=True)
    
    @staticmethod
    def get_all_configs():
        """获取所有系统配置"""
        configs = {}
        for config in SystemConfig.objects.all():
            configs[config.key] = config.get_typed_value()
        return configs


class GroupBuyingAdminService:
    """合买管理服务类"""
    
    @staticmethod
    def get_group_buying_stats():
        """获取合买统计"""
        stats = {
            'total': GroupBuying.objects.count(),
            'recruiting': GroupBuying.objects.filter(status='recruiting').count(),
            'recruited': GroupBuying.objects.filter(status='recruited').count(),
            'completed': GroupBuying.objects.filter(status='completed').count(),
            'cancelled': GroupBuying.objects.filter(status='cancelled').count(),
            'total_amount': GroupBuying.objects.aggregate(
                total=models.Sum('total_amount')
            )['total'] or Decimal('0'),
            'total_winning': GroupBuying.objects.aggregate(
                total=models.Sum('winning_amount')
            )['total'] or Decimal('0'),
            'by_lottery_type': {}
        }
        
        for lottery_type, _ in GroupBuying.LOTTERY_TYPES:
            stats['by_lottery_type'][lottery_type] = GroupBuying.objects.filter(
                lottery_type=lottery_type
            ).count()
        
        return stats
    
    @staticmethod
    def get_group_buying_list(status=None, lottery_type=None, 
                             creator=None, limit=20, offset=0):
        """获取合买列表"""
        queryset = GroupBuying.objects.all()
        
        if status:
            queryset = queryset.filter(status=status)
        
        if lottery_type:
            queryset = queryset.filter(lottery_type=lottery_type)
        
        if creator:
            queryset = queryset.filter(creator=creator)
        
        return queryset.order_by('-created_at')[offset:offset + limit]
    
    @staticmethod
    def cancel_group_buying(group_buying_id, admin_user, reason=''):
        """管理员取消合买"""
        try:
            with transaction.atomic():
                group_buying = GroupBuying.objects.select_for_update().get(id=group_buying_id)
                
                if group_buying.status not in ['recruiting', 'recruited']:
                    return False, "合买状态不允许取消"
                
                # 更新状态
                group_buying.status = 'cancelled'
                group_buying.closed_at = timezone.now()
                group_buying.save()
                
                # 取消所有参与人的订单
                members = GroupBuyingMember.objects.filter(
                    group_buying=group_buying, 
                    status='confirmed'
                )
                for member in members:
                    member.cancel()
                
                # 记录操作日志
                AdminLogService.log_action(
                    admin_user=admin_user,
                    action='cancel',
                    module='group_buying',
                    description=f'管理员取消合买: {group_buying.title} - {reason}',
                    target_type='GroupBuying',
                    target_id=str(group_buying.id),
                    target_name=group_buying.title
                )
                
                logger.info(f"管理员取消合买: {group_buying.title}")
                return True, None
                
        except GroupBuying.DoesNotExist:
            return False, "合买不存在"
        except Exception as e:
            logger.error(f"管理员取消合买失败: {e}")
            return False, str(e)


class AdminNotificationService:
    """后台通知服务类"""
    
    @staticmethod
    def create_notification(recipient, title, content, 
                          notification_type='info', priority='normal',
                          related_type='', related_id=''):
        """创建通知"""
        try:
            notification = AdminNotification.objects.create(
                recipient=recipient,
                title=title,
                content=content,
                notification_type=notification_type,
                priority=priority,
                related_type=related_type,
                related_id=related_id
            )
            
            logger.info(f"创建通知: {title} - {recipient.user.username}")
            return notification, None
            
        except Exception as e:
            logger.error(f"创建通知失败: {e}")
            return None, str(e)
    
    @staticmethod
    def get_user_notifications(admin_user, is_read=None, limit=20, offset=0):
        """获取用户通知"""
        try:
            queryset = AdminNotification.objects.filter(recipient=admin_user)
            
            if is_read is not None:
                queryset = queryset.filter(is_read=is_read)
            
            return queryset.order_by('-created_at')[offset:offset + limit]
        except Exception:
            return AdminNotification.objects.none()
    
    @staticmethod
    def mark_notification_read(notification_id, admin_user):
        """标记通知为已读"""
        try:
            notification = AdminNotification.objects.get(
                id=notification_id, 
                recipient=admin_user
            )
            notification.mark_as_read()
            return True, None
        except AdminNotification.DoesNotExist:
            return False, "通知不存在"
        except Exception as e:
            logger.error(f"标记通知已读失败: {e}")
            return False, str(e)
    
    @staticmethod
    def get_unread_count(admin_user):
        """获取未读通知数量"""
        return AdminNotification.objects.filter(
            recipient=admin_user, 
            is_read=False
        ).count()


class AdminDashboardService:
    """后台仪表板服务类"""
    
    @staticmethod
    def get_dashboard_data(admin_user):
        """获取仪表板数据"""
        from django.db import models
        from apps.betting.models import Bet, BetSelection
        from apps.payments.models import Payment, PaymentRecord
        from apps.agents.models import Agent
        from apps.stores.models import Store
        from apps.sms_management.models import SMSConfig, SMSTemplate, SMSSendRecord
        from apps.system_management.models import PaymentChannel, SystemGameplay, ComplaintFeedback
        
        # 基础统计数据
        def safe_count(model_class, **filters):
            try:
                if filters:
                    return model_class.objects.filter(**filters).count()
                else:
                    return model_class.objects.count()
            except Exception:
                return 0
        
        def safe_aggregate(model_class, field, **filters):
            try:
                if filters:
                    return model_class.objects.filter(**filters).aggregate(
                        total=models.Sum(field)
                    )['total'] or Decimal('0')
                else:
                    return model_class.objects.aggregate(
                        total=models.Sum(field)
                    )['total'] or Decimal('0')
            except Exception:
                return Decimal('0')
        
        stats = {
            'users': safe_count(User),
            'group_buyings': safe_count(GroupBuying),
            'active_group_buyings': safe_count(GroupBuying, status='recruiting'),
            'total_amount': safe_aggregate(GroupBuying, 'total_amount'),
            'bets': safe_count(Bet),
            'active_bets': safe_count(Bet, status='active'),
            'payments': safe_count(Payment),
            'successful_payments': safe_count(Payment, status='completed'),
            'agents': safe_count(Agent),
            'stores': safe_count(Store),
            'sms_configs': safe_count(SMSConfig),
            'sms_templates': safe_count(SMSTemplate),
            'sms_sent_today': safe_count(SMSSendRecord, created_at__date=timezone.now().date()),
            'payment_channels': safe_count(PaymentChannel),
            'system_gameplays': safe_count(SystemGameplay),
            'pending_complaints': safe_count(ComplaintFeedback, status='pending'),
        }
        
        # 今日统计
        today = timezone.now().date()
        today_stats = {
            'new_users': safe_count(User, created_at__date=today),
            'new_group_buyings': safe_count(GroupBuying, created_at__date=today),
            'new_bets': safe_count(Bet, created_at__date=today),
            'new_payments': safe_count(Payment, created_at__date=today),
            'sms_sent': safe_count(SMSSendRecord, created_at__date=today),
        }
        
        # 收入统计
        revenue_stats = {
            'total_revenue': safe_aggregate(Payment, 'amount', status='completed'),
            'today_revenue': safe_aggregate(Payment, 'amount', status='completed', created_at__date=today),
            'month_revenue': safe_aggregate(Payment, 'amount', status='completed', created_at__date__gte=today.replace(day=1)),
        }
        
        data = {
            'stats': stats,
            'today_stats': today_stats,
            'revenue_stats': revenue_stats,
            'recent_activities': AdminLogService.get_logs(limit=10),
            'recent_group_buyings': GroupBuyingAdminService.get_group_buying_list(limit=5),
            'recent_bets': AdminDashboardService._get_recent_bets(limit=5),
            'recent_payments': AdminDashboardService._get_recent_payments(limit=5),
            'notifications': AdminNotificationService.get_user_notifications(
                admin_user, is_read=False, limit=5
            ),
            'charts': {
                'group_buying_trend': AdminDashboardService._get_group_buying_trend(),
                'lottery_type_distribution': AdminDashboardService._get_lottery_type_distribution(),
                'user_activity': AdminDashboardService._get_user_activity(),
                'revenue_trend': AdminDashboardService._get_revenue_trend(),
                'bet_trend': AdminDashboardService._get_bet_trend(),
            }
        }
        
        return data
    
    @staticmethod
    def _get_group_buying_trend():
        """获取合买趋势数据"""
        from django.db.models import Count
        from datetime import timedelta
        
        try:
            # 获取最近7天的数据
            end_date = timezone.now().date()
            start_date = end_date - timedelta(days=6)
            
            trend_data = []
            for i in range(7):
                date = start_date + timedelta(days=i)
                count = GroupBuying.objects.filter(
                    created_at__date=date
                ).count()
                trend_data.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'count': count
                })
            
            return trend_data
        except Exception:
            return []
    
    @staticmethod
    def _get_recent_bets(limit=5):
        """获取最近投注"""
        from apps.betting.models import Bet
        
        try:
            bets = Bet.objects.select_related('user').order_by('-created_at')[:limit]
            return [
                {
                    'id': bet.id,
                    'user': bet.user.username if bet.user else '未知用户',
                    'bet_type': bet.bet_type.name if bet.bet_type else '未知类型',
                    'amount': float(bet.amount),
                    'status': bet.get_status_display(),
                    'created_at': bet.created_at.strftime('%Y-%m-%d %H:%M:%S')
                }
                for bet in bets
            ]
        except Exception:
            return []
    
    @staticmethod
    def _get_recent_payments(limit=5):
        """获取最近支付"""
        from apps.payments.models import Payment
        
        try:
            payments = Payment.objects.select_related('user').order_by('-created_at')[:limit]
            return [
                {
                    'id': payment.id,
                    'user': payment.user.username if payment.user else '未知用户',
                    'amount': float(payment.amount),
                    'status': payment.get_status_display(),
                    'payment_method': payment.payment_method.name if payment.payment_method else '未知方式',
                    'created_at': payment.created_at.strftime('%Y-%m-%d %H:%M:%S')
                }
                for payment in payments
            ]
        except Exception:
            return []
    
    @staticmethod
    def _get_revenue_trend():
        """获取收入趋势数据"""
        from django.db.models import Sum
        from apps.payments.models import Payment
        
        try:
            # 获取最近7天的收入数据
            end_date = timezone.now().date()
            start_date = end_date - timedelta(days=6)
            
            trend_data = []
            for i in range(7):
                date = start_date + timedelta(days=i)
                revenue = Payment.objects.filter(
                    status='completed',
                    created_at__date=date
                ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
                
                trend_data.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'revenue': float(revenue)
                })
            
            return trend_data
        except Exception:
            return []
    
    @staticmethod
    def _get_bet_trend():
        """获取投注趋势数据"""
        from django.db.models import Count
        from apps.betting.models import Bet
        
        try:
            # 获取最近7天的投注数据
            end_date = timezone.now().date()
            start_date = end_date - timedelta(days=6)
            
            trend_data = []
            for i in range(7):
                date = start_date + timedelta(days=i)
                count = Bet.objects.filter(created_at__date=date).count()
                trend_data.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'count': count
                })
            
            return trend_data
        except Exception:
            return []
    
    @staticmethod
    def _get_lottery_type_distribution():
        """获取彩票类型分布"""
        from django.db.models import Count
        
        distribution = []
        for lottery_type, _ in GroupBuying.LOTTERY_TYPES:
            count = GroupBuying.objects.filter(lottery_type=lottery_type).count()
            if count > 0:
                distribution.append({
                    'name': lottery_type,
                    'value': count
                })
        
        return distribution
    
    @staticmethod
    def _get_user_activity():
        """获取用户活跃度数据"""
        from django.db.models import Count
        from datetime import timedelta
        
        # 获取最近30天的用户活跃度
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=29)
        
        activity_data = []
        for i in range(30):
            date = start_date + timedelta(days=i)
            count = User.objects.filter(
                last_login__date=date
            ).count()
            activity_data.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })
        
        return activity_data
