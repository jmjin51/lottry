"""
WebSocket推送服务
"""
import logging
from typing import Dict, List, Any, Optional
from django.utils import timezone
from django.db import transaction
from django.contrib.auth import get_user_model

from .pushers import push_manager, PushPriority, PushType
from apps.sports.models import FootballMatch, BasketballMatch
from apps.betting.models import Bet, Order
from apps.users.models import User

User = get_user_model()
logger = logging.getLogger('lottery_django.websocket')


class WebSocketPushService:
    """WebSocket推送服务"""
    
    def __init__(self):
        self.push_manager = push_manager
    
    async def start(self):
        """启动推送服务"""
        await self.push_manager.start()
        logger.info("WebSocket推送服务已启动")
    
    async def stop(self):
        """停止推送服务"""
        await self.push_manager.stop()
        logger.info("WebSocket推送服务已停止")
    
    # 彩票相关推送
    async def push_lottery_result(self, lottery_type: str, draw_number: str, 
                                results: Dict[str, Any], target_users: Optional[List[int]] = None):
        """推送彩票开奖结果"""
        try:
            lottery_pusher = self.push_manager.get_pusher('lottery')
            if lottery_pusher:
                await lottery_pusher.push_lottery_result(
                    lottery_type, draw_number, results, target_users
                )
                logger.info(f"彩票开奖结果推送成功: {lottery_type} - {draw_number}")
            else:
                logger.error("彩票推送器未找到")
        except Exception as e:
            logger.error(f"推送彩票开奖结果失败: {e}")
    
    async def push_lottery_status(self, lottery_type: str, status: str, 
                                target_users: Optional[List[int]] = None):
        """推送彩票状态更新"""
        try:
            lottery_pusher = self.push_manager.get_pusher('lottery')
            if lottery_pusher:
                await lottery_pusher.push_lottery_status(
                    lottery_type, status, target_users
                )
                logger.info(f"彩票状态推送成功: {lottery_type} - {status}")
            else:
                logger.error("彩票推送器未找到")
        except Exception as e:
            logger.error(f"推送彩票状态失败: {e}")
    
    # 投注相关推送
    async def push_betting_status(self, bet_id: int, user_id: int, 
                                status: str, details: Optional[Dict[str, Any]] = None):
        """推送投注状态更新"""
        try:
            betting_pusher = self.push_manager.get_pusher('betting')
            if betting_pusher:
                await betting_pusher.push_betting_status(
                    bet_id, user_id, status, details
                )
                logger.info(f"投注状态推送成功: {bet_id} - {status}")
            else:
                logger.error("投注推送器未找到")
        except Exception as e:
            logger.error(f"推送投注状态失败: {e}")
    
    async def push_balance_update(self, user_id: int, balance_change: float, 
                                new_balance: float, reason: str):
        """推送余额更新"""
        try:
            betting_pusher = self.push_manager.get_pusher('betting')
            if betting_pusher:
                await betting_pusher.push_balance_update(
                    user_id, balance_change, new_balance, reason
                )
                logger.info(f"余额更新推送成功: 用户{user_id} - {balance_change}")
            else:
                logger.error("投注推送器未找到")
        except Exception as e:
            logger.error(f"推送余额更新失败: {e}")
    
    async def push_odds_update(self, match_id: int, market_type: str, 
                             odds: Dict[str, float], target_users: Optional[List[int]] = None):
        """推送赔率更新"""
        try:
            betting_pusher = self.push_manager.get_pusher('betting')
            if betting_pusher:
                await betting_pusher.push_odds_update(
                    match_id, market_type, odds, target_users
                )
                logger.info(f"赔率更新推送成功: 比赛{match_id} - {market_type}")
            else:
                logger.error("投注推送器未找到")
        except Exception as e:
            logger.error(f"推送赔率更新失败: {e}")
    
    # 体育数据相关推送
    async def push_score_update(self, match_id: int, home_score: int, 
                              away_score: int, match_status: str,
                              target_users: Optional[List[int]] = None):
        """推送比分更新"""
        try:
            sports_pusher = self.push_manager.get_pusher('sports')
            if sports_pusher:
                await sports_pusher.push_score_update(
                    match_id, home_score, away_score, match_status, target_users
                )
                logger.info(f"比分更新推送成功: 比赛{match_id} - {home_score}:{away_score}")
            else:
                logger.error("体育推送器未找到")
        except Exception as e:
            logger.error(f"推送比分更新失败: {e}")
    
    async def push_match_status(self, match_id: int, status: str, 
                              target_users: Optional[List[int]] = None):
        """推送比赛状态更新"""
        try:
            sports_pusher = self.push_manager.get_pusher('sports')
            if sports_pusher:
                await sports_pusher.push_match_status(
                    match_id, status, target_users
                )
                logger.info(f"比赛状态推送成功: 比赛{match_id} - {status}")
            else:
                logger.error("体育推送器未找到")
        except Exception as e:
            logger.error(f"推送比赛状态失败: {e}")
    
    # 通知相关推送
    async def push_system_notification(self, title: str, content: str, 
                                    notification_type: str = 'info',
                                    target_users: Optional[List[int]] = None,
                                    priority: PushPriority = PushPriority.NORMAL):
        """推送系统通知"""
        try:
            notification_pusher = self.push_manager.get_pusher('notification')
            if notification_pusher:
                await notification_pusher.push_system_notification(
                    title, content, notification_type, target_users, priority
                )
                logger.info(f"系统通知推送成功: {title}")
            else:
                logger.error("通知推送器未找到")
        except Exception as e:
            logger.error(f"推送系统通知失败: {e}")
    
    async def push_user_message(self, user_id: int, title: str, content: str, 
                              message_type: str = 'info'):
        """推送用户消息"""
        try:
            notification_pusher = self.push_manager.get_pusher('notification')
            if notification_pusher:
                await notification_pusher.push_user_message(
                    user_id, title, content, message_type
                )
                logger.info(f"用户消息推送成功: 用户{user_id} - {title}")
            else:
                logger.error("通知推送器未找到")
        except Exception as e:
            logger.error(f"推送用户消息失败: {e}")
    
    async def push_broadcast_message(self, title: str, content: str, 
                                   message_type: str = 'info',
                                   priority: PushPriority = PushPriority.NORMAL):
        """推送广播消息"""
        try:
            notification_pusher = self.push_manager.get_pusher('notification')
            if notification_pusher:
                await notification_pusher.push_broadcast_message(
                    title, content, message_type, priority
                )
                logger.info(f"广播消息推送成功: {title}")
            else:
                logger.error("通知推送器未找到")
        except Exception as e:
            logger.error(f"推送广播消息失败: {e}")
    
    # 批量推送
    async def push_batch_notifications(self, notifications: List[Dict[str, Any]]):
        """批量推送通知"""
        try:
            for notification in notifications:
                title = notification.get('title', '')
                content = notification.get('content', '')
                notification_type = notification.get('type', 'info')
                target_users = notification.get('target_users')
                priority = PushPriority(notification.get('priority', 2))
                
                await self.push_system_notification(
                    title, content, notification_type, target_users, priority
                )
            
            logger.info(f"批量通知推送成功: {len(notifications)} 条")
        except Exception as e:
            logger.error(f"批量推送通知失败: {e}")
    
    # 获取统计信息
    def get_push_stats(self) -> Dict[str, Any]:
        """获取推送统计信息"""
        return self.push_manager.get_all_stats()


