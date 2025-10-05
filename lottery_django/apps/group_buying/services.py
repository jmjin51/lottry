"""
合买系统服务类
"""
from django.db import transaction
from django.utils import timezone
from django.contrib.auth import get_user_model
from decimal import Decimal
import logging
from .models import GroupBuying, GroupBuyingMember, GroupBuyingOrder, GroupBuyingTicket, GroupBuyingStatistics

User = get_user_model()
logger = logging.getLogger('lottery_django.group_buying')


class GroupBuyingService:
    """合买服务类"""
    
    @staticmethod
    def create_group_buying(creator, data):
        """创建合买"""
        try:
            with transaction.atomic():
                # 创建合买
                group_buying = GroupBuying.objects.create(
                    creator=creator,
                    title=data['title'],
                    description=data.get('description', ''),
                    lottery_type=data['lottery_type'],
                    lottery_period=data['lottery_period'],
                    lottery_date=data['lottery_date'],
                    total_amount=Decimal(str(data['total_amount'])),
                    min_join_amount=Decimal(str(data.get('min_join_amount', 1))),
                    max_join_amount=Decimal(str(data.get('max_join_amount', data['total_amount']))),
                    max_members=data.get('max_members', 10),
                    is_public=data.get('is_public', True),
                    auto_close=data.get('auto_close', True),
                    close_before_minutes=data.get('close_before_minutes', 5)
                )
                
                # 更新用户统计
                GroupBuyingService._update_user_statistics(creator, 'created', group_buying.total_amount)
                
                logger.info(f"用户 {creator.username} 创建合买 {group_buying.id}")
                return group_buying, None
                
        except Exception as e:
            logger.error(f"创建合买失败: {e}")
            return None, str(e)
    
    @staticmethod
    def join_group_buying(user, group_buying_id, amount):
        """参与合买"""
        try:
            with transaction.atomic():
                group_buying = GroupBuying.objects.select_for_update().get(id=group_buying_id)
                
                # 检查是否可以参与
                can_join, message = group_buying.can_join(user, Decimal(str(amount)))
                if not can_join:
                    return None, message
                
                # 检查是否已经参与
                if GroupBuyingMember.objects.filter(group_buying=group_buying, user=user).exists():
                    return None, "您已经参与了这个合买"
                
                # 创建参与记录
                member = GroupBuyingMember.objects.create(
                    group_buying=group_buying,
                    user=user,
                    amount=Decimal(str(amount)),
                    share_ratio=group_buying.get_member_share(Decimal(str(amount)))
                )
                
                # 更新合买状态
                group_buying.current_amount += Decimal(str(amount))
                group_buying.current_members += 1
                
                # 检查是否满员
                if group_buying.is_full():
                    group_buying.status = 'recruited'
                    group_buying.closed_at = timezone.now()
                
                group_buying.save()
                
                # 更新用户统计
                GroupBuyingService._update_user_statistics(user, 'participated', Decimal(str(amount)))
                
                logger.info(f"用户 {user.username} 参与合买 {group_buying.id}，金额 {amount}")
                return member, None
                
        except GroupBuying.DoesNotExist:
            return None, "合买不存在"
        except Exception as e:
            logger.error(f"参与合买失败: {e}")
            return None, str(e)
    
    @staticmethod
    def cancel_group_buying(user, group_buying_id):
        """取消合买"""
        try:
            with transaction.atomic():
                group_buying = GroupBuying.objects.select_for_update().get(id=group_buying_id)
                
                # 检查权限
                if group_buying.creator != user:
                    return False, "只有发起人可以取消合买"
                
                if group_buying.status not in ['recruiting', 'recruited']:
                    return False, "合买状态不允许取消"
                
                # 更新状态
                group_buying.status = 'cancelled'
                group_buying.closed_at = timezone.now()
                group_buying.save()
                
                # 取消所有参与人的订单
                members = GroupBuyingMember.objects.filter(group_buying=group_buying, status='confirmed')
                for member in members:
                    member.cancel()
                
                logger.info(f"用户 {user.username} 取消合买 {group_buying.id}")
                return True, None
                
        except GroupBuying.DoesNotExist:
            return False, "合买不存在"
        except Exception as e:
            logger.error(f"取消合买失败: {e}")
            return False, str(e)
    
    @staticmethod
    def leave_group_buying(user, group_buying_id):
        """退出合买"""
        try:
            with transaction.atomic():
                group_buying = GroupBuying.objects.select_for_update().get(id=group_buying_id)
                
                # 检查是否参与
                try:
                    member = GroupBuyingMember.objects.get(group_buying=group_buying, user=user)
                except GroupBuyingMember.DoesNotExist:
                    return False, "您没有参与这个合买"
                
                if member.status not in ['pending', 'confirmed']:
                    return False, "参与状态不允许退出"
                
                # 更新合买状态
                group_buying.current_amount -= member.amount
                group_buying.current_members -= 1
                
                if group_buying.status == 'recruited':
                    group_buying.status = 'recruiting'
                    group_buying.closed_at = None
                
                group_buying.save()
                
                # 取消参与
                member.cancel()
                
                logger.info(f"用户 {user.username} 退出合买 {group_buying.id}")
                return True, None
                
        except GroupBuying.DoesNotExist:
            return False, "合买不存在"
        except Exception as e:
            logger.error(f"退出合买失败: {e}")
            return False, str(e)
    
    @staticmethod
    def get_user_group_buyings(user, status=None, limit=20, offset=0):
        """获取用户的合买列表"""
        queryset = GroupBuying.objects.filter(creator=user)
        
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-created_at')[offset:offset + limit]
    
    @staticmethod
    def get_user_participations(user, status=None, limit=20, offset=0):
        """获取用户的参与列表"""
        queryset = GroupBuyingMember.objects.filter(user=user).select_related('group_buying')
        
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-joined_at')[offset:offset + limit]
    
    @staticmethod
    def get_public_group_buyings(lottery_type=None, status='recruiting', limit=20, offset=0):
        """获取公开合买列表"""
        queryset = GroupBuying.objects.filter(is_public=True, status=status)
        
        if lottery_type:
            queryset = queryset.filter(lottery_type=lottery_type)
        
        return queryset.order_by('-created_at')[offset:offset + limit]
    
    @staticmethod
    def _update_user_statistics(user, action, amount):
        """更新用户统计"""
        try:
            stats, created = GroupBuyingStatistics.objects.get_or_create(user=user)
            
            if action == 'created':
                stats.created_count += 1
                stats.created_amount += amount
            elif action == 'participated':
                stats.participated_count += 1
                stats.participated_amount += amount
            
            stats.total_count = stats.created_count + stats.participated_count
            stats.total_amount = stats.created_amount + stats.participated_amount
            stats.save()
            
        except Exception as e:
            logger.error(f"更新用户统计失败: {e}")


