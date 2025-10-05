"""
聊天室信号处理器
"""
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.utils import timezone
from .models import ChatRoom, ChatRoomMember, ChatMessage
import logging

logger = logging.getLogger('lottery_django.chat')


@receiver(post_save, sender=ChatRoomMember)
def update_chatroom_member_count(sender, instance, created, **kwargs):
    """更新聊天室成员数量"""
    try:
        if created:
            # 新成员加入，增加计数
            chatroom = instance.chatroom
            chatroom.member_count += 1
            chatroom.update_last_activity()
            chatroom.save(update_fields=['member_count'])
            logger.info(f"聊天室 {chatroom.name} 成员数量更新为 {chatroom.member_count}")
    except Exception as e:
        logger.error(f"更新聊天室成员数量失败: {e}")


@receiver(post_save, sender=ChatMessage)
def update_chatroom_message_count(sender, instance, created, **kwargs):
    """更新聊天室消息数量"""
    try:
        if created:
            # 新消息发送，增加计数
            chatroom = instance.chatroom
            chatroom.message_count += 1
            chatroom.update_last_activity()
            chatroom.save(update_fields=['message_count'])
            logger.info(f"聊天室 {chatroom.name} 消息数量更新为 {chatroom.message_count}")
    except Exception as e:
        logger.error(f"更新聊天室消息数量失败: {e}")


@receiver(post_save, sender=ChatMessage)
def update_member_message_count(sender, instance, created, **kwargs):
    """更新成员消息数量"""
    try:
        if created and instance.sender:
            # 新消息发送，更新发送者的消息计数
            member = ChatRoomMember.objects.get(
                chatroom=instance.chatroom,
                user=instance.sender
            )
            member.message_count += 1
            member.update_last_seen()
            member.save(update_fields=['message_count'])
            logger.info(f"用户 {instance.sender.username} 在聊天室 {instance.chatroom.name} 消息数量更新为 {member.message_count}")
    except ChatRoomMember.DoesNotExist:
        logger.warning(f"用户 {instance.sender.username} 不是聊天室 {instance.chatroom.name} 的成员")
    except Exception as e:
        logger.error(f"更新成员消息数量失败: {e}")
