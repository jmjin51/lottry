# 🎉 聊天室前端系统使用指南

## 📋 系统概述

聊天室前端系统是基于 **Vue 3 + Element Plus + Pinia** 构建的现代化实时聊天应用，与Django后端完美集成，提供完整的聊天室功能。

## 🚀 快速开始

### 1. 环境要求
- **Node.js** >= 16.0.0
- **npm** >= 8.0.0 或 **yarn** >= 1.22.0
- **Django后端** 已启动 (http://localhost:8000)

### 2. 安装依赖
```bash
cd frontend
npm install
```

### 3. 启动开发服务器
```bash
npm run dev
```

### 4. 访问应用
打开浏览器访问: http://localhost:3000

## 🎯 功能特性

### ✨ 核心功能
- ✅ **实时聊天** - WebSocket实时消息推送
- ✅ **多聊天室** - 支持创建和管理多个聊天室
- ✅ **成员管理** - 禁言、解除禁言、封禁功能
- ✅ **权限控制** - 管理员分级权限管理
- ✅ **消息管理** - 发送、编辑、删除、回复消息
- ✅ **正在输入** - 实时显示用户输入状态

### 🎨 界面特性
- ✅ **响应式设计** - 适配桌面和移动设备
- ✅ **现代化UI** - 基于Element Plus的美观界面
- ✅ **流畅动画** - 丰富的交互动画效果
- ✅ **主题一致** - 与系统整体风格统一

## 📁 项目结构

```
frontend/
├── src/
│   ├── components/chat/          # 聊天室组件
│   │   ├── ChatRoom.vue         # 主聊天室组件
│   │   ├── ChatRoomList.vue     # 聊天室列表
│   │   └── MemberManagement.vue # 成员管理
│   ├── views/chat/              # 聊天室页面
│   │   └── ChatView.vue         # 主聊天页面
│   ├── stores/                  # Pinia状态管理
│   │   ├── chat.js              # 聊天室状态
│   │   └── user.js              # 用户状态
│   ├── api/                     # API接口
│   │   └── chat.js              # 聊天室API
│   ├── utils/                   # 工具函数
│   │   ├── request.js           # HTTP请求封装
│   │   └── date.js              # 日期工具
│   └── router/                  # 路由配置
├── package.json                 # 项目配置
├── vite.config.js              # Vite配置
└── index.html                  # HTML入口
```

## 🔌 API接口

### 聊天室管理
```javascript
// 获取聊天室列表
GET /api/chat/rooms/

// 创建聊天室
POST /api/chat/rooms/create/
{
  "name": "聊天室名称",
  "description": "描述",
  "room_type": "public",
  "max_members": 1000
}

// 加入聊天室
POST /api/chat/rooms/{id}/join/

// 离开聊天室
POST /api/chat/rooms/{id}/leave/
```

### 消息管理
```javascript
// 发送消息
POST /api/chat/rooms/{id}/send/
{
  "content": "消息内容",
  "message_type": "text",
  "reply_to": 123
}

// 编辑消息
POST /api/chat/messages/{id}/edit/
{
  "content": "新内容"
}

// 删除消息
POST /api/chat/messages/{id}/delete/
```

### 成员管理
```javascript
// 禁言成员
POST /api/chat/rooms/{id}/members/{user_id}/mute/
{
  "duration": "2024-01-01T00:00:00Z",
  "reason": "禁言原因"
}

// 解除禁言
POST /api/chat/rooms/{id}/members/{user_id}/unmute/

// 封禁成员
POST /api/chat/rooms/{id}/members/{user_id}/ban/
{
  "duration": "2024-01-01T00:00:00Z",
  "reason": "封禁原因"
}
```

## 🌐 WebSocket通信

### 连接地址
```
ws://localhost:8000/ws/chat/{room_id}/
```

### 消息格式

#### 发送消息
```javascript
{
  "type": "chat_message",
  "content": "消息内容",
  "message_type": "text",
  "reply_to": 123
}
```

#### 正在输入
```javascript
{
  "type": "typing",
  "is_typing": true
}
```

#### 心跳包
```javascript
{
  "type": "ping",
  "timestamp": 1640995200000
}
```

### 接收消息

#### 聊天消息
```javascript
{
  "type": "chat_message",
  "id": 123,
  "content": "消息内容",
  "sender_id": 1,
  "sender_username": "用户名",
  "created_at": "2023-01-01T00:00:00Z"
}
```

#### 正在输入
```javascript
{
  "type": "typing",
  "user": "用户名",
  "is_typing": true
}
```

#### 系统消息
```javascript
{
  "type": "system_message",
  "message": "系统通知内容"
}
```

## 🎨 组件使用

### ChatRoom 组件
```vue
<template>
  <ChatRoom :room-id="selectedRoomId" />
</template>

<script setup>
import ChatRoom from '@/components/chat/ChatRoom.vue'

const selectedRoomId = ref(1)
</script>
```

### ChatRoomList 组件
```vue
<template>
  <ChatRoomList 
    :current-room-id="currentRoomId"
    @room-selected="handleRoomSelected"
  />
</template>

<script setup>
import ChatRoomList from '@/components/chat/ChatRoomList.vue'

const handleRoomSelected = (room) => {
  currentRoomId.value = room.id
}
</script>
```

### MemberManagement 组件
```vue
<template>
  <MemberManagement 
    :room="currentRoom"
    @mute="handleMute"
    @unmute="handleUnmute"
  />
</template>

<script setup>
import MemberManagement from '@/components/chat/MemberManagement.vue'

const handleMute = (userId, duration, reason) => {
  // 处理禁言逻辑
}
</script>
```

## 🔧 状态管理

### Chat Store
```javascript
import { useChatStore } from '@/stores/chat'

const chatStore = useChatStore()

// 加载聊天室列表
await chatStore.loadChatRooms()

// 发送消息
await chatStore.sendMessage(roomId, messageData)

// 加入聊天室
await chatStore.joinRoom(roomId)
```

### User Store
```javascript
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()

// 检查登录状态
if (userStore.isLoggedIn) {
  // 用户已登录
}

// 检查管理员权限
if (userStore.isAdmin) {
  // 用户是管理员
}
```

## 🎯 路由配置

### 路由守卫
```javascript
// 需要认证的路由
{
  path: '/chat',
  component: ChatView,
  meta: { requiresAuth: true }
}

// 公开路由
{
  path: '/login',
  component: LoginView,
  meta: { requiresAuth: false }
}
```

### 页面导航
```javascript
import { useRouter } from 'vue-router'

const router = useRouter()

// 跳转到聊天室
router.push('/chat')

// 跳转到指定聊天室
router.push(`/chat/${roomId}`)
```

## 🎨 主题定制

### CSS变量
```css
:root {
  --el-color-primary: #409eff;
  --el-color-success: #67c23a;
  --el-color-warning: #e6a23c;
  --el-color-danger: #f56c6c;
  --el-color-info: #909399;
}
```

### 组件样式
```vue
<style scoped>
.chat-room {
  /* 自定义样式 */
}

/* Element Plus组件样式覆盖 */
.el-button {
  border-radius: 6px;
}
</style>
```

## 📱 响应式设计

### 断点设置
- **桌面端**: >= 1200px
- **平板端**: 768px - 1199px
- **移动端**: < 768px

### 移动端适配
```vue
<style scoped>
@media (max-width: 768px) {
  .chat-container {
    flex-direction: column;
  }
  
  .chat-sidebar {
    width: 100%;
    height: 200px;
  }
}
</style>
```

## 🔒 安全特性

### 认证机制
- JWT Token认证
- 自动刷新Token
- 登录状态持久化

### 权限控制
- 路由级权限控制
- 组件级权限控制
- API级权限验证

## 🚀 部署指南

### 开发环境
```bash
npm run dev
```

### 生产构建
```bash
npm run build
```

### 预览生产版本
```bash
npm run preview
```

### Docker部署
```dockerfile
FROM nginx:alpine
COPY dist/ /usr/share/nginx/html/
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

## 🐛 常见问题

### Q: WebSocket连接失败
A: 检查Django后端是否启动，WebSocket服务是否正常运行

### Q: API请求失败
A: 检查后端API服务状态，确认CORS配置正确

### Q: 样式显示异常
A: 确认Element Plus样式文件正确加载

### Q: 路由跳转失败
A: 检查路由配置，确认路径正确

## 📞 技术支持

如有问题或建议，请通过以下方式联系：

- 项目Issues: [GitHub Issues](https://github.com/your-repo/issues)
- 邮箱: your-email@example.com

---

**注意**: 这是一个完整的聊天室前端系统，与Django后端完美集成，提供现代化的实时聊天体验。