class GroupBuyingOrderService:
    """合买订单服务类"""
    
    @staticmethod
    def create_order(member, payment_method='balance'):
        """创建订单"""
        try:
            with transaction.atomic():
                # 生成订单号
                order = GroupBuyingOrder.objects.create(
                    group_buying=member.group_buying,
                    member=member,
                    amount=member.amount,
                    payment_method=payment_method
                )
                
                # 生成订单号
                order.order_no = order.generate_order_no()
                order.save()
                
                logger.info(f"创建合买订单 {order.order_no}")
                return order, None
                
        except Exception as e:
            logger.error(f"创建订单失败: {e}")
            return None, str(e)
    
    @staticmethod
    def pay_order(order_no, payment_no=None):
        """支付订单"""
        try:
            with transaction.atomic():
                order = GroupBuyingOrder.objects.select_for_update().get(order_no=order_no)
                
                if order.status != 'pending':
                    return False, "订单状态不允许支付"
                
                # 更新订单状态
                order.status = 'paid'
                order.payment_time = timezone.now()
                if payment_no:
                    order.payment_no = payment_no
                order.save()
                
                # 确认参与
                order.member.confirm()
                
                logger.info(f"订单 {order_no} 支付成功")
                return True, None
                
        except GroupBuyingOrder.DoesNotExist:
            return False, "订单不存在"
        except Exception as e:
            logger.error(f"支付订单失败: {e}")
            return False, str(e)
    
    @staticmethod
    def cancel_order(order_no):
        """取消订单"""
        try:
            with transaction.atomic():
                order = GroupBuyingOrder.objects.select_for_update().get(order_no=order_no)
                
                if order.status not in ['pending', 'paid']:
                    return False, "订单状态不允许取消"
                
                # 更新订单状态
                order.status = 'cancelled'
                order.save()
                
                # 取消参与
                order.member.cancel()
                
                logger.info(f"订单 {order_no} 已取消")
                return True, None
                
        except GroupBuyingOrder.DoesNotExist:
            return False, "订单不存在"
        except Exception as e:
            logger.error(f"取消订单失败: {e}")
            return False, str(e)


