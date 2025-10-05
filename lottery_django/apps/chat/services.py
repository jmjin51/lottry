"""
聊天室服务类
提供聊天室相关的业务逻辑
"""
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from .models import ChatRoom, ChatRoomMember, ChatMessage, ChatRoomModerator, ChatRoomBan
import logging

logger = logging.getLogger('lottery_django.chat')
User = get_user_model()


class ChatRoomService:
    """聊天室服务"""
    
    @staticmethod
    def create_chatroom(name, description, room_type='public', created_by=None, **kwargs):
        """创建聊天室"""
        try:
            with transaction.atomic():
                chatroom = ChatRoom.objects.create(
                    name=name,
                    description=description,
                    room_type=room_type,
                    created_by=created_by,
                    **kwargs
                )
                
                # 创建者自动成为管理员
                if created_by:
                    ChatRoomModerator.objects.create(
                        chatroom=chatroom,
                        user=created_by,
                        permission_level='owner',
                        granted_by=created_by
                    )
                    
                    # 创建者自动加入聊天室
                    ChatRoomMember.objects.create(
                        chatroom=chatroom,
                        user=created_by,
                        status='active'
                    )
                    
                    # 更新成员数量
                    chatroom.member_count = 1
                    chatroom.save(update_fields=['member_count'])
                
                logger.info(f"聊天室 {name} 创建成功，创建者: {created_by}")
                return chatroom
                
        except Exception as e:
            logger.error(f"创建聊天室失败: {e}")
            raise ValidationError(f"创建聊天室失败: {str(e)}")
    
    @staticmethod
    def join_chatroom(chatroom, user):
        """加入聊天室"""
        try:
            # 检查用户是否可以加入
            can_join, message = chatroom.can_user_join(user)
            if not can_join:
                return False, message
            
            # 检查是否已经是成员
            if ChatRoomMember.objects.filter(chatroom=chatroom, user=user).exists():
                return False, "已经是聊天室成员"
            
            # 检查是否被封禁
            if ChatRoomBan.objects.filter(chatroom=chatroom, user=user, is_active=True).exists():
                ban = ChatRoomBan.objects.get(chatroom=chatroom, user=user, is_active=True)
                if not ban.is_expired():
                    return False, f"您已被封禁，原因: {ban.reason}"
            
            with transaction.atomic():
                # 创建成员记录
                member = ChatRoomMember.objects.create(
                    chatroom=chatroom,
                    user=user,
                    status='active'
                )
                
                # 更新聊天室成员数量
                chatroom.member_count += 1
                chatroom.update_last_activity()
                chatroom.save(update_fields=['member_count'])
                
                # 发送系统消息
                ChatMessageService.send_system_message(
                    chatroom=chatroom,
                    content=f"{user.username} 加入了聊天室"
                )
                
                logger.info(f"用户 {user.username} 加入聊天室 {chatroom.name}")
                return True, "加入成功"
                
        except Exception as e:
            logger.error(f"加入聊天室失败: {e}")
            return False, f"加入失败: {str(e)}"
    
    @staticmethod
    def leave_chatroom(chatroom, user):
        """离开聊天室"""
        try:
            with transaction.atomic():
                # 更新成员状态
                member = ChatRoomMember.objects.get(chatroom=chatroom, user=user)
                member.status = 'left'
                member.save(update_fields=['status'])
                
                # 更新聊天室成员数量
                chatroom.member_count = max(0, chatroom.member_count - 1)
                chatroom.update_last_activity()
                chatroom.save(update_fields=['member_count'])
                
                # 发送系统消息
                ChatMessageService.send_system_message(
                    chatroom=chatroom,
                    content=f"{user.username} 离开了聊天室"
                )
                
                logger.info(f"用户 {user.username} 离开聊天室 {chatroom.name}")
                return True, "离开成功"
                
        except ChatRoomMember.DoesNotExist:
            return False, "不是聊天室成员"
        except Exception as e:
            logger.error(f"离开聊天室失败: {e}")
            return False, f"离开失败: {str(e)}"
    
    @staticmethod
    def mute_member(chatroom, user, muted_by, duration=None, reason=""):
        """禁言成员"""
        try:
            # 检查操作权限
            if not ChatRoomService.is_moderator(chatroom, muted_by):
                return False, "没有权限禁言"
            
            # 检查目标用户是否是管理员
            if ChatRoomService.is_moderator(chatroom, user):
                return False, "不能禁言管理员"
            
            with transaction.atomic():
                member = ChatRoomMember.objects.get(chatroom=chatroom, user=user)
                member.status = 'muted'
                member.muted_until = duration
                member.mute_reason = reason
                member.muted_by = muted_by
                member.save()
                
                # 发送系统消息
                duration_text = f" {duration.strftime('%Y-%m-%d %H:%M')}" if duration else "永久"
                ChatMessageService.send_system_message(
                    chatroom=chatroom,
                    content=f"{user.username} 被{muted_by.username}禁言{duration_text}，原因: {reason}"
                )
                
                logger.info(f"用户 {user.username} 在聊天室 {chatroom.name} 被禁言")
                return True, "禁言成功"
                
        except ChatRoomMember.DoesNotExist:
            return False, "用户不是聊天室成员"
        except Exception as e:
            logger.error(f"禁言失败: {e}")
            return False, f"禁言失败: {str(e)}"
    
    @staticmethod
    def unmute_member(chatroom, user, unmuted_by):
        """解除禁言"""
        try:
            # 检查操作权限
            if not ChatRoomService.is_moderator(chatroom, unmuted_by):
                return False, "没有权限解除禁言"
            
            with transaction.atomic():
                member = ChatRoomMember.objects.get(chatroom=chatroom, user=user)
                member.status = 'active'
                member.muted_until = None
                member.mute_reason = ""
                member.muted_by = None
                member.save()
                
                # 发送系统消息
                ChatMessageService.send_system_message(
                    chatroom=chatroom,
                    content=f"{user.username} 被{unmuted_by.username}解除禁言"
                )
                
                logger.info(f"用户 {user.username} 在聊天室 {chatroom.name} 解除禁言")
                return True, "解除禁言成功"
                
        except ChatRoomMember.DoesNotExist:
            return False, "用户不是聊天室成员"
        except Exception as e:
            logger.error(f"解除禁言失败: {e}")
            return False, f"解除禁言失败: {str(e)}"
    
    @staticmethod
    def ban_member(chatroom, user, banned_by, reason="", duration=None):
        """封禁成员"""
        try:
            # 检查操作权限
            if not ChatRoomService.is_moderator(chatroom, banned_by):
                return False, "没有权限封禁"
            
            # 检查目标用户是否是管理员
            if ChatRoomService.is_moderator(chatroom, user):
                return False, "不能封禁管理员"
            
            with transaction.atomic():
                # 更新成员状态
                member = ChatRoomMember.objects.get(chatroom=chatroom, user=user)
                member.status = 'banned'
                member.save(update_fields=['status'])
                
                # 创建封禁记录
                ChatRoomBan.objects.create(
                    chatroom=chatroom,
                    user=user,
                    banned_by=banned_by,
                    reason=reason,
                    expires_at=duration
                )
                
                # 更新聊天室成员数量
                chatroom.member_count = max(0, chatroom.member_count - 1)
                chatroom.update_last_activity()
                chatroom.save(update_fields=['member_count'])
                
                # 发送系统消息
                duration_text = f" {duration.strftime('%Y-%m-%d %H:%M')}" if duration else "永久"
                ChatMessageService.send_system_message(
                    chatroom=chatroom,
                    content=f"{user.username} 被{banned_by.username}封禁{duration_text}，原因: {reason}"
                )
                
                logger.info(f"用户 {user.username} 在聊天室 {chatroom.name} 被封禁")
                return True, "封禁成功"
                
        except ChatRoomMember.DoesNotExist:
            return False, "用户不是聊天室成员"
        except Exception as e:
            logger.error(f"封禁失败: {e}")
            return False, f"封禁失败: {str(e)}"
    
    @staticmethod
    def is_moderator(chatroom, user):
        """检查用户是否是聊天室管理员"""
        if not user.is_authenticated:
            return False
        
        # 检查是否是创建者
        if chatroom.created_by == user:
            return True
        
        # 检查是否是管理员
        return ChatRoomModerator.objects.filter(chatroom=chatroom, user=user).exists()
    
    @staticmethod
    def get_user_chatrooms(user):
        """获取用户参与的聊天室"""
        return ChatRoom.objects.filter(
            members__user=user,
            members__status__in=['active', 'muted']
        ).distinct().order_by('-last_activity')