class RealTimeDataService:
    """实时数据服务"""
    
    def __init__(self):
        self.push_service = WebSocketPushService()
    
    async def start(self):
        """启动实时数据服务"""
        await self.push_service.start()
        logger.info("实时数据服务已启动")
    
    async def stop(self):
        """停止实时数据服务"""
        await self.push_service.stop()
        logger.info("实时数据服务已停止")
    
    # 彩票实时数据
    async def handle_lottery_draw(self, lottery_type: str, draw_number: str, 
                                results: Dict[str, Any]):
        """处理彩票开奖"""
        try:
            # 获取所有在线用户
            target_users = await self._get_online_users()
            
            # 推送开奖结果
            await self.push_service.push_lottery_result(
                lottery_type, draw_number, results, target_users
            )
            
            # 推送状态更新
            await self.push_service.push_lottery_status(
                lottery_type, 'drawn', target_users
            )
            
            logger.info(f"彩票开奖处理完成: {lottery_type} - {draw_number}")
            
        except Exception as e:
            logger.error(f"处理彩票开奖失败: {e}")
    
    # 投注实时数据
    async def handle_bet_status_change(self, bet_id: int, status: str, 
                                     details: Optional[Dict[str, Any]] = None):
        """处理投注状态变化"""
        try:
            # 获取投注信息
            bet = await self._get_bet_info(bet_id)
            if not bet:
                logger.error(f"投注信息未找到: {bet_id}")
                return
            
            # 推送状态更新
            await self.push_service.push_betting_status(
                bet_id, bet.user_id, status, details
            )
            
            # 如果是结算状态，推送余额更新
            if status in ['won', 'lost', 'refunded']:
                await self._handle_bet_settlement(bet, status, details)
            
            logger.info(f"投注状态变化处理完成: {bet_id} - {status}")
            
        except Exception as e:
            logger.error(f"处理投注状态变化失败: {e}")
    
    # 体育数据实时更新
    async def handle_match_score_update(self, match_id: int, home_score: int, 
                                      away_score: int, match_status: str):
        """处理比赛比分更新"""
        try:
            # 获取关注此比赛的用户
            target_users = await self._get_match_followers(match_id)
            
            # 推送比分更新
            await self.push_service.push_score_update(
                match_id, home_score, away_score, match_status, target_users
            )
            
            # 推送状态更新
            await self.push_service.push_match_status(
                match_id, match_status, target_users
            )
            
            logger.info(f"比赛比分更新处理完成: {match_id} - {home_score}:{away_score}")
            
        except Exception as e:
            logger.error(f"处理比赛比分更新失败: {e}")
    
    # 系统通知
    async def send_system_alert(self, title: str, content: str, 
                              alert_type: str = 'warning',
                              target_users: Optional[List[int]] = None):
        """发送系统告警"""
        try:
            priority = PushPriority.HIGH if alert_type == 'error' else PushPriority.NORMAL
            
            await self.push_service.push_system_notification(
                title, content, alert_type, target_users, priority
            )
            
            logger.info(f"系统告警发送完成: {title}")
            
        except Exception as e:
            logger.error(f"发送系统告警失败: {e}")
    
    # 辅助方法
    async def _get_online_users(self) -> List[int]:
        """获取在线用户列表"""
        try:
            # 这里应该从连接管理器获取在线用户
            # 暂时返回空列表
            return []
        except Exception as e:
            logger.error(f"获取在线用户失败: {e}")
            return []
    
    async def _get_bet_info(self, bet_id: int) -> Optional[Dict[str, Any]]:
        """获取投注信息"""
        try:
            # 这里应该从数据库获取投注信息
            # 暂时返回模拟数据
            return {
                'id': bet_id,
                'user_id': 1,
                'amount': 100.0,
                'status': 'pending'
            }
        except Exception as e:
            logger.error(f"获取投注信息失败: {e}")
            return None
    
    async def _get_match_followers(self, match_id: int) -> List[int]:
        """获取关注比赛的用户"""
        try:
            # 这里应该从数据库获取关注此比赛的用户
            # 暂时返回空列表
            return []
        except Exception as e:
            logger.error(f"获取比赛关注者失败: {e}")
            return []
    
    async def _handle_bet_settlement(self, bet: Dict[str, Any], status: str, 
                                   details: Optional[Dict[str, Any]] = None):
        """处理投注结算"""
        try:
            user_id = bet['user_id']
            amount = bet['amount']
            
            if status == 'won':
                # 计算奖金
                odds = details.get('odds', 1.0) if details else 1.0
                winnings = amount * odds
                reason = f"投注中奖: {bet['id']}"
                
                await self.push_service.push_balance_update(
                    user_id, winnings, 0, reason  # new_balance需要从数据库获取
                )
                
            elif status == 'refunded':
                reason = f"投注退款: {bet['id']}"
                await self.push_service.push_balance_update(
                    user_id, amount, 0, reason  # new_balance需要从数据库获取
                )
            
            logger.info(f"投注结算处理完成: {bet['id']} - {status}")
            
        except Exception as e:
            logger.error(f"处理投注结算失败: {e}")


# 全局服务实例
websocket_push_service = WebSocketPushService()
realtime_data_service = RealTimeDataService()
