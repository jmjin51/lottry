# 聊天室系统功能说明

## 📋 功能概述

聊天室系统为彩票投注平台提供了实时交流功能，支持多用户同时在线聊天、管理员权限控制、禁言功能等。

## 🏗️ 系统架构

### 数据模型
- **ChatRoom**: 聊天室基本信息
- **ChatRoomMember**: 聊天室成员关系
- **ChatMessage**: 聊天消息
- **ChatRoomModerator**: 聊天室管理员
- **ChatRoomBan**: 封禁记录
- **ChatRoomInvite**: 邀请记录

### 核心服务
- **ChatRoomService**: 聊天室管理服务
- **ChatMessageService**: 消息管理服务

### API接口
- 聊天室管理: 创建、加入、离开、详情
- 消息管理: 发送、编辑、删除、历史记录
- 成员管理: 禁言、解除禁言、封禁

### WebSocket实时通信
- 实时消息推送
- 正在输入状态显示
- 在线状态管理

## 🚀 主要功能

### 1. 聊天室管理
- ✅ 创建聊天室（管理员权限）
- ✅ 加入/离开聊天室
- ✅ 聊天室类型：公开、私密、系统、客服
- ✅ 成员数量限制
- ✅ 游客访问控制

### 2. 消息系统
- ✅ 文本消息发送
- ✅ 图片/文件上传
- ✅ 消息回复功能
- ✅ 消息编辑（5分钟内）
- ✅ 消息删除（发送者或管理员）
- ✅ 系统消息推送

### 3. 权限管理
- ✅ 聊天室管理员分级（普通、高级、所有者）
- ✅ 成员禁言功能
- ✅ 成员封禁功能
- ✅ 权限验证中间件

### 4. 实时通信
- ✅ WebSocket连接管理
- ✅ 实时消息推送
- ✅ 正在输入状态
- ✅ 心跳包机制
- ✅ 连接状态监控

### 5. 前端界面
- ✅ 聊天室列表显示
- ✅ 实时聊天界面
- ✅ 消息历史记录
- ✅ 在线状态显示
- ✅ 响应式设计

## 📁 文件结构

```
apps/chat/
├── models.py              # 数据模型
├── services.py            # 业务逻辑服务
├── views.py               # API视图
├── serializers.py         # 数据序列化
├── consumers.py           # WebSocket消费者
├── signals.py             # 信号处理器
├── urls.py                # URL路由
├── apps.py                # 应用配置
├── admin.py               # 管理后台
├── management/
│   └── commands/
│       └── create_default_chatrooms.py  # 创建默认聊天室命令
└── migrations/            # 数据库迁移文件
```

## 🔧 配置说明

### 1. Django设置
```python
INSTALLED_APPS = [
    # ...
    'apps.chat',
    # ...
]
```

### 2. URL配置
```python
urlpatterns = [
    # ...
    path('api/chat/', include('apps.chat.urls')),
    # ...
]
```

### 3. WebSocket路由
```python
websocket_urlpatterns = [
    # ...
    path('ws/chat/<int:room_id>/', ChatConsumer.as_asgi()),
    # ...
]
```

## 🎯 API接口

### 聊天室管理
- `GET /api/chat/rooms/` - 获取聊天室列表
- `POST /api/chat/rooms/create/` - 创建聊天室
- `GET /api/chat/rooms/{id}/` - 获取聊天室详情
- `POST /api/chat/rooms/{id}/join/` - 加入聊天室
- `POST /api/chat/rooms/{id}/leave/` - 离开聊天室

### 消息管理
- `GET /api/chat/rooms/{id}/messages/` - 获取消息历史
- `POST /api/chat/rooms/{id}/send/` - 发送消息
- `POST /api/chat/messages/{id}/edit/` - 编辑消息
- `POST /api/chat/messages/{id}/delete/` - 删除消息

### 成员管理
- `GET /api/chat/rooms/{id}/members/` - 获取成员列表
- `POST /api/chat/rooms/{id}/members/{user_id}/mute/` - 禁言成员
- `POST /api/chat/rooms/{id}/members/{user_id}/unmute/` - 解除禁言

## 🌐 WebSocket接口

### 连接地址
```
ws://localhost:8000/ws/chat/{room_id}/
```