class ChatMessageService:
    """聊天消息服务"""
    
    @staticmethod
    def send_message(chatroom, sender, content, message_type='text', reply_to=None, attachment=None):
        """发送消息"""
        try:
            # 检查用户是否是聊天室成员
            if not ChatRoomMember.objects.filter(chatroom=chatroom, user=sender, status='active').exists():
                return False, "不是聊天室成员"
            
            # 检查是否被禁言
            member = ChatRoomMember.objects.get(chatroom=chatroom, user=sender)
            if member.is_muted():
                return False, "您已被禁言"
            
            with transaction.atomic():
                # 创建消息
                message = ChatMessage.objects.create(
                    chatroom=chatroom,
                    sender=sender,
                    content=content,
                    message_type=message_type,
                    reply_to=reply_to,
                    attachment=attachment
                )
                
                # 更新聊天室消息数量
                chatroom.message_count += 1
                chatroom.update_last_activity()
                chatroom.save(update_fields=['message_count'])
                
                # 更新成员消息数量
                member.message_count += 1
                member.update_last_seen()
                member.save(update_fields=['message_count'])
                
                logger.info(f"用户 {sender.username} 在聊天室 {chatroom.name} 发送消息")
                return True, message
                
        except ChatRoomMember.DoesNotExist:
            return False, "不是聊天室成员"
        except Exception as e:
            logger.error(f"发送消息失败: {e}")
            return False, f"发送失败: {str(e)}"
    
    @staticmethod
    def send_system_message(chatroom, content):
        """发送系统消息"""
        try:
            message = ChatMessage.objects.create(
                chatroom=chatroom,
                sender=None,
                content=content,
                message_type='system'
            )
            
            # 更新聊天室消息数量
            chatroom.message_count += 1
            chatroom.update_last_activity()
            chatroom.save(update_fields=['message_count'])
            
            return message
            
        except Exception as e:
            logger.error(f"发送系统消息失败: {e}")
            return None
    
    @staticmethod
    def edit_message(message, user, new_content):
        """编辑消息"""
        try:
            # 检查权限
            if not message.can_edit(user):
                return False, "没有权限编辑此消息"
            
            with transaction.atomic():
                message.content = new_content
                message.is_edited = True
                message.edited_at = timezone.now()
                message.save()
                
                logger.info(f"用户 {user.username} 编辑了消息 {message.id}")
                return True, "编辑成功"
                
        except Exception as e:
            logger.error(f"编辑消息失败: {e}")
            return False, f"编辑失败: {str(e)}"
    
    @staticmethod
    def delete_message(message, user):
        """删除消息"""
        try:
            # 检查权限
            if not message.can_delete(user):
                return False, "没有权限删除此消息"
            
            with transaction.atomic():
                message.is_deleted = True
                message.deleted_at = timezone.now()
                message.deleted_by = user
                message.save()
                
                logger.info(f"用户 {user.username} 删除了消息 {message.id}")
                return True, "删除成功"
                
        except Exception as e:
            logger.error(f"删除消息失败: {e}")
            return False, f"删除失败: {str(e)}"
    
    @staticmethod
    def get_chatroom_messages(chatroom, limit=50, offset=0):
        """获取聊天室消息"""
        return ChatMessage.objects.filter(
            chatroom=chatroom,
            is_deleted=False
        ).order_by('-created_at')[offset:offset+limit]
