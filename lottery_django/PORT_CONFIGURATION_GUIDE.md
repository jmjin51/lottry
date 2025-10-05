# 端口配置指南

## ✅ 正确的端口配置

### 🌐 服务器端口配置

#### **Django后端服务器**
- **端口**: 8000
- **地址**: http://localhost:8000
- **API端点**: http://localhost:8000/api/user/login/

#### **Vue前端服务器**
- **端口**: 3000 (不是5173)
- **地址**: http://localhost:3000
- **手机App登录**: http://localhost:3000/mobile/login

### 🔧 前端代理配置

在 `frontend/vite.config.js` 中配置了代理：

```javascript
server: {
  port: 3000,  // 前端运行在3000端口
  host: true,
  proxy: {
    '/api': {
      target: 'http://localhost:8000',  // 代理到Django服务器
      changeOrigin: true,
      secure: false
    },
    '/ws': {
      target: 'ws://localhost:8000',  // WebSocket代理
      ws: true,
      changeOrigin: true
    }
  }
}
```

### 📱 访问地址

#### **主要访问地址**
- **前端首页**: http://localhost:3000/
- **手机App登录**: http://localhost:3000/mobile/login
- **管理后台**: http://localhost:3000/admin/dashboard
- **聊天室**: http://localhost:3000/chat

#### **API地址**
- **Django API**: http://localhost:8000/api/user/login/
- **前端代理API**: http://localhost:3000/api/user/login/ (自动代理到Django)

### 🚀 启动方法

#### **1. 启动Django服务器**
```bash
python manage.py runserver
# 或
python manage.py runserver 0.0.0.0:8000
```

#### **2. 启动前端服务器**
```bash
cd frontend
npm run dev
```

### 🧪 测试验证

#### **1. 测试Django API**
```bash
python test_login_final.py
```

#### **2. 测试前端登录**
1. 打开浏览器访问: http://localhost:3000/mobile/login
2. 使用测试用户登录：
   - 用户名: `testuser001`
   - 密码: `test123456`
3. 验证是否成功跳转

### 📋 测试用户

| 用户名 | 密码 | 昵称 | 余额 | 积分 | 等级 |
|--------|------|------|------|------|------|
| testuser001 | test123456 | 测试用户001 | 1000.00 | 1000 | 青铜 |
| testuser002 | test123456 | 测试用户002 | 2000.00 | 2000 | 青铜 |
| testuser003 | test123456 | 测试用户003 | 5000.00 | 5000 | 青铜 |
| testuser004 | test123456 | 测试用户004 | 10000.00 | 10000 | 青铜 |

### 🔧 故障排除

#### **如果遇到端口冲突**
1. **检查端口占用**:
   ```bash
   # Windows
   netstat -ano | findstr :3000
   netstat -ano | findstr :8000
   ```

2. **修改端口配置**:
   ```javascript
   // frontend/vite.config.js
   server: {
     port: 3001,  // 改为其他端口
     // ...
   }
   ```

#### **如果代理不工作**
1. **检查Django服务器是否运行在8000端口**
2. **检查前端服务器是否运行在3000端口**
3. **检查代理配置是否正确**

### 📞 技术支持

如果遇到问题，请检查：
1. Django服务器是否在8000端口运行
2. 前端服务器是否在3000端口运行
3. 代理配置是否正确
4. 浏览器控制台是否有错误信息

### 🎯 预期结果

现在应该：
1. ✅ 前端运行在3000端口
2. ✅ Django运行在8000端口
3. ✅ 前端代理API请求到Django
4. ✅ 登录功能正常工作
5. ✅ 页面跳转正常

---

**🎉 端口配置正确！前端运行在3000端口，Django运行在8000端口。**
