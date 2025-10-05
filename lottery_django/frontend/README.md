# 彩票投注系统聊天室前端

基于 Vue 3 + Element Plus + Pinia 构建的现代化聊天室前端应用。

## 🚀 技术栈

- **Vue 3** - 渐进式 JavaScript 框架
- **Element Plus** - Vue 3 组件库
- **Pinia** - Vue 状态管理
- **Vue Router** - 官方路由管理器
- **Axios** - HTTP 客户端
- **Vite** - 构建工具

## 📦 功能特性

### 🎯 核心功能
- ✅ **实时聊天** - WebSocket 实时消息推送
- ✅ **多聊天室** - 支持创建和管理多个聊天室
- ✅ **成员管理** - 禁言、解除禁言、封禁功能
- ✅ **权限控制** - 管理员分级权限管理
- ✅ **消息管理** - 发送、编辑、删除、回复消息
- ✅ **正在输入** - 实时显示用户输入状态

### 🎨 界面特性
- ✅ **响应式设计** - 适配桌面和移动设备
- ✅ **现代化UI** - 基于 Element Plus 的美观界面
- ✅ **深色主题** - 支持主题切换
- ✅ **动画效果** - 流畅的交互动画
- ✅ **消息通知** - 桌面通知支持

### 🔧 技术特性
- ✅ **TypeScript 支持** - 类型安全
- ✅ **组件化开发** - 可复用的 Vue 组件
- ✅ **状态管理** - Pinia 集中状态管理
- ✅ **路由守卫** - 权限控制和页面保护
- ✅ **错误处理** - 完善的错误处理机制

## 🛠️ 开发环境

### 环境要求
- Node.js >= 16.0.0
- npm >= 8.0.0 或 yarn >= 1.22.0

### 安装依赖
```bash
cd frontend
npm install
# 或
yarn install
```

### 开发服务器
```bash
npm run dev
# 或
yarn dev
```

访问 http://localhost:3000

### 构建生产版本
```bash
npm run build
# 或
yarn build
```

### 预览生产版本
```bash
npm run preview
# 或
yarn preview
```

## 📁 项目结构

```
frontend/
├── public/                 # 静态资源
├── src/
│   ├── api/               # API 接口
│   │   └── chat.js        # 聊天室 API
│   ├── components/         # Vue 组件
│   │   └── chat/          # 聊天室组件
│   │       ├── ChatRoom.vue
│   │       ├── ChatRoomList.vue
│   │       └── MemberManagement.vue
│   ├── stores/            # Pinia 状态管理
│   │   ├── chat.js        # 聊天室状态
│   │   └── user.js        # 用户状态
│   ├── utils/             # 工具函数
│   │   ├── request.js     # HTTP 请求封装
│   │   └── date.js        # 日期工具
│   ├── views/             # 页面组件
│   │   ├── chat/          # 聊天室页面
│   │   ├── auth/          # 认证页面
│   │   └── error/         # 错误页面
│   ├── router/            # 路由配置
│   ├── App.vue            # 根组件
│   └── main.js            # 入口文件
├── index.html             # HTML 模板
├── vite.config.js        # Vite 配置
└── package.json           # 项目配置
```

## 🔌 API 接口

### 聊天室接口
- `GET /api/chat/rooms/` - 获取聊天室列表
- `POST /api/chat/rooms/create/` - 创建聊天室
- `GET /api/chat/rooms/{id}/` - 获取聊天室详情
- `POST /api/chat/rooms/{id}/join/` - 加入聊天室
- `POST /api/chat/rooms/{id}/leave/` - 离开聊天室

### 消息接口
- `GET /api/chat/rooms/{id}/messages/` - 获取消息列表
- `POST /api/chat/rooms/{id}/send/` - 发送消息
- `POST /api/chat/messages/{id}/edit/` - 编辑消息
- `POST /api/chat/messages/{id}/delete/` - 删除消息

### 成员管理接口
- `GET /api/chat/rooms/{id}/members/` - 获取成员列表
- `POST /api/chat/rooms/{id}/members/{user_id}/mute/` - 禁言成员
- `POST /api/chat/rooms/{id}/members/{user_id}/unmute/` - 解除禁言
- `POST /api/chat/rooms/{id}/members/{user_id}/ban/` - 封禁成员
- `POST /api/chat/rooms/{id}/members/{user_id}/unban/` - 解除封禁

## 🌐 WebSocket 连接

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
  "message_type": "text",
  "reply_to": 123
}

// 正在输入
{
  "type": "typing",
  "is_typing": true
}

// 心跳包
{
  "type": "ping",
  "timestamp": 1640995200000
}
```

### 接收消息
```javascript
// 聊天消息
{
  "type": "chat_message",
  "id": 123,
  "content": "消息内容",
  "sender_id": 1,
  "sender_username": "用户名",
  "created_at": "2023-01-01T00:00:00Z"
}

// 正在输入
{
  "type": "typing",
  "user": "用户名",
  "is_typing": true
}

// 系统消息
{
  "type": "system_message",
  "message": "系统通知内容"
}
```

## 🎨 主题定制

### 颜色变量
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
所有组件都支持 Element Plus 的主题定制，可以通过 CSS 变量或 SCSS 变量进行自定义。

## 📱 响应式设计

### 断点设置
- **桌面端**: >= 1200px
- **平板端**: 768px - 1199px
- **移动端**: < 768px

### 适配特性
- 聊天室列表在移动端自动折叠
- 消息输入框适配不同屏幕尺寸
- 触摸友好的交互设计

## 🔒 安全特性

### 认证机制
- JWT Token 认证
- 自动刷新 Token
- 登录状态持久化

### 权限控制
- 路由级权限控制
- 组件级权限控制
- API 级权限验证

### 数据安全
- XSS 防护
- CSRF 防护
- 敏感信息加密

## 🚀 部署指南

### 开发环境
```bash
npm run dev
```

### 生产环境
```bash
npm run build
```

构建后的文件在 `dist/` 目录中，可以部署到任何静态文件服务器。

### Docker 部署
```dockerfile
FROM nginx:alpine
COPY dist/ /usr/share/nginx/html/
COPY nginx.conf /etc/nginx/nginx.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

## 🤝 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 联系方式

如有问题或建议，请通过以下方式联系：

- 项目 Issues: [GitHub Issues](https://github.com/your-repo/issues)
- 邮箱: your-email@example.com

---

**注意**: 这是一个演示项目，请根据实际需求进行修改和扩展。
