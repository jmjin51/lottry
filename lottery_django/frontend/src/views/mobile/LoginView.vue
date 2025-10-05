<template>
  <div class="mobile-login">
    <!-- 头部Logo -->
    <div class="login-header">
      <div class="logo">
        <el-icon size="48" color="#667eea"><Trophy /></el-icon>
        <h1>彩票投注系统</h1>
      </div>
      <p class="subtitle">安全、便捷、专业的彩票投注平台</p>
    </div>

    <!-- 登录表单 -->
    <div class="login-form">
      <el-form
        ref="loginFormRef"
        :model="loginForm"
        :rules="loginRules"
        label-width="0"
        size="large">
        
        <el-form-item prop="username">
          <el-input
            v-model="loginForm.username"
            placeholder="请输入用户名/手机号"
            prefix-icon="User"
            clearable />
        </el-form-item>

        <el-form-item prop="password">
          <el-input
            v-model="loginForm.password"
            type="password"
            placeholder="请输入密码"
            prefix-icon="Lock"
            show-password
            clearable />
        </el-form-item>

        <el-form-item prop="captcha" v-if="showCaptcha">
          <div class="captcha-container">
            <el-input
              v-model="loginForm.captcha"
              placeholder="请输入验证码"
              prefix-icon="Picture" />
            <div class="captcha-image" @click="refreshCaptcha">
              <img v-if="captchaImage" :src="captchaImage" alt="验证码" />
              <span v-else>点击获取</span>
            </div>
          </div>
        </el-form-item>

        <el-form-item>
          <div class="form-options">
            <el-checkbox v-model="rememberMe">记住我</el-checkbox>
            <el-button type="text" @click="forgotPassword">忘记密码？</el-button>
          </div>
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            :loading="loading"
            @click="handleLogin"
            class="login-btn">
            {{ loading ? '登录中...' : '登录' }}
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 其他登录方式 -->
    <div class="other-login">
      <div class="divider">
        <span>其他登录方式</span>
      </div>
      <div class="login-methods">
        <div class="method-item" @click="loginWithWechat">
          <el-icon><ChatDotRound /></el-icon>
          <span>微信登录</span>
        </div>
        <div class="method-item" @click="loginWithQQ">
          <el-icon><Message /></el-icon>
          <span>QQ登录</span>
        </div>
        <div class="method-item" @click="loginWithAlipay">
          <el-icon><CreditCard /></el-icon>
          <span>支付宝登录</span>
        </div>
      </div>
    </div>

    <!-- 注册链接 -->
    <div class="register-link">
      <span>还没有账号？</span>
      <el-button type="text" @click="goToRegister">立即注册</el-button>
    </div>

    <!-- 忘记密码弹窗 -->
    <el-dialog
      v-model="showForgotPassword"
      title="忘记密码"
      width="90%"
      class="mobile-dialog">
      <div class="forgot-password-content">
        <el-form
          ref="forgotFormRef"
          :model="forgotForm"
          :rules="forgotRules"
          label-width="0">
          
          <el-form-item prop="phone">
            <el-input
              v-model="forgotForm.phone"
              placeholder="请输入手机号"
              prefix-icon="Phone" />
          </el-form-item>

          <el-form-item prop="smsCode">
            <div class="sms-container">
              <el-input
                v-model="forgotForm.smsCode"
                placeholder="请输入短信验证码"
                prefix-icon="Message" />
              <el-button
                type="primary"
                :disabled="smsCountdown > 0"
                @click="sendSmsCode">
                {{ smsCountdown > 0 ? `${smsCountdown}s` : '获取验证码' }}
              </el-button>
            </div>
          </el-form-item>

          <el-form-item prop="newPassword">
            <el-input
              v-model="forgotForm.newPassword"
              type="password"
              placeholder="请输入新密码"
              prefix-icon="Lock"
              show-password />
          </el-form-item>

          <el-form-item prop="confirmPassword">
            <el-input
              v-model="forgotForm.confirmPassword"
              type="password"
              placeholder="请确认新密码"
              prefix-icon="Lock"
              show-password />
          </el-form-item>
        </el-form>
      </div>
      <template #footer>
        <el-button @click="showForgotPassword = false">取消</el-button>
        <el-button type="primary" @click="handleForgotPassword">重置密码</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Trophy, ChatDotRound, Message, CreditCard } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'

const router = useRouter()
const userStore = useUserStore()

// 响应式数据
const loading = ref(false)
const showCaptcha = ref(false)
const captchaImage = ref('')
const rememberMe = ref(false)
const showForgotPassword = ref(false)
const smsCountdown = ref(0)

// 表单引用
const loginFormRef = ref()
const forgotFormRef = ref()

// 登录表单
const loginForm = reactive({
  username: '',
  password: '',
  captcha: ''
})

// 忘记密码表单
const forgotForm = reactive({
  phone: '',
  smsCode: '',
  newPassword: '',
  confirmPassword: ''
})