class GroupBuyingTicketService:
    """合买彩票服务类"""
    
    @staticmethod
    def create_tickets(group_buying, tickets_data):
        """创建彩票"""
        try:
            with transaction.atomic():
                tickets = []
                for ticket_data in tickets_data:
                    ticket = GroupBuyingTicket.objects.create(
                        group_buying=group_buying,
                        ticket_no=ticket_data['ticket_no'],
                        ticket_type=ticket_data['ticket_type'],
                        ticket_content=ticket_data['ticket_content'],
                        ticket_amount=Decimal(str(ticket_data['ticket_amount']))
                    )
                    tickets.append(ticket)
                
                logger.info(f"为合买 {group_buying.id} 创建了 {len(tickets)} 张彩票")
                return tickets, None
                
        except Exception as e:
            logger.error(f"创建彩票失败: {e}")
            return None, str(e)
    
    @staticmethod
    def update_ticket_results(group_buying_id, results_data):
        """更新彩票结果"""
        try:
            with transaction.atomic():
                group_buying = GroupBuying.objects.select_for_update().get(id=group_buying_id)
                
                total_winning = Decimal('0')
                tickets = GroupBuyingTicket.objects.filter(group_buying=group_buying)
                
                for ticket in tickets:
                    ticket_no = ticket.ticket_no
                    if ticket_no in results_data:
                        result = results_data[ticket_no]
                        ticket.status = 'winning' if result['winning'] else 'losing'
                        ticket.winning_amount = Decimal(str(result.get('winning_amount', 0)))
                        ticket.bonus_amount = Decimal(str(result.get('bonus_amount', 0)))
                        ticket.save()
                        
                        if result['winning']:
                            total_winning += ticket.winning_amount
                
                # 更新合买中奖信息
                group_buying.winning_amount = total_winning
                group_buying.status = 'completed'
                group_buying.save()
                
                # 分配奖金
                GroupBuyingTicketService._distribute_winnings(group_buying)
                
                logger.info(f"合买 {group_buying_id} 开奖完成，总中奖金额 {total_winning}")
                return True, None
                
        except GroupBuying.DoesNotExist:
            return False, "合买不存在"
        except Exception as e:
            logger.error(f"更新彩票结果失败: {e}")
            return False, str(e)
    
    @staticmethod
    def _distribute_winnings(group_buying):
        """分配奖金"""
        try:
            if group_buying.winning_amount <= 0:
                return
            
            # 计算发起人奖金
            creator_share = group_buying.get_creator_share()
            creator_winning = group_buying.winning_amount * creator_share
            group_buying.creator_winning = creator_winning
            
            # 计算参与人奖金
            members_winning = group_buying.winning_amount - creator_winning
            group_buying.members_winning = members_winning
            
            group_buying.save()
            
            # 更新参与人奖金
            members = GroupBuyingMember.objects.filter(
                group_buying=group_buying, 
                status='confirmed'
            )
            
            for member in members:
                member.winning_amount = members_winning * member.share_ratio
                member.bonus_amount = member.winning_amount
                member.save()
                
                # 更新用户统计
                GroupBuyingService._update_user_statistics(member.user, 'winning', member.winning_amount)
            
            logger.info(f"合买 {group_buying.id} 奖金分配完成")
            
        except Exception as e:
            logger.error(f"分配奖金失败: {e}")
    
    @staticmethod
    def create_group_buying_with_commission(creator, data):
        """创建带佣金的合买"""
        try:
            with transaction.atomic():
                # 验证佣金比例
                commission_rate = Decimal(str(data.get('commission_rate', '0.05')))
                if commission_rate < Decimal('0.01') or commission_rate > Decimal('0.10'):
                    raise ValueError("佣金比例必须在1%-10%之间")
                
                # 创建合买
                group_buying = GroupBuying.objects.create(
                    creator=creator,
                    title=data['title'],
                    description=data.get('description', ''),
                    lottery_type=data['lottery_type'],
                    lottery_period=data['lottery_period'],
                    lottery_date=data['lottery_date'],
                    total_amount=Decimal(str(data['total_amount'])),
                    min_join_amount=Decimal(str(data.get('min_join_amount', 1))),
                    max_join_amount=Decimal(str(data.get('max_join_amount', data['total_amount']))),
                    max_members=data.get('max_members', 10),
                    commission_rate=commission_rate,
                    is_public=data.get('is_public', True),
                    auto_close=data.get('auto_close', True),
                    close_before_minutes=data.get('close_before_minutes', 5)
                )
                
                # 更新用户统计
                GroupBuyingService._update_user_statistics(creator, 'created', group_buying.total_amount)
                
                logger.info(f"用户 {creator.username} 创建带佣金的合买 {group_buying.id}，佣金比例 {commission_rate*100}%")
                return group_buying, None
                
        except Exception as e:
            logger.error(f"创建带佣金的合买失败: {e}")
            return None, str(e)
    
    @staticmethod
    def calculate_group_buying_commission(group_buying_id, winning_amount):
        """计算合买佣金"""
        try:
            from apps.agents.commission import CommissionRule, CommissionType
            
            group_buying = GroupBuying.objects.get(id=group_buying_id)
            winning_amount = Decimal(str(winning_amount))
            
            if winning_amount <= 0:
                raise ValueError("中奖金额必须大于0")
            
            # 使用CommissionRule计算佣金
            # 创建模拟的Agent对象
            class MockAgentLevel:
                def __init__(self):
                    self.name = "Test Level"
                    self.deposit_commission_rate = Decimal('0.0100')
                    self.bet_commission_rate = Decimal('0.0050')
                    self.win_commission_rate = Decimal('0.0200')
            
            class MockAgent:
                def __init__(self, user):
                    self.agent_id = user.id
                    self.agent_name = user.username
                    self.agent_level = MockAgentLevel()
                
                def is_active(self):
                    return True
            
            mock_agent = MockAgent(group_buying.creator)
            commission_rule = CommissionRule(mock_agent)
            
            # 计算佣金
            commission_result = commission_rule.calculate_commission(
                CommissionType.GROUP_BUYING_COMMISSION,
                winning_amount,
                str(group_buying.id),
                'group_buying'
            )
            
            if commission_result['success']:
                # 更新合买记录的中奖金额
                group_buying.winning_amount = winning_amount
                group_buying.creator_winning = winning_amount - commission_result['data']['commission_amount']
                group_buying.members_winning = commission_result['data']['commission_amount']
                group_buying.save()
                
                logger.info(f"合买佣金计算成功: {group_buying.id}, 佣金{commission_result['data']['commission_amount']}")
                
                return {
                    'success': True,
                    'data': {
                        'group_buying': group_buying,
                        'winning_amount': float(winning_amount),
                        'creator_commission': float(commission_result['data']['commission_amount']),
                        'creator_net_amount': float(winning_amount - commission_result['data']['commission_amount']),
                        'commission_rate': float(group_buying.commission_rate)
                    },
                    'message': '合买佣金计算成功'
                }
            else:
                raise ValueError(commission_result['error_message'])
            
        except Exception as e:
            logger.error(f"计算合买佣金失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': '计算合买佣金失败'
            }
    
    @staticmethod
    def distribute_group_buying_winnings_with_commission(group_buying_id, winning_amount):
        """分配合买奖金（含佣金扣除）"""
        try:
            with transaction.atomic():
                group_buying = GroupBuying.objects.select_for_update().get(id=group_buying_id)
                winning_amount = Decimal(str(winning_amount))
                
                if winning_amount <= 0:
                    raise ValueError("中奖金额必须大于0")
                
                # 计算佣金
                commission_rate = group_buying.commission_rate
                creator_commission = winning_amount * commission_rate
                creator_commission = creator_commission.quantize(Decimal('0.01'))
                
                # 计算平台佣金（从发起者佣金中扣除）
                platform_commission_rate = Decimal('0.10')  # 10%平台佣金
                platform_commission = creator_commission * platform_commission_rate
                platform_commission = platform_commission.quantize(Decimal('0.01'))
                
                # 实际给发起者的佣金
                actual_creator_commission = creator_commission - platform_commission
                
                # 发起人实际获得金额
                creator_net_amount = winning_amount - creator_commission
                
                # 更新合买记录
                group_buying.winning_amount = winning_amount
                group_buying.creator_winning = creator_net_amount
                group_buying.members_winning = creator_commission
                group_buying.save()
                
                # 分配奖金给参与人
                members = GroupBuyingMember.objects.filter(group_buying=group_buying)
                for member in members:
                    member_share = member.share_ratio
                    member_winning = creator_commission * member_share
                    member_winning = member_winning.quantize(Decimal('0.01'))
                    
                    member.winning_amount = member_winning
                    member.save()
                
                logger.info(f"合买奖金分配完成: {group_buying.id}, 总奖金{winning_amount}, 发起者获得{creator_net_amount}, 佣金{actual_creator_commission}, 平台佣金{platform_commission}")
                
                return {
                    'success': True,
                    'data': {
                        'group_buying': group_buying,
                        'winning_amount': float(winning_amount),
                        'creator_net_amount': float(creator_net_amount),
                        'creator_commission': float(actual_creator_commission),
                        'platform_commission': float(platform_commission),
                        'total_commission': float(creator_commission)
                    },
                    'message': '奖金分配成功'
                }
                
        except Exception as e:
            logger.error(f"分配合买奖金失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': '分配合买奖金失败'
            }
    
    @staticmethod
    def create_group_buying_with_commission(creator, data):
        """创建带佣金的合买"""
        try:
            with transaction.atomic():
                # 验证佣金比例
                commission_rate = Decimal(str(data.get('commission_rate', '0.05')))
                if commission_rate < Decimal('0.01') or commission_rate > Decimal('0.10'):
                    raise ValueError("佣金比例必须在1%-10%之间")
                
                # 创建合买
                group_buying = GroupBuying.objects.create(
                    creator=creator,
                    title=data['title'],
                    description=data.get('description', ''),
                    lottery_type=data['lottery_type'],
                    lottery_period=data['lottery_period'],
                    lottery_date=data['lottery_date'],
                    total_amount=Decimal(str(data['total_amount'])),
                    min_join_amount=Decimal(str(data.get('min_join_amount', 1))),
                    max_join_amount=Decimal(str(data.get('max_join_amount', data['total_amount']))),
                    max_members=data.get('max_members', 10),
                    commission_rate=commission_rate,
                    is_public=data.get('is_public', True),
                    auto_close=data.get('auto_close', True),
                    close_before_minutes=data.get('close_before_minutes', 5)
                )
                
                # 更新用户统计
                GroupBuyingService._update_user_statistics(creator, 'created', group_buying.total_amount)
                
                logger.info(f"用户 {creator.username} 创建带佣金的合买 {group_buying.id}，佣金比例 {commission_rate*100}%")
                return group_buying, None
                
        except Exception as e:
            logger.error(f"创建带佣金的合买失败: {e}")
            return None, str(e)
    
    @staticmethod
    def calculate_group_buying_commission(group_buying_id, winning_amount):
        """计算合买佣金"""
        try:
            from apps.agents.commission import CommissionRule, CommissionType
            
            group_buying = GroupBuying.objects.get(id=group_buying_id)
            winning_amount = Decimal(str(winning_amount))
            
            if winning_amount <= 0:
                raise ValueError("中奖金额必须大于0")
            
            # 使用CommissionRule计算佣金
            # 创建模拟的Agent对象
            class MockAgentLevel:
                def __init__(self):
                    self.name = "Test Level"
                    self.deposit_commission_rate = Decimal('0.0100')
                    self.bet_commission_rate = Decimal('0.0050')
                    self.win_commission_rate = Decimal('0.0200')
            
            class MockAgent:
                def __init__(self, user):
                    self.agent_id = user.id
                    self.agent_name = user.username
                    self.agent_level = MockAgentLevel()
                
                def is_active(self):
                    return True
            
            mock_agent = MockAgent(group_buying.creator)
            commission_rule = CommissionRule(mock_agent)
            
            # 计算佣金
            commission_result = commission_rule.calculate_commission(
                CommissionType.GROUP_BUYING_COMMISSION,
                winning_amount,
                str(group_buying.id),
                'group_buying'
            )
            
            if commission_result['success']:
                # 更新合买记录的中奖金额
                group_buying.winning_amount = winning_amount
                group_buying.creator_winning = winning_amount - commission_result['data']['commission_amount']
                group_buying.members_winning = commission_result['data']['commission_amount']
                group_buying.save()
                
                logger.info(f"合买佣金计算成功: {group_buying.id}, 佣金{commission_result['data']['commission_amount']}")
                
                return {
                    'success': True,
                    'data': {
                        'group_buying': group_buying,
                        'winning_amount': float(winning_amount),
                        'creator_commission': float(commission_result['data']['commission_amount']),
                        'creator_net_amount': float(winning_amount - commission_result['data']['commission_amount']),
                        'commission_rate': float(group_buying.commission_rate)
                    },
                    'message': '合买佣金计算成功'
                }
            else:
                raise ValueError(commission_result['error_message'])
            
        except Exception as e:
            logger.error(f"计算合买佣金失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': '计算合买佣金失败'
            }
    
    @staticmethod
    def distribute_group_buying_winnings_with_commission(group_buying_id, winning_amount):
        """分配合买奖金（含佣金扣除）"""
        try:
            with transaction.atomic():
                group_buying = GroupBuying.objects.select_for_update().get(id=group_buying_id)
                winning_amount = Decimal(str(winning_amount))
                
                if winning_amount <= 0:
                    raise ValueError("中奖金额必须大于0")
                
                # 计算佣金
                commission_rate = group_buying.commission_rate
                creator_commission = winning_amount * commission_rate
                creator_commission = creator_commission.quantize(Decimal('0.01'))
                
                # 计算平台佣金（从发起者佣金中扣除）
                platform_commission_rate = Decimal('0.10')  # 10%平台佣金
                platform_commission = creator_commission * platform_commission_rate
                platform_commission = platform_commission.quantize(Decimal('0.01'))
                
                # 实际给发起者的佣金
                actual_creator_commission = creator_commission - platform_commission
                
                # 发起人实际获得金额
                creator_net_amount = winning_amount - creator_commission
                
                # 更新合买记录
                group_buying.winning_amount = winning_amount
                group_buying.creator_winning = creator_net_amount
                group_buying.members_winning = creator_commission
                group_buying.save()
                
                # 分配奖金给参与人
                members = GroupBuyingMember.objects.filter(group_buying=group_buying)
                for member in members:
                    member_share = member.share_ratio
                    member_winning = creator_commission * member_share
                    member_winning = member_winning.quantize(Decimal('0.01'))
                    
                    member.winning_amount = member_winning
                    member.save()
                
                logger.info(f"合买奖金分配完成: {group_buying.id}, 总奖金{winning_amount}, 发起者获得{creator_net_amount}, 佣金{actual_creator_commission}, 平台佣金{platform_commission}")
                
                return {
                    'success': True,
                    'data': {
                        'group_buying': group_buying,
                        'winning_amount': float(winning_amount),
                        'creator_net_amount': float(creator_net_amount),
                        'creator_commission': float(actual_creator_commission),
                        'platform_commission': float(platform_commission),
                        'total_commission': float(creator_commission)
                    },
                    'message': '奖金分配成功'
                }
                
        except Exception as e:
            logger.error(f"分配合买奖金失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': '分配合买奖金失败'
            }