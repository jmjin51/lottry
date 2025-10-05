# 手机App前端开发指南

## 📱 概述

手机App前端基于Vue3 + Element Plus开发，提供完整的移动端彩票投注系统用户界面。

## 🏗️ 架构设计

### 技术栈
- **Vue 3** - 渐进式JavaScript框架
- **Element Plus** - Vue 3 UI组件库
- **Vue Router** - 官方路由管理器
- **Pinia** - Vue状态管理库
- **Vite** - 快速构建工具

### 项目结构
```
frontend/src/
├── views/mobile/           # 手机App页面
│   ├── MobileLayout.vue   # 主布局组件
│   ├── HomeView.vue       # 首页
│   ├── LotteryView.vue    # 彩票页面
│   ├── BettingView.vue    # 投注页面
│   ├── ChatView.vue       # 聊天页面
│   ├── ProfileView.vue    # 个人中心
│   ├── LoginView.vue      # 登录页面
│   └── RegisterView.vue   # 注册页面
├── router/
│   └── mobile.js          # 手机App路由配置
└── stores/
    └── user.js            # 用户状态管理
```

## 🚀 功能特性

### 1. 响应式设计
- 适配各种手机屏幕尺寸
- 支持横屏和竖屏模式
- 优化的触摸交互体验

### 2. 核心功能
- **首页**: 用户信息、快捷功能、最新开奖、热门推荐
- **彩票**: 彩票类型选择、开奖结果、历史数据
- **投注**: 单式/复式/胆拖投注、投注设置、确认投注
- **聊天**: 聊天室列表、实时消息、在线成员
- **个人中心**: 用户信息、账户管理、系统设置

### 3. 用户体验
- 流畅的页面切换动画
- 直观的底部导航栏
- 智能的表单验证
- 友好的错误提示

## 📱 页面说明

### 首页 (HomeView.vue)
- 用户信息卡片显示
- 快捷功能入口
- 最新开奖结果
- 热门推荐内容
- 账户充值功能

### 彩票页面 (LotteryView.vue)
- 彩票类型标签切换
- 彩票列表展示
- 开奖结果查看
- 历史开奖查询
- 投注入口

### 投注页面 (BettingView.vue)
- 彩票类型选择
- 投注方式切换（单式/复式/胆拖）
- 号码选择界面
- 投注设置配置
- 投注确认流程

### 聊天页面 (ChatView.vue)
- 聊天室列表
- 实时消息显示
- 消息发送功能
- 在线成员查看
- 聊天室信息

### 个人中心 (ProfileView.vue)
- 用户信息展示
- 功能菜单导航
- 账户管理功能
- 系统设置选项
- 退出登录

## 🎨 设计规范

### 颜色方案
```css
/* 主色调 */
--primary-color: #667eea;
--primary-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);

/* 辅助色 */
--success-color: #2ed573;
--warning-color: #ffa502;
--danger-color: #ff4757;
--info-color: #3742fa;

/* 中性色 */
--text-primary: #333;
--text-secondary: #666;
--text-disabled: #999;
--border-color: #e0e0e0;
--background: #f5f5f5;
```

### 字体规范
```css
/* 标题字体 */
.title-large: 24px, font-weight: 700
.title-medium: 18px, font-weight: 600
.title-small: 16px, font-weight: 500

/* 正文字体 */
.body-large: 16px, font-weight: 400
.body-medium: 14px, font-weight: 400
.body-small: 12px, font-weight: 400
```

### 间距规范
```css
/* 内边距 */
.padding-large: 24px
.padding-medium: 16px
.padding-small: 12px
.padding-xs: 8px

/* 外边距 */
.margin-large: 24px
.margin-medium: 16px
.margin-small: 12px
.margin-xs: 8px
```

## 🔧 开发指南

### 启动开发服务器
```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

### 构建生产版本
```bash
# 构建生产版本
npm run build

# 预览构建结果
npm run preview
```

### 代码规范
```bash
# 代码格式化
npm run format

# 代码检查
npm run lint
```

## 📱 移动端优化

### 1. 触摸优化
- 按钮最小触摸区域 44px
- 适当的触摸反馈
- 防止意外触摸

### 2. 性能优化
- 图片懒加载
- 组件按需加载
- 路由懒加载
- 代码分割

### 3. 网络优化
- 请求缓存策略
- 离线数据存储
- 网络状态检测
- 错误重试机制

## 🧪 测试指南

### 功能测试
1. 用户注册/登录流程
2. 彩票数据展示
3. 投注功能完整性
4. 聊天功能正常性
5. 个人中心功能

### 兼容性测试
1. iOS Safari浏览器
2. Android Chrome浏览器
3. 微信内置浏览器
4. 不同屏幕尺寸适配

### 性能测试
1. 页面加载速度
2. 内存使用情况
3. 网络请求优化
4. 动画流畅度

## 🚀 部署指南

### 开发环境
```bash
# 启动开发服务器
npm run dev
# 访问: http://localhost:5173
```

### 生产环境
```bash
# 构建生产版本
npm run build
# 部署到服务器
```

### 移动端访问
1. 确保服务器支持HTTPS
2. 配置正确的域名
3. 优化移动端性能
4. 测试各种设备兼容性

## 📞 技术支持

### 常见问题
1. **页面无法加载**: 检查网络连接和服务器状态
2. **样式显示异常**: 清除浏览器缓存
3. **功能无法使用**: 检查JavaScript控制台错误
4. **登录失败**: 验证用户名和密码

### 调试方法
1. 使用浏览器开发者工具
2. 查看控制台错误信息
3. 检查网络请求状态
4. 验证数据格式正确性

---

**注意**: 手机App需要与后端API配合使用，确保后端服务正常运行。
