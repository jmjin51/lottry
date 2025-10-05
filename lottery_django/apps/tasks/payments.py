"""
支付相关任务
"""
from celery import shared_task
from django.utils import timezone
from apps.payments.services import PaymentService
import logging

logger = logging.getLogger('lottery_django.tasks')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def check_payment_status(self, payment_id):
    """检查支付状态任务"""
    try:
        logger.info(f"开始检查支付状态: {payment_id}")
        
        payment_service = PaymentService()
        result = payment_service.check_payment_status(payment_id)
        
        if result['success']:
            logger.info(f"支付状态检查成功: {result['data']}")
            return {
                'status': 'success',
                'message': '支付状态检查成功',
                'data': result['data']
            }
        else:
            logger.error(f"支付状态检查失败: {result['error_message']}")
            raise Exception(result['error_message'])
            
    except Exception as e:
        logger.error(f"支付状态检查任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_payment_callback(self, payment_id, callback_data):
    """处理支付回调任务"""
    try:
        logger.info(f"开始处理支付回调: {payment_id}")
        
        payment_service = PaymentService()
        result = payment_service.process_callback(payment_id, callback_data)
        
        if result['success']:
            logger.info(f"支付回调处理成功: {result['data']}")
            return {
                'status': 'success',
                'message': '支付回调处理成功',
                'data': result['data']
            }
        else:
            logger.error(f"支付回调处理失败: {result['error_message']}")
            raise Exception(result['error_message'])
            
    except Exception as e:
        logger.error(f"支付回调处理任务异常: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_withdrawal(self, withdrawal_id):
    """处理提现任务"""
    try:
        logger.info(f"开始处理提现: {withdrawal_id}")
        
        from apps.payments.deposit_withdraw_service import WithdrawService
        withdraw_service = WithdrawService()
        result = withdraw_service.process_withdrawal(withdrawal_id)
        
        if result['success']:
            logger.info(f"提现处理成功: {result['data']}")
            return {
                'status': 'success',
                'message': '提现处理成功',
                'data': result['data']
            }
        else:
            logger.error(f"提现处理失败: {result['error_message']}")
            raise Exception(result['error_message'])
            
    except Exception as e:
        logger.error(f"提现处理任务异常: {e}")
        raise self.retry(exc=e)
