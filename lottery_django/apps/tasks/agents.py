"""
代理商相关任务
"""
from celery import shared_task
from django.utils import timezone
from apps.agents.settlement import CommissionSettlementService
from .commission_tasks import process_commission_workflow_task
import logging

logger = logging.getLogger('lottery_django.tasks')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def settle_commissions(self, agent_id=None):
    """结算佣金任务"""
    try:
        logger.info(f"开始结算佣金: {agent_id}")
        
        settlement_service = CommissionSettlementService()
        
        if agent_id:
            # 结算指定代理商的佣金
            result = settlement_service.get_agent_commission_summary(agent_id)
            if result['success']:
                # 获取待结算的佣金记录
                from apps.agents.models import Commission
                pending_commissions = Commission.objects.filter(
                    agent_id=agent_id,
                    status='pending'
                )
                
                if pending_commissions.exists():
                    commission_ids = [str(c.commission_id) for c in pending_commissions]
                    batch_result = settlement_service.batch_settle_commissions(
                        commission_ids, None, '定时结算'
                    )
                    
                    if batch_result['success']:
                        logger.info(f"代理商佣金结算成功: {batch_result['data']}")
                        return {
                            'status': 'success',
                            'message': '代理商佣金结算成功',
                            'data': batch_result['data']
                        }
                    else:
                        raise Exception(batch_result['error_message'])
                else:
                    logger.info("没有待结算的佣金记录")
                    return {
                        'status': 'success',
                        'message': '没有待结算的佣金记录',
                        'data': None
                    }
            else:
                raise Exception(result['error_message'])
        else:
            # 结算所有代理商的佣金
            from datetime import datetime, timedelta
            end_date = timezone.now()
            start_date = end_date - timedelta(days=1)
            
            result = settlement_service.auto_settle_commissions(
                'daily', start_date, end_date
            )
            
            if result['success']:
                logger.info(f"所有代理商佣金结算成功: {result['data']}")
                return {
                    'status': 'success',
                    'message': '所有代理商佣金结算成功',
                    'data': result['data']
                }
            else:
                raise Exception(result['error_message'])
                
    except Exception as e:
        logger.error(f"佣金结算任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def calculate_agent_commission(self, agent_id, commission_data):
    """计算代理商佣金任务"""
    try:
        logger.info(f"开始计算代理商佣金: {agent_id}")
        
        from apps.agents.commission import CommissionCalculator
        calculator = CommissionCalculator()
        
        commission_type = commission_data.get('commission_type')
        base_amount = commission_data.get('base_amount')
        related_id = commission_data.get('related_id')
        
        if commission_type == 'deposit':
            result = calculator.calculate_deposit_commission(
                agent_id, base_amount, related_id
            )
        elif commission_type == 'bet':
            result = calculator.calculate_bet_commission(
                agent_id, base_amount, related_id
            )
        elif commission_type == 'win':
            result = calculator.calculate_win_commission(
                agent_id, base_amount, related_id
            )
        else:
            raise Exception(f"不支持的佣金类型: {commission_type}")
        
        if result['success']:
            logger.info(f"代理商佣金计算成功: {result['data']}")
            return {
                'status': 'success',
                'message': '代理商佣金计算成功',
                'data': result['data']
            }
        else:
            raise Exception(result['error_message'])
            
    except Exception as e:
        logger.error(f"代理商佣金计算任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def update_agent_statistics(self, agent_id):
    """更新代理商统计任务"""
    try:
        logger.info(f"开始更新代理商统计: {agent_id}")
        
        from apps.agents.models import Agent
        agent = Agent.objects.get(agent_id=agent_id)
        
        # 更新团队统计
        from apps.agents.invitations import InvitationService
        invitation_service = InvitationService()
        invitation_service._update_agent_team_stats(agent)
        
        # 更新其他统计信息
        # 这里可以添加更多的统计更新逻辑
        
        logger.info(f"代理商统计更新成功: {agent_id}")
        return {
            'status': 'success',
            'message': '代理商统计更新成功',
            'data': {'agent_id': agent_id}
        }
        
    except Exception as e:
        logger.error(f"代理商统计更新任务异常: {e}")
        raise self.retry(exc=e)
