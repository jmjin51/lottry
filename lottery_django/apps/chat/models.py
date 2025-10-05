"""
聊天室模块数据模型
"""
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinLengthValidator, MaxLengthValidator


class ChatRoom(models.Model):
    """聊天室模型"""
    
    ROOM_TYPES = [
        ('public', '公开聊天室'),
        ('private', '私密聊天室'),
        ('system', '系统通知'),
        ('support', '客服支持'),
    ]
    
    STATUS_CHOICES = [
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('archived', '已归档'),
        ('banned', '已封禁'),
    ]
    
    name = models.CharField(max_length=100, verbose_name='聊天室名称', 
                           validators=[MinLengthValidator(2), MaxLengthValidator(100)])
    description = models.TextField(max_length=500, blank=True, verbose_name='聊天室描述')
    room_type = models.CharField(max_length=20, choices=ROOM_TYPES, default='public', verbose_name='聊天室类型')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    
    # 管理员设置
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
                                  related_name='created_chatrooms', verbose_name='创建者')
    moderators = models.ManyToManyField(settings.AUTH_USER_MODEL, through='ChatRoomModerator',
                                       through_fields=('chatroom', 'user'),
                                       related_name='moderated_chatrooms', blank=True, verbose_name='管理员')
    
    # 权限设置
    max_members = models.PositiveIntegerField(default=1000, verbose_name='最大成员数')
    allow_guest = models.BooleanField(default=False, verbose_name='允许游客')
    require_approval = models.BooleanField(default=False, verbose_name='需要审批')
    
    # 功能设置
    allow_file_upload = models.BooleanField(default=True, verbose_name='允许文件上传')
    allow_image_upload = models.BooleanField(default=True, verbose_name='允许图片上传')
    allow_emoji = models.BooleanField(default=True, verbose_name='允许表情')
    allow_mention = models.BooleanField(default=True, verbose_name='允许@提及')
    
    # 时间设置
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    last_activity = models.DateTimeField(null=True, blank=True, verbose_name='最后活动时间')
    
    # 统计信息
    member_count = models.PositiveIntegerField(default=0, verbose_name='成员数量')
    message_count = models.PositiveIntegerField(default=0, verbose_name='消息数量')
    
    class Meta:
        db_table = 'chat_rooms'
        verbose_name = '聊天室'
        verbose_name_plural = '聊天室'
        ordering = ['-last_activity', '-created_at']
        indexes = [
            models.Index(fields=['room_type', 'status']),
            models.Index(fields=['created_by', 'status']),
            models.Index(fields=['last_activity']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_room_type_display()})"
    
    def update_last_activity(self):
        """更新最后活动时间"""
        self.last_activity = timezone.now()
        self.save(update_fields=['last_activity'])
    
    def can_user_join(self, user):
        """检查用户是否可以加入聊天室"""
        if self.status != 'active':
            return False, "聊天室已关闭"
        
        if self.member_count >= self.max_members:
            return False, "聊天室已满"
        
        if not self.allow_guest and not user.is_authenticated:
            return False, "需要登录才能加入"
        
        return True, "可以加入"


