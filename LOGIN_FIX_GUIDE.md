# 登录问题修复指南

## 🔍 问题诊断

您遇到的问题：
- **错误**: `POST http://localhost:1667/api/auth/token/ 400 (Bad Request)`
- **原因**: 前端API请求没有正确使用Vite的proxy代理

## ✅ 已修复的问题

### 1. 前端API配置修复

**文件**: `wap/src/api/request.js`

```javascript
// 修复前: 直接使用环境变量，绕过了proxy
baseURL: import.meta.env.VITE_API_BASE_URL || '/api',

// 修复后: 开发环境使用相对路径，通过proxy代理到Django
baseURL: import.meta.env.MODE === 'development' ? '/api' : import.meta.env.VITE_API_BASE_URL || '/api',
```

**工作原理**:
- 开发环境: 请求 `/api/auth/token/` → Vite Proxy → `http://localhost:8000/api/auth/token/`
- 生产环境: 请求 `http://生产域名/api/auth/token/`

## 🚀 完整启动步骤

### 步骤1: 启动Django后端 (端口8000)

```powershell
# 在 PowerShell 中执行
cd lottery_django
python manage.py runserver 0.0.0.0:8000
```

**验证后端运行**:
- 访问: http://localhost:8000
- 应该看到Django的重定向或后台页面

### 步骤2: 测试登录API

```powershell
# 在项目根目录执行
python test_login_api_simple.py
```

**期望输出**:
```
✅ Django服务器正在运行
✅ 登录成功!
Access Token: eyJ0eXAiOiJKV1QiLCJhbGc...
```

### 步骤3: 启动前端应用 (端口1667)

```powershell
# 打开新的 PowerShell 窗口
cd wap
npm run dev
```

**验证前端运行**:
- 访问: http://localhost:1667
- 应该看到前端首页

### 步骤4: 测试登录功能

1. 访问: http://localhost:1667/login
2. 输入测试账号:
   - **用户名**: `testuser001`
   - **密码**: `test123456`
3. 点击"登录"按钮

## 📋 测试账号列表

| 用户名 | 密码 | 昵称 | 余额 | 积分 | 等级 |
|--------|------|------|------|------|------|
| testuser001 | test123456 | 测试用户001 | 1000.00 | 1000 | 青铜 |
| testuser002 | test123456 | 测试用户002 | 2000.00 | 2000 | 青铜 |
| testuser003 | test123456 | 测试用户003 | 5000.00 | 5000 | 青铜 |
| testuser004 | test123456 | 测试用户004 | 10000.00 | 10000 | 青铜 |

## 🔧 Vite Proxy配置说明

**文件**: `wap/vite.config.js`

```javascript
server: {
  port: 1667,
  proxy: {
    '/api': {
      target: 'http://localhost:8000',  // Django后端地址
      changeOrigin: true,
      secure: false
    }
  }
}
```

**请求流程**:
```
浏览器 → http://localhost:1667/api/auth/token/
       ↓
Vite Proxy → http://localhost:8000/api/auth/token/
       ↓
Django 后端处理请求
```

## 🐛 常见问题排查

### 问题1: 仍然收到400错误

**检查点**:
1. Django服务器是否在8000端口运行
2. 前端是否重新加载（Ctrl+Shift+R 强制刷新）
3. 浏览器开发者工具Network标签，查看实际请求地址

### 问题2: 连接被拒绝

**解决方案**:
```powershell
# 检查Django服务器
netstat -ano | findstr :8000

# 如果没有输出，说明Django未运行，需要启动
cd lottery_django
python manage.py runserver 0.0.0.0:8000
```

### 问题3: 测试用户不存在

**解决方案**:
```powershell
cd lottery_django
python create_test_user.py
```

### 问题4: CORS跨域错误

**检查**: Django的CORS配置已经包含了1667端口
```python
# lottery_django/settings.py
CORS_ALLOWED_ORIGINS = [
    "http://localhost:1667",  # ✅ 已配置
    "http://127.0.0.1:1667",  # ✅ 已配置
]
```

## 📊 调试技巧

### 查看前端请求

打开浏览器开发者工具 (F12):
1. 切换到 **Network** 标签
2. 输入用户名密码，点击登录
3. 查看 `token/` 请求:
   - **Request URL**: 应该是 `http://localhost:1667/api/auth/token/`
   - **Status**: 应该是 `200 OK`
   - **Response**: 应该包含 `access` 和 `refresh` token

### 查看Django日志

Django运行窗口会显示每个请求:
```
[15/Jan/2025 10:30:45] "POST /api/auth/token/ HTTP/1.1" 200 512
```

### 查看前端控制台

浏览器控制台 (F12 → Console):
- 如果成功: `登录成功`
- 如果失败: 会显示错误信息

## 🎯 验证成功的标志

1. ✅ Django后端在8000端口正常运行
2. ✅ 前端应用在1667端口正常运行
3. ✅ 登录后看到"登录成功"提示
4. ✅ 自动跳转到首页 `/home`
5. ✅ 浏览器Network显示200状态码

## 📞 需要帮助?

如果仍然遇到问题:
1. 运行测试脚本: `python test_login_api_simple.py`
2. 提供完整的错误信息
3. 检查Django运行窗口的日志
4. 检查浏览器控制台的错误信息