// 表单验证规则
const loginRules = {
  username: [
    { required: true, message: '请输入用户名或手机号', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  captcha: [
    { required: true, message: '请输入验证码', trigger: 'blur' }
  ]
}

const forgotRules = {
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: 'blur' }
  ],
  smsCode: [
    { required: true, message: '请输入短信验证码', trigger: 'blur' }
  ],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        if (value !== forgotForm.newPassword) {
          callback(new Error('两次输入的密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ]
}

// 方法
const handleLogin = async () => {
  try {
    await loginFormRef.value.validate()
    
    loading.value = true
    
    // 调用登录API
    const response = await fetch('/api/user/login/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        username: loginForm.username,
        password: loginForm.password
      })
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      // 保存用户信息和token
      localStorage.setItem('token', data.data.tokens.access)
      localStorage.setItem('refreshToken', data.data.tokens.refresh)
      localStorage.setItem('userInfo', JSON.stringify(data.data.user))
      
      // 设置用户状态
      userStore.setUser(data.data.user)
      
      ElMessage.success('登录成功')
      
      // 跳转到首页
      router.push('/mobile/home')
    } else {
      ElMessage.error(data.message || '登录失败')
    }
    
  } catch (error) {
    console.error('登录失败:', error)
    ElMessage.error('登录失败，请检查网络连接')
  } finally {
    loading.value = false
  }
}

const refreshCaptcha = () => {
  // 模拟获取验证码
  captchaImage.value = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjQwIiB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciPjxyZWN0IHdpZHRoPSIxMDAiIGhlaWdodD0iNDAiIGZpbGw9IiNmMGYwZjAiLz48dGV4dCB4PSI1MCIgeT0iMjUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxOCIgZmlsbD0iIzMzMyIgdGV4dC1hbmNob3I9Im1pZGRsZSI+QUJDMTIzPC90ZXh0Pjwvc3ZnPg=='
}

const forgotPassword = () => {
  showForgotPassword.value = true
}

const sendSmsCode = () => {
  if (!forgotForm.phone) {
    ElMessage.error('请先输入手机号')
    return
  }
  
  // 模拟发送短信
  ElMessage.success('验证码已发送')
  
  // 开始倒计时
  smsCountdown.value = 60
  const timer = setInterval(() => {
    smsCountdown.value--
    if (smsCountdown.value <= 0) {
      clearInterval(timer)
    }
  }, 1000)
}

const handleForgotPassword = async () => {
  try {
    await forgotFormRef.value.validate()
    
    // 模拟重置密码
    ElMessage.success('密码重置成功')
    showForgotPassword.value = false
    
    // 清空表单
    Object.keys(forgotForm).forEach(key => {
      forgotForm[key] = ''
    })
    
  } catch (error) {
    console.error('重置密码失败:', error)
  }
}

const loginWithWechat = () => {
  ElMessage.info('微信登录功能开发中')
}

const loginWithQQ = () => {
  ElMessage.info('QQ登录功能开发中')
}

const loginWithAlipay = () => {
  ElMessage.info('支付宝登录功能开发中')
}

const goToRegister = () => {
  router.push('/mobile/register')
}

// 生命周期
onMounted(() => {
  // 检查是否已登录
  if (userStore.user) {
    router.push('/mobile/home')
  }
})
</script>

<style scoped>
.mobile-login {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  flex-direction: column;
  padding: 20px;
}

.login-header {
  text-align: center;
  color: white;
  margin-bottom: 40px;
  padding-top: 40px;
}

.logo {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}

.logo h1 {
  margin: 0;
  font-size: 28px;
  font-weight: 700;
}

.subtitle {
  margin: 0;
  font-size: 14px;
  opacity: 0.9;
}

.login-form {
  background: white;
  border-radius: 16px;
  padding: 24px;
  margin-bottom: 24px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
}

.login-form .el-form-item {
  margin-bottom: 20px;
}

.login-form .el-form-item:last-child {
  margin-bottom: 0;
}

.captcha-container {
  display: flex;
  gap: 12px;
}

.captcha-image {
  width: 100px;
  height: 40px;
  border: 1px solid #e0e0e0;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  background: #f8f9fa;
  font-size: 12px;
  color: #666;
}

.captcha-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.form-options {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.login-btn {
  width: 100%;
  height: 48px;
  font-size: 16px;
  font-weight: 600;
}

.other-login {
  margin-bottom: 24px;
}

.divider {
  text-align: center;
  margin-bottom: 20px;
  position: relative;
  color: white;
  font-size: 14px;
}

.divider::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 0;
  right: 0;
  height: 1px;
  background: rgba(255, 255, 255, 0.3);
  z-index: 1;
}

.divider span {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 0 16px;
  position: relative;
  z-index: 2;
}

.login-methods {
  display: flex;
  justify-content: center;
  gap: 24px;
}

.method-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  transition: transform 0.3s;
  color: white;
}

.method-item:hover {
  transform: translateY(-2px);
}

.method-item .el-icon {
  font-size: 24px;
}

.method-item span {
  font-size: 12px;
}

.register-link {
  text-align: center;
  color: white;
  font-size: 14px;
}

.register-link .el-button {
  color: white;
  font-weight: 600;
}

/* 忘记密码弹窗样式 */
.forgot-password-content {
  padding: 16px 0;
}

.sms-container {
  display: flex;
  gap: 12px;
}

.sms-container .el-input {
  flex: 1;
}

.sms-container .el-button {
  white-space: nowrap;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .mobile-login {
    padding: 16px;
  }
  
  .login-form {
    padding: 20px;
  }
  
  .logo h1 {
    font-size: 24px;
  }
  
  .login-methods {
    gap: 16px;
  }
  
  .method-item .el-icon {
    font-size: 20px;
  }
}
</style>
