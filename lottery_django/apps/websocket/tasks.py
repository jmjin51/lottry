"""
WebSocket推送任务
"""
import logging
from celery import shared_task
from django.utils import timezone
from typing import Dict, List, Any, Optional

from .services import websocket_push_service, realtime_data_service
from .monitoring import websocket_monitoring_service

logger = logging.getLogger('lottery_django.websocket')


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def push_lottery_result_task(self, lottery_type: str, draw_number: str, 
                           results: Dict[str, Any], target_users: Optional[List[int]] = None):
    """推送彩票开奖结果任务"""
    try:
        logger.info(f"开始推送彩票开奖结果: {lottery_type} - {draw_number}")
        
        # 这里需要异步调用，但在Celery任务中我们需要使用同步方式
        # 实际项目中应该使用Django Channels的同步调用
        import asyncio
        
        async def _push():
            await websocket_push_service.push_lottery_result(
                lottery_type, draw_number, results, target_users
            )
        
        # 运行异步任务
        asyncio.run(_push())
        
        logger.info(f"彩票开奖结果推送完成: {lottery_type} - {draw_number}")
        
        return {
            'status': 'success',
            'message': '彩票开奖结果推送成功',
            'data': {
                'lottery_type': lottery_type,
                'draw_number': draw_number,
                'target_users_count': len(target_users) if target_users else 0
            }
        }
        
    except Exception as e:
        logger.error(f"推送彩票开奖结果失败: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def push_betting_status_task(self, bet_id: int, user_id: int, status: str, 
                          details: Optional[Dict[str, Any]] = None):
    """推送投注状态任务"""
    try:
        logger.info(f"开始推送投注状态: {bet_id} - {status}")
        
        import asyncio
        
        async def _push():
            await websocket_push_service.push_betting_status(
                bet_id, user_id, status, details
            )
        
        asyncio.run(_push())
        
        logger.info(f"投注状态推送完成: {bet_id} - {status}")
        
        return {
            'status': 'success',
            'message': '投注状态推送成功',
            'data': {
                'bet_id': bet_id,
                'user_id': user_id,
                'status': status
            }
        }
        
    except Exception as e:
        logger.error(f"推送投注状态失败: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def push_score_update_task(self, match_id: int, home_score: int, away_score: int, 
                         match_status: str, target_users: Optional[List[int]] = None):
    """推送比分更新任务"""
    try:
        logger.info(f"开始推送比分更新: {match_id} - {home_score}:{away_score}")
        
        import asyncio
        
        async def _push():
            await websocket_push_service.push_score_update(
                match_id, home_score, away_score, match_status, target_users
            )
        
        asyncio.run(_push())
        
        logger.info(f"比分更新推送完成: {match_id} - {home_score}:{away_score}")
        
        return {
            'status': 'success',
            'message': '比分更新推送成功',
            'data': {
                'match_id': match_id,
                'home_score': home_score,
                'away_score': away_score,
                'match_status': match_status,
                'target_users_count': len(target_users) if target_users else 0
            }
        }
        
    except Exception as e:
        logger.error(f"推送比分更新失败: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def push_system_notification_task(self, title: str, content: str, 
                                notification_type: str = 'info',
                                target_users: Optional[List[int]] = None,
                                priority: int = 2):
    """推送系统通知任务"""
    try:
        logger.info(f"开始推送系统通知: {title}")
        
        import asyncio
        from .pushers import PushPriority
        
        async def _push():
            await websocket_push_service.push_system_notification(
                title, content, notification_type, target_users, 
                PushPriority(priority)
            )
        
        asyncio.run(_push())
        
        logger.info(f"系统通知推送完成: {title}")
        
        return {
            'status': 'success',
            'message': '系统通知推送成功',
            'data': {
                'title': title,
                'type': notification_type,
                'target_users_count': len(target_users) if target_users else 0
            }
        }
        
    except Exception as e:
        logger.error(f"推送系统通知失败: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def push_balance_update_task(self, user_id: int, balance_change: float, 
                           new_balance: float, reason: str):
    """推送余额更新任务"""
    try:
        logger.info(f"开始推送余额更新: 用户{user_id} - {balance_change}")
        
        import asyncio
        
        async def _push():
            await websocket_push_service.push_balance_update(
                user_id, balance_change, new_balance, reason
            )
        
        asyncio.run(_push())
        
        logger.info(f"余额更新推送完成: 用户{user_id} - {balance_change}")
        
        return {
            'status': 'success',
            'message': '余额更新推送成功',
            'data': {
                'user_id': user_id,
                'balance_change': balance_change,
                'new_balance': new_balance,
                'reason': reason
            }
        }
        
    except Exception as e:
        logger.error(f"推送余额更新失败: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def push_odds_update_task(self, match_id: int, market_type: str, 
                        odds: Dict[str, float], target_users: Optional[List[int]] = None):
    """推送赔率更新任务"""
    try:
        logger.info(f"开始推送赔率更新: 比赛{match_id} - {market_type}")
        
        import asyncio
        
        async def _push():
            await websocket_push_service.push_odds_update(
                match_id, market_type, odds, target_users
            )
        
        asyncio.run(_push())
        
        logger.info(f"赔率更新推送完成: 比赛{match_id} - {market_type}")
        
        return {
            'status': 'success',
            'message': '赔率更新推送成功',
            'data': {
                'match_id': match_id,
                'market_type': market_type,
                'odds': odds,
                'target_users_count': len(target_users) if target_users else 0
            }
        }
        
    except Exception as e:
        logger.error(f"推送赔率更新失败: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def batch_push_notifications_task(self, notifications: List[Dict[str, Any]]):
    """批量推送通知任务"""
    try:
        logger.info(f"开始批量推送通知: {len(notifications)} 条")
        
        import asyncio
        
        async def _push():
            await websocket_push_service.push_batch_notifications(notifications)
        
        asyncio.run(_push())
        
        logger.info(f"批量通知推送完成: {len(notifications)} 条")
        
        return {
            'status': 'success',
            'message': '批量通知推送成功',
            'data': {
                'notifications_count': len(notifications)
            }
        }
        
    except Exception as e:
        logger.error(f"批量推送通知失败: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def handle_lottery_draw_task(self, lottery_type: str, draw_number: str, 
                           results: Dict[str, Any]):
    """处理彩票开奖任务"""
    try:
        logger.info(f"开始处理彩票开奖: {lottery_type} - {draw_number}")
        
        import asyncio
        
        async def _handle():
            await realtime_data_service.handle_lottery_draw(
                lottery_type, draw_number, results
            )
        
        asyncio.run(_handle())
        
        logger.info(f"彩票开奖处理完成: {lottery_type} - {draw_number}")
        
        return {
            'status': 'success',
            'message': '彩票开奖处理成功',
            'data': {
                'lottery_type': lottery_type,
                'draw_number': draw_number,
                'results': results
            }
        }
        
    except Exception as e:
        logger.error(f"处理彩票开奖失败: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def handle_bet_status_change_task(self, bet_id: int, status: str, 
                                details: Optional[Dict[str, Any]] = None):
    """处理投注状态变化任务"""
    try:
        logger.info(f"开始处理投注状态变化: {bet_id} - {status}")
        
        import asyncio
        
        async def _handle():
            await realtime_data_service.handle_bet_status_change(
                bet_id, status, details
            )
        
        asyncio.run(_handle())
        
        logger.info(f"投注状态变化处理完成: {bet_id} - {status}")
        
        return {
            'status': 'success',
            'message': '投注状态变化处理成功',
            'data': {
                'bet_id': bet_id,
                'status': status,
                'details': details
            }
        }
        
    except Exception as e:
        logger.error(f"处理投注状态变化失败: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def handle_match_score_update_task(self, match_id: int, home_score: int, 
                                 away_score: int, match_status: str):
    """处理比赛比分更新任务"""
    try:
        logger.info(f"开始处理比赛比分更新: {match_id} - {home_score}:{away_score}")
        
        import asyncio
        
        async def _handle():
            await realtime_data_service.handle_match_score_update(
                match_id, home_score, away_score, match_status
            )
        
        asyncio.run(_handle())
        
        logger.info(f"比赛比分更新处理完成: {match_id} - {home_score}:{away_score}")
        
        return {
            'status': 'success',
            'message': '比赛比分更新处理成功',
            'data': {
                'match_id': match_id,
                'home_score': home_score,
                'away_score': away_score,
                'match_status': match_status
            }
        }
        
    except Exception as e:
        logger.error(f"处理比赛比分更新失败: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_system_alert_task(self, title: str, content: str, 
                         alert_type: str = 'warning',
                         target_users: Optional[List[int]] = None):
    """发送系统告警任务"""
    try:
        logger.info(f"开始发送系统告警: {title}")
        
        import asyncio
        
        async def _send():
            await realtime_data_service.send_system_alert(
                title, content, alert_type, target_users
            )
        
        asyncio.run(_send())
        
        logger.info(f"系统告警发送完成: {title}")
        
        return {
            'status': 'success',
            'message': '系统告警发送成功',
            'data': {
                'title': title,
                'type': alert_type,
                'target_users_count': len(target_users) if target_users else 0
            }
        }
        
    except Exception as e:
        logger.error(f"发送系统告警失败: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def websocket_monitoring_task(self):
    """WebSocket监控任务"""
    try:
        logger.info("开始WebSocket监控任务")
        
        import asyncio
        
        async def _monitor():
            # 启动监控服务
            await websocket_monitoring_service.start()
            
            # 获取监控报告
            report = websocket_monitoring_service.get_comprehensive_report(1)  # 1小时报告
            
            logger.info(f"WebSocket监控报告: {report}")
        
        asyncio.run(_monitor())
        
        logger.info("WebSocket监控任务完成")
        
        return {
            'status': 'success',
            'message': 'WebSocket监控任务成功',
            'data': {
                'timestamp': timezone.now().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"WebSocket监控任务失败: {e}")
        raise self.retry(exc=e)
