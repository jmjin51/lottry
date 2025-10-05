"""
聊天室序列化器
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import ChatRoom, ChatRoomMember, ChatMessage, ChatRoomModerator

User = get_user_model()


class ChatRoomSerializer(serializers.ModelSerializer):
    """聊天室序列化器"""
    
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    is_member = serializers.SerializerMethodField()
    is_moderator = serializers.SerializerMethodField()
    
    class Meta:
        model = ChatRoom
        fields = [
            'id', 'name', 'description', 'room_type', 'status',
            'created_by_username', 'max_members', 'allow_guest',
            'allow_file_upload', 'allow_image_upload', 'allow_emoji',
            'allow_mention', 'created_at', 'last_activity',
            'member_count', 'message_count', 'is_member', 'is_moderator'
        ]
        read_only_fields = [
            'id', 'created_at', 'last_activity', 'member_count', 'message_count'
        ]
    
    def get_is_member(self, obj):
        """检查当前用户是否是成员"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return ChatRoomMember.objects.filter(
                chatroom=obj, user=request.user, status='active'
            ).exists()
        return False
    
    def get_is_moderator(self, obj):
        """检查当前用户是否是管理员"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return ChatRoomModerator.objects.filter(
                chatroom=obj, user=request.user
            ).exists()
        return False


class ChatMessageSerializer(serializers.ModelSerializer):
    """聊天消息序列化器"""
    
    sender_username = serializers.CharField(source='sender.username', read_only=True)
    sender_avatar = serializers.CharField(source='sender.avatar', read_only=True)
    reply_to_content = serializers.CharField(source='reply_to.content', read_only=True)
    reply_to_sender = serializers.CharField(source='reply_to.sender.username', read_only=True)
    can_edit = serializers.SerializerMethodField()
    can_delete = serializers.SerializerMethodField()
    
    class Meta:
        model = ChatMessage
        fields = [
            'id', 'chatroom', 'sender_username', 'sender_avatar',
            'message_type', 'content', 'attachment', 'attachment_name',
            'attachment_size', 'reply_to', 'reply_to_content', 'reply_to_sender',
            'is_edited', 'edited_at', 'created_at', 'like_count',
            'reply_count', 'can_edit', 'can_delete'
        ]
        read_only_fields = [
            'id', 'created_at', 'like_count', 'reply_count'
        ]
    
    def get_can_edit(self, obj):
        """检查当前用户是否可以编辑消息"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.can_edit(request.user)
        return False
    
    def get_can_delete(self, obj):
        """检查当前用户是否可以删除消息"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.can_delete(request.user)
        return False


class ChatRoomMemberSerializer(serializers.ModelSerializer):
    """聊天室成员序列化器"""
    
    username = serializers.CharField(source='user.username', read_only=True)
    nickname = serializers.CharField(source='user.nickname', read_only=True)
    avatar = serializers.CharField(source='user.avatar', read_only=True)
    is_online = serializers.SerializerMethodField()
    
    class Meta:
        model = ChatRoomMember
        fields = [
            'id', 'username', 'nickname', 'avatar', 'status',
            'muted_until', 'mute_reason', 'joined_at', 'last_seen',
            'message_count', 'is_online'
        ]
        read_only_fields = [
            'id', 'joined_at', 'message_count'
        ]
    
    def get_is_online(self, obj):
        """检查用户是否在线"""
        if obj.last_seen:
            from django.utils import timezone
            from datetime import timedelta
            return obj.last_seen > timezone.now() - timedelta(minutes=5)
        return False


class ChatRoomModeratorSerializer(serializers.ModelSerializer):
    """聊天室管理员序列化器"""
    
    username = serializers.CharField(source='user.username', read_only=True)
    nickname = serializers.CharField(source='user.nickname', read_only=True)
    granted_by_username = serializers.CharField(source='granted_by.username', read_only=True)
    
    class Meta:
        model = ChatRoomModerator
        fields = [
            'id', 'username', 'nickname', 'permission_level',
            'granted_by_username', 'granted_at'
        ]
        read_only_fields = [
            'id', 'granted_at'
        ]