### 消息格式
```javascript
// 发送消息
{
    "type": "chat_message",
    "content": "消息内容",
    "message_type": "text"
}

// 正在输入
{
    "type": "typing",
    "is_typing": true
}

// 心跳包
{
    "type": "ping",
    "timestamp": 1234567890
}
```

### 接收消息
```javascript
// 聊天消息
{
    "type": "chat_message",
    "id": 123,
    "sender": "用户名",
    "content": "消息内容",
    "created_at": "2025-01-17T10:30:00Z"
}

// 系统消息
{
    "type": "system_message",
    "message": "系统通知内容"
}

// 正在输入状态
{
    "type": "typing",
    "user": "用户名",
    "is_typing": true
}
```

## 🗄️ 数据库表结构

### chat_rooms
- id, name, description, room_type, status
- created_by, max_members, allow_guest
- allow_file_upload, allow_image_upload, allow_emoji, allow_mention
- created_at, updated_at, last_activity
- member_count, message_count

### chat_room_members
- id, chatroom_id, user_id, status
- muted_until, mute_reason, muted_by
- joined_at, last_seen, message_count

### chat_messages
- id, chatroom_id, sender_id, message_type
- content, content_html, attachment
- reply_to_id, is_edited, edited_at
- is_deleted, deleted_at, deleted_by
- created_at, updated_at, like_count, reply_count

### chat_room_moderators
- id, chatroom_id, user_id, permission_level
- granted_by, granted_at

## 🚀 部署说明

### 1. 数据库迁移
```bash
python manage.py makemigrations chat
python manage.py migrate
```

### 2. 创建默认聊天室
```bash
python manage.py create_default_chatrooms --admin-username admin
```

### 3. 启动服务
```bash
# 启动Django服务
python manage.py runserver

# 启动WebSocket服务（如果使用daphne）
daphne -b 0.0.0.0 -p 8000 lottery_django.asgi:application
```

## 🔒 安全特性

- ✅ JWT身份验证
- ✅ WebSocket连接验证
- ✅ 权限检查中间件
- ✅ 消息内容过滤
- ✅ 文件上传限制
- ✅ 频率限制保护

## 📊 性能优化

- ✅ 数据库索引优化
- ✅ Redis缓存支持
- ✅ WebSocket连接池
- ✅ 消息分页加载
- ✅ 静态文件压缩

## 🧪 测试

运行聊天室系统测试：
```bash
python test_chat_system.py
```

测试覆盖：
- ✅ 聊天室创建和管理
- ✅ 消息发送和接收
- ✅ 权限控制
- ✅ WebSocket连接
- ✅ API接口功能

## 📝 使用示例

### 前端JavaScript示例
```javascript
// 连接WebSocket
const ws = new WebSocket('ws://localhost:8000/ws/chat/1/');

// 发送消息
ws.send(JSON.stringify({
    type: 'chat_message',
    content: '你好！',
    message_type: 'text'
}));

// 接收消息
ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    if (data.type === 'chat_message') {
        console.log(`${data.sender}: ${data.content}`);
    }
};
```

### Python API调用示例
```python
import requests

# 创建聊天室
response = requests.post('http://localhost:8000/api/chat/rooms/create/', {
    'name': '测试聊天室',
    'description': '这是一个测试聊天室',
    'room_type': 'public'
}, headers={'Authorization': 'Bearer your_jwt_token'})

# 发送消息
response = requests.post('http://localhost:8000/api/chat/rooms/1/send/', {
    'content': '你好，这是一条测试消息！',
    'message_type': 'text'
}, headers={'Authorization': 'Bearer your_jwt_token'})
```

## 🎉 总结

聊天室系统已成功集成到彩票投注平台中，提供了完整的实时通信功能。系统支持：

- 🏠 **多聊天室管理** - 支持创建和管理多个聊天室
- 👥 **用户权限控制** - 管理员可以禁言、封禁用户
- 💬 **实时消息推送** - WebSocket实现真正的实时通信
- 📱 **响应式界面** - 支持PC和移动端访问
- 🔒 **安全可靠** - 完整的身份验证和权限控制
- ⚡ **高性能** - 优化的数据库查询和缓存机制

聊天室系统现已准备就绪，可以为用户提供良好的交流体验！