class ChatRoomModerator(models.Model):
    """聊天室管理员关系模型"""
    
    PERMISSION_CHOICES = [
        ('moderator', '普通管理员'),
        ('admin', '高级管理员'),
        ('owner', '所有者'),
    ]
    
    chatroom = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, verbose_name='聊天室')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='用户')
    permission_level = models.CharField(max_length=20, choices=PERMISSION_CHOICES, 
                                      default='moderator', verbose_name='权限级别')
    granted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, 
                                  null=True, blank=True, related_name='granted_moderators', verbose_name='授权人')
    granted_at = models.DateTimeField(auto_now_add=True, verbose_name='授权时间')
    
    class Meta:
        db_table = 'chat_room_moderators'
        verbose_name = '聊天室管理员'
        verbose_name_plural = '聊天室管理员'
        unique_together = ['chatroom', 'user']
        indexes = [
            models.Index(fields=['chatroom', 'permission_level']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.chatroom.name} ({self.get_permission_level_display()})"


class ChatRoomMember(models.Model):
    """聊天室成员关系模型"""
    
    STATUS_CHOICES = [
        ('active', '正常'),
        ('muted', '禁言'),
        ('banned', '封禁'),
        ('left', '已离开'),
    ]
    
    chatroom = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, verbose_name='聊天室')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='用户')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    
    # 禁言设置
    muted_until = models.DateTimeField(null=True, blank=True, verbose_name='禁言到期时间')
    mute_reason = models.TextField(blank=True, verbose_name='禁言原因')
    muted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, 
                                 null=True, blank=True, related_name='muted_members', verbose_name='禁言操作人')
    
    # 加入信息
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='加入时间')
    last_seen = models.DateTimeField(null=True, blank=True, verbose_name='最后在线时间')
    
    # 统计信息
    message_count = models.PositiveIntegerField(default=0, verbose_name='发送消息数')
    
    class Meta:
        db_table = 'chat_room_members'
        verbose_name = '聊天室成员'
        verbose_name_plural = '聊天室成员'
        unique_together = ['chatroom', 'user']
        indexes = [
            models.Index(fields=['chatroom', 'status']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['last_seen']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.chatroom.name} ({self.get_status_display()})"
    
    def is_muted(self):
        """检查是否被禁言"""
        if self.status == 'muted' and self.muted_until:
            return timezone.now() < self.muted_until
        return self.status == 'muted'
    
    def update_last_seen(self):
        """更新最后在线时间"""
        self.last_seen = timezone.now()
        self.save(update_fields=['last_seen'])


class ChatMessage(models.Model):
    """聊天消息模型"""
    
    MESSAGE_TYPES = [
        ('text', '文本消息'),
        ('image', '图片消息'),
        ('file', '文件消息'),
        ('system', '系统消息'),
        ('announcement', '公告消息'),
    ]
    
    chatroom = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, verbose_name='聊天室')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
                               null=True, blank=True, verbose_name='发送者')
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES, default='text', verbose_name='消息类型')
    
    # 消息内容
    content = models.TextField(verbose_name='消息内容')
    content_html = models.TextField(blank=True, verbose_name='HTML内容')
    
    # 文件附件
    attachment = models.FileField(upload_to='chat/attachments/', null=True, blank=True, verbose_name='附件')
    attachment_name = models.CharField(max_length=255, blank=True, verbose_name='附件名称')
    attachment_size = models.PositiveIntegerField(null=True, blank=True, verbose_name='附件大小')
    
    # 回复和引用
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, 
                                 related_name='replies', verbose_name='回复消息')
    
    # 状态信息
    is_edited = models.BooleanField(default=False, verbose_name='是否已编辑')
    edited_at = models.DateTimeField(null=True, blank=True, verbose_name='编辑时间')
    is_deleted = models.BooleanField(default=False, verbose_name='是否已删除')
    deleted_at = models.DateTimeField(null=True, blank=True, verbose_name='删除时间')
    deleted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, 
                                  null=True, blank=True, related_name='deleted_messages', verbose_name='删除人')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 统计信息
    like_count = models.PositiveIntegerField(default=0, verbose_name='点赞数')
    reply_count = models.PositiveIntegerField(default=0, verbose_name='回复数')
    
    class Meta:
        db_table = 'chat_messages'
        verbose_name = '聊天消息'
        verbose_name_plural = '聊天消息'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['chatroom', 'created_at']),
            models.Index(fields=['sender', 'created_at']),
            models.Index(fields=['message_type', 'created_at']),
            models.Index(fields=['is_deleted', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.chatroom.name} - {self.sender.username if self.sender else '系统'}: {self.content[:50]}"
    
    def can_edit(self, user):
        """检查用户是否可以编辑消息"""
        if not user.is_authenticated:
            return False
        
        # 只有发送者可以编辑
        if self.sender != user:
            return False
        
        # 系统消息不能编辑
        if self.message_type == 'system':
            return False
        
        # 已删除的消息不能编辑
        if self.is_deleted:
            return False
        
        # 超过5分钟的消息不能编辑
        if timezone.now() - self.created_at > timezone.timedelta(minutes=5):
            return False
        
        return True
    
    def can_delete(self, user):
        """检查用户是否可以删除消息"""
        if not user.is_authenticated:
            return False
        
        # 发送者可以删除
        if self.sender == user:
            return True
        
        # 聊天室管理员可以删除
        if self.chatroom.moderators.filter(user=user).exists():
            return True
        
        # 系统消息不能删除
        if self.message_type == 'system':
            return False
        
        return False


class ChatMessageMention(models.Model):
    """消息提及关系模型"""
    
    message = models.ForeignKey(ChatMessage, on_delete=models.CASCADE, verbose_name='消息')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='被提及用户')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='提及时间')
    
    class Meta:
        db_table = 'chat_message_mentions'
        verbose_name = '消息提及'
        verbose_name_plural = '消息提及'
        unique_together = ['message', 'user']
    
    def __str__(self):
        return f"{self.message} @ {self.user.username}"


class ChatRoomBan(models.Model):
    """聊天室封禁记录模型"""
    
    chatroom = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, verbose_name='聊天室')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='被封禁用户')
    banned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
                                  related_name='banned_users', verbose_name='封禁操作人')
    reason = models.TextField(verbose_name='封禁原因')
    banned_at = models.DateTimeField(auto_now_add=True, verbose_name='封禁时间')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='封禁到期时间')
    is_active = models.BooleanField(default=True, verbose_name='是否有效')
    
    class Meta:
        db_table = 'chat_room_bans'
        verbose_name = '聊天室封禁'
        verbose_name_plural = '聊天室封禁'
        unique_together = ['chatroom', 'user']
        indexes = [
            models.Index(fields=['chatroom', 'is_active']),
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['expires_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} 在 {self.chatroom.name} 被封禁"
    
    def is_expired(self):
        """检查封禁是否已过期"""
        if not self.expires_at:
            return False
        return timezone.now() > self.expires_at


class ChatRoomInvite(models.Model):
    """聊天室邀请模型"""
    
    chatroom = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, verbose_name='聊天室')
    invited_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
                                     related_name='chatroom_invites', verbose_name='被邀请用户')
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
                                   related_name='sent_chatroom_invites', verbose_name='邀请人')
    message = models.TextField(blank=True, verbose_name='邀请消息')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='邀请时间')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='过期时间')
    is_accepted = models.BooleanField(default=False, verbose_name='是否已接受')
    accepted_at = models.DateTimeField(null=True, blank=True, verbose_name='接受时间')
    
    class Meta:
        db_table = 'chat_room_invites'
        verbose_name = '聊天室邀请'
        verbose_name_plural = '聊天室邀请'
        unique_together = ['chatroom', 'invited_user']
        indexes = [
            models.Index(fields=['invited_user', 'is_accepted']),
            models.Index(fields=['expires_at']),
        ]
    
    def __str__(self):
        return f"{self.invited_by.username} 邀请 {self.invited_user.username} 加入 {self.chatroom.name}"
    
    def is_expired(self):
        """检查邀请是否已过期"""
        if not self.expires_at:
            return False
        return timezone.now() > self.expires_at