"""
聊天室API接口
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db.models import Q
from .models import ChatRoom, ChatRoomMember, ChatMessage, ChatRoomModerator
from .services import ChatRoomService, ChatMessageService
from .serializers import ChatRoomSerializer, ChatMessageSerializer, ChatRoomMemberSerializer
import logging

logger = logging.getLogger('lottery_django.chat')


@api_view(['GET'])
@permission_classes([AllowAny])
def chatroom_list(request):
    """获取聊天室列表"""
    try:
        # 获取公开聊天室
        chatrooms = ChatRoom.objects.filter(
            room_type='public',
            status='active'
        ).order_by('-created_at')
        
        # 序列化数据
        serializer = ChatRoomSerializer(chatrooms, many=True, context={'request': request})
        
        return Response({
            'code': 200,
            'message': '聊天室列表获取成功',
            'data': serializer.data
        })
    except Exception as e:
        logger.error(f"获取聊天室列表失败: {e}")
        return Response({
            'code': 500,
            'message': '获取聊天室列表失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def chatroom_create(request):
    """创建聊天室"""
    try:
        data = request.data
        name = data.get('name')
        description = data.get('description', '')
        room_type = data.get('room_type', 'public')
        
        if not name:
            return Response({
                'code': 400,
                'message': '聊天室名称不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 创建聊天室
        chatroom = ChatRoomService.create_chatroom(
            name=name,
            description=description,
            room_type=room_type,
            created_by=request.user
        )
        
        # 序列化数据
        serializer = ChatRoomSerializer(chatroom, context={'request': request})
        
        return Response({
            'code': 200,
            'message': '聊天室创建成功',
            'data': serializer.data
        })
    except Exception as e:
        logger.error(f"创建聊天室失败: {e}")
        return Response({
            'code': 500,
            'message': f'创建聊天室失败: {str(e)}',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def chat_index(request):
    """聊天室首页"""
    from django.shortcuts import render
    return render(request, 'chat/index.html')


@api_view(['GET'])
@permission_classes([AllowAny])
def chatroom_detail(request, room_id):
    """获取聊天室详情"""
    try:
        chatroom = get_object_or_404(ChatRoom, id=room_id)
        
        # 只允许查看公开聊天室
        if chatroom.room_type != 'public':
            return Response({
                'code': 403,
                'message': '只能查看公开聊天室',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 序列化数据
        serializer = ChatRoomSerializer(chatroom, context={'request': request})
        
        return Response({
            'code': 200,
            'message': '聊天室详情获取成功',
            'data': serializer.data
        })
    except Exception as e:
        logger.error(f"获取聊天室详情失败: {e}")
        return Response({
            'code': 500,
            'message': '获取聊天室详情失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def chatroom_join(request, room_id):
    """加入聊天室"""
    try:
        chatroom = get_object_or_404(ChatRoom, id=room_id)
        
        # 加入聊天室
        success, message = ChatRoomService.join_chatroom(chatroom, request.user)
        
        if success:
            return Response({
                'code': 200,
                'message': message,
                'data': None
            })
        else:
            return Response({
                'code': 400,
                'message': message,
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"加入聊天室失败: {e}")
        return Response({
            'code': 500,
            'message': '加入聊天室失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def chatroom_leave(request, room_id):
    """离开聊天室"""
    try:
        chatroom = get_object_or_404(ChatRoom, id=room_id)
        
        # 离开聊天室
        success, message = ChatRoomService.leave_chatroom(chatroom, request.user)
        
        if success:
            return Response({
                'code': 200,
                'message': message,
                'data': None
            })
        else:
            return Response({
                'code': 400,
                'message': message,
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"离开聊天室失败: {e}")
        return Response({
            'code': 500,
            'message': '离开聊天室失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([AllowAny])
def chatroom_messages(request, room_id):
    """获取聊天室消息"""
    try:
        chatroom = get_object_or_404(ChatRoom, id=room_id)
        
        # 只允许查看公开聊天室的消息
        if chatroom.room_type != 'public':
            return Response({
                'code': 403,
                'message': '只能查看公开聊天室的消息',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取参数
        limit = int(request.GET.get('limit', 50))
        offset = int(request.GET.get('offset', 0))
        
        # 获取消息
        messages = ChatMessageService.get_chatroom_messages(chatroom, limit, offset)
        
        # 序列化数据
        serializer = ChatMessageSerializer(messages, many=True, context={'request': request})
        
        return Response({
            'code': 200,
            'message': '消息列表获取成功',
            'data': {
                'messages': serializer.data,
                'total': chatroom.message_count,
                'limit': limit,
                'offset': offset
            }
        })
    except Exception as e:
        logger.error(f"获取聊天室消息失败: {e}")
        return Response({
            'code': 500,
            'message': '获取聊天室消息失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def chat_history(request):
    """获取聊天历史消息（通用接口）"""
    try:
        # 获取默认聊天室（ID为1的公开聊天室）
        try:
            chatroom = ChatRoom.objects.get(id=1, room_type='public', status='active')
        except ChatRoom.DoesNotExist:
            # 如果没有默认聊天室，创建一个
            chatroom = ChatRoomService.create_chatroom(
                name='默认聊天室',
                description='系统默认聊天室',
                room_type='public',
                created_by=request.user
            )
        
        # 获取参数
        limit = int(request.GET.get('limit', 50))
        before = request.GET.get('before')
        
        # 获取消息
        if before:
            # 获取指定消息之前的消息
            messages = ChatMessage.objects.filter(
                chatroom=chatroom,
                id__lt=before
            ).order_by('-created_at')[:limit]
        else:
            # 获取最新消息
            messages = ChatMessage.objects.filter(
                chatroom=chatroom
            ).order_by('-created_at')[:limit]
        
        # 序列化数据
        serializer = ChatMessageSerializer(messages, many=True, context={'request': request})
        
        return Response({
            'code': 200,
            'message': '聊天历史获取成功',
            'data': {
                'messages': serializer.data,
                'total': chatroom.message_count,
                'limit': limit
            }
        })
    except Exception as e:
        logger.error(f"获取聊天历史失败: {e}")
        return Response({
            'code': 500,
            'message': '获取聊天历史失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def message_send(request, room_id):
    """发送消息"""
    try:
        chatroom = get_object_or_404(ChatRoom, id=room_id)
        
        data = request.data
        content = data.get('content')
        message_type = data.get('message_type', 'text')
        reply_to_id = data.get('reply_to')
        
        if not content:
            return Response({
                'code': 400,
                'message': '消息内容不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取回复消息
        reply_to = None
        if reply_to_id:
            reply_to = get_object_or_404(ChatMessage, id=reply_to_id, chatroom=chatroom)
        
        # 发送消息
        success, result = ChatMessageService.send_message(
            chatroom=chatroom,
            sender=request.user,
            content=content,
            message_type=message_type,
            reply_to=reply_to
        )
        
        if success:
            serializer = ChatMessageSerializer(result, context={'request': request})
            return Response({
                'code': 200,
                'message': '消息发送成功',
                'data': serializer.data
            })
        else:
            return Response({
                'code': 400,
                'message': result,
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"发送消息失败: {e}")
        return Response({
            'code': 500,
            'message': '发送消息失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def message_edit(request, message_id):
    """编辑消息"""
    try:
        message = get_object_or_404(ChatMessage, id=message_id)
        
        data = request.data
        new_content = data.get('content')
        
        if not new_content:
            return Response({
                'code': 400,
                'message': '消息内容不能为空',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 编辑消息
        success, result = ChatMessageService.edit_message(message, request.user, new_content)
        
        if success:
            serializer = ChatMessageSerializer(message, context={'request': request})
            return Response({
                'code': 200,
                'message': result,
                'data': serializer.data
            })
        else:
            return Response({
                'code': 400,
                'message': result,
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"编辑消息失败: {e}")
        return Response({
            'code': 500,
            'message': '编辑消息失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def message_delete(request, message_id):
    """删除消息"""
    try:
        message = get_object_or_404(ChatMessage, id=message_id)
        
        # 删除消息
        success, result = ChatMessageService.delete_message(message, request.user)
        
        if success:
            return Response({
                'code': 200,
                'message': result,
                'data': None
            })
        else:
            return Response({
                'code': 400,
                'message': result,
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"删除消息失败: {e}")
        return Response({
            'code': 500,
            'message': '删除消息失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def member_mute(request, room_id, user_id):
    """禁言成员"""
    try:
        chatroom = get_object_or_404(ChatRoom, id=room_id)
        target_user = get_object_or_404(ChatRoomMember, chatroom=chatroom, user_id=user_id).user
        
        data = request.data
        duration = data.get('duration')  # 可以解析为datetime
        reason = data.get('reason', '')
        
        # 禁言成员
        success, result = ChatRoomService.mute_member(
            chatroom=chatroom,
            user=target_user,
            muted_by=request.user,
            duration=duration,
            reason=reason
        )
        
        if success:
            return Response({
                'code': 200,
                'message': result,
                'data': None
            })
        else:
            return Response({
                'code': 400,
                'message': result,
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"禁言成员失败: {e}")
        return Response({
            'code': 500,
            'message': '禁言成员失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def member_unmute(request, room_id, user_id):
    """解除禁言"""
    try:
        chatroom = get_object_or_404(ChatRoom, id=room_id)
        target_user = get_object_or_404(ChatRoomMember, chatroom=chatroom, user_id=user_id).user
        
        # 解除禁言
        success, result = ChatRoomService.unmute_member(
            chatroom=chatroom,
            user=target_user,
            unmuted_by=request.user
        )
        
        if success:
            return Response({
                'code': 200,
                'message': result,
                'data': None
            })
        else:
            return Response({
                'code': 400,
                'message': result,
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"解除禁言失败: {e}")
        return Response({
            'code': 500,
            'message': '解除禁言失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def chatroom_members(request, room_id):
    """获取聊天室成员列表"""
    try:
        chatroom = get_object_or_404(ChatRoom, id=room_id)
        
        # 检查用户是否是成员
        if not ChatRoomMember.objects.filter(chatroom=chatroom, user=request.user).exists():
            return Response({
                'code': 403,
                'message': '不是聊天室成员',
                'data': None
            }, status=status.HTTP_403_FORBIDDEN)
        
        # 获取成员
        members = ChatRoomMember.objects.filter(
            chatroom=chatroom,
            status__in=['active', 'muted']
        ).select_related('user')
        
        # 序列化数据
        serializer = ChatRoomMemberSerializer(members, many=True, context={'request': request})
        
        return Response({
            'code': 200,
            'message': '成员列表获取成功',
            'data': serializer.data
        })
    except Exception as e:
        logger.error(f"获取聊天室成员失败: {e}")
        return Response({
            'code': 500,
            'message': '获取聊天室成员失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def chat_settings(request):
    """获取聊天室设置"""
    try:
        # 返回默认聊天室设置
        settings = {
            'sound_enabled': True,
            'notification_enabled': True,
            'auto_scroll': True,
            'message_limit': 50,
            'typing_indicator': True,
            'read_receipts': True,
            'theme': 'light',
            'language': 'zh-CN'
        }
        
        return Response({
            'code': 200,
            'message': '聊天室设置获取成功',
            'data': settings
        })
    except Exception as e:
        logger.error(f"获取聊天室设置失败: {e}")
        return Response({
            'code': 500,
            'message': '获取聊天室设置失败',
            'data': None
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)