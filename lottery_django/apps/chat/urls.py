"""
聊天室URL配置
"""
from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    # 聊天室首页
    path('', views.chat_index, name='chat_index'),
    
    # 聊天历史消息（通用接口）
    path('history/', views.chat_history, name='chat_history'),
    
    # 聊天室管理
    path('rooms/', views.chatroom_list, name='chatroom_list'),
    path('rooms/create/', views.chatroom_create, name='chatroom_create'),
    path('rooms/<int:room_id>/', views.chatroom_detail, name='chatroom_detail'),
    path('rooms/<int:room_id>/join/', views.chatroom_join, name='chatroom_join'),
    path('rooms/<int:room_id>/leave/', views.chatroom_leave, name='chatroom_leave'),
    path('rooms/<int:room_id>/members/', views.chatroom_members, name='chatroom_members'),
    
    # 消息管理
    path('rooms/<int:room_id>/messages/', views.chatroom_messages, name='chatroom_messages'),
    path('rooms/<int:room_id>/send/', views.message_send, name='message_send'),
    path('messages/<int:message_id>/edit/', views.message_edit, name='message_edit'),
    path('messages/<int:message_id>/delete/', views.message_delete, name='message_delete'),
    
    # 成员管理
    path('rooms/<int:room_id>/members/<int:user_id>/mute/', views.member_mute, name='member_mute'),
    path('rooms/<int:room_id>/members/<int:user_id>/unmute/', views.member_unmute, name='member_unmute'),
    
    # 聊天室设置
    path('settings/', views.chat_settings, name='chat_settings'),
]
