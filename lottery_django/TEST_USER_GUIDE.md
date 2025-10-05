# 测试用户注册完成指南

## ✅ 测试用户创建成功

### 📋 可用的测试用户

| 用户名 | 密码 | 昵称 | 余额 | 积分 | 等级 | 会员编号 | 邀请码 |
|--------|------|------|------|------|------|----------|--------|
| testuser001 | test123456 | 测试用户001 | 1000.00 | 1000 | 青铜 | M202509247797 | EKFK4HQ7 |
| testuser002 | test123456 | 测试用户002 | 2000.00 | 2000 | 青铜 | M202509245152 | 7W5DLUTW |
| testuser003 | test123456 | 测试用户003 | 5000.00 | 5000 | 青铜 | M202509245335 | U8P573YS |
| testuser004 | test123456 | 测试用户004 | 10000.00 | 10000 | 青铜 | M202509246211 | BM3ZVN23 |
| testuser123 | test123456 | 测试用户 | 0.00 | 0 | 白银 | M202509198821 | - |

### 🔗 登录地址

#### 手机App登录
- **地址**: http://localhost:5173/mobile/login
- **功能**: 用户端应用登录
- **测试页面**: `test_mobile_login.html`

#### 管理后台
- **地址**: http://localhost:5173/admin/dashboard
- **功能**: 管理员后台系统

#### 系统首页
- **地址**: http://localhost:5173/
- **功能**: 功能选择页面

### 🧪 测试功能

#### 1. 用户登录测试
```bash
# 运行登录测试脚本
python test_user_login.py
```

#### 2. 手机App测试
1. 打开浏览器访问: http://localhost:5173/mobile/login
2. 使用测试用户登录
3. 测试各个功能模块

#### 3. 管理后台测试
1. 打开浏览器访问: http://localhost:5173/admin/dashboard
2. 使用管理员账号登录
3. 测试管理功能

### 📱 手机App功能模块

#### 主要页面
- **首页** (`/mobile/home`): 系统概览和快速操作
- **彩票** (`/mobile/lottery`): 彩票投注功能
- **投注** (`/mobile/betting`): 投注管理
- **聊天** (`/mobile/chat`): 用户交流
- **个人中心** (`/mobile/profile`): 用户信息管理

#### 认证页面
- **登录** (`/mobile/login`): 用户登录
- **注册** (`/mobile/register`): 用户注册

### 🔧 技术信息

#### 用户模型字段
- `username`: 用户名
- `password`: 密码
- `nickname`: 昵称
- `email`: 邮箱
- `mobile`: 手机号
- `money`: 余额
- `points`: 积分
- `level`: 等级 (bronze/silver/gold/platinum/diamond)
- `status`: 状态 (active/inactive/suspended/banned)
- `member_id`: 会员编号
- `invite_code`: 邀请码

#### 用户等级系统
- **青铜** (bronze): 0-999积分
- **白银** (silver): 1000-4999积分
- **黄金** (gold): 5000-9999积分
- **铂金** (platinum): 10000-49999积分
- **钻石** (diamond): 50000+积分

### 🚀 启动服务

#### 前端服务
```bash
# 方法1: 使用批处理文件
start_mobile_app.bat

# 方法2: 使用PowerShell脚本
.\start_frontend.ps1

# 方法3: 手动启动
cd frontend
npm run dev
```

#### 后端服务
```bash
# 启动Django服务器
python manage.py runserver
```

### 📝 测试脚本

#### 创建用户脚本
- `create_test_user.py`: 创建测试用户
- `create_more_test_users.py`: 创建更多测试用户
- `test_user_login.py`: 测试用户登录功能

#### 测试页面
- `test_mobile_login.html`: 手机App登录测试页面

### 🎯 测试建议

#### 1. 基础功能测试
- [ ] 用户登录/登出
- [ ] 用户注册
- [ ] 密码修改
- [ ] 个人信息管理

#### 2. 手机App测试
- [ ] 首页功能
- [ ] 彩票投注
- [ ] 投注管理
- [ ] 聊天功能
- [ ] 个人中心

#### 3. 管理后台测试
- [ ] 用户管理
- [ ] 数据统计
- [ ] 系统配置

### 🔍 故障排除

#### 常见问题
1. **前端服务无法启动**: 检查Node.js和npm是否正确安装
2. **后端服务无法启动**: 检查Django环境是否正确配置
3. **用户登录失败**: 检查数据库连接和用户数据
4. **页面无法访问**: 检查服务是否正在运行

#### 调试方法
1. 查看浏览器控制台错误信息
2. 检查Django日志文件
3. 使用测试脚本验证功能
4. 检查数据库连接状态

### 📞 技术支持

如果遇到问题，请检查：
1. 所有服务是否正在运行
2. 数据库连接是否正常
3. 前端和后端服务端口是否正确
4. 用户数据是否正确创建

---

**🎉 测试用户注册完成！现在可以开始测试系统功能了。**
