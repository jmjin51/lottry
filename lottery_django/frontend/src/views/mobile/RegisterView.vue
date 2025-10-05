<template>
  <div class="mobile-register">
    <!-- 头部Logo -->
    <div class="register-header">
      <div class="logo">
        <el-icon size="48" color="#667eea"><Trophy /></el-icon>
        <h1>彩票投注系统</h1>
      </div>
      <p class="subtitle">创建您的账户，开始投注之旅</p>
    </div>

    <!-- 注册表单 -->
    <div class="register-form">
      <el-form
        ref="registerFormRef"
        :model="registerForm"
        :rules="registerRules"
        label-width="0"
        size="large">
        
        <el-form-item prop="username">
          <el-input
            v-model="registerForm.username"
            placeholder="请输入用户名"
            prefix-icon="User"
            clearable />
        </el-form-item>

        <el-form-item prop="phone">
          <el-input
            v-model="registerForm.phone"
            placeholder="请输入手机号"
            prefix-icon="Phone"
            clearable />
        </el-form-item>

        <el-form-item prop="smsCode">
          <div class="sms-container">
            <el-input
              v-model="registerForm.smsCode"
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

        <el-form-item prop="password">
          <el-input
            v-model="registerForm.password"
            type="password"
            placeholder="请输入密码"
            prefix-icon="Lock"
            show-password
            clearable />
        </el-form-item>

        <el-form-item prop="confirmPassword">
          <el-input
            v-model="registerForm.confirmPassword"
            type="password"
            placeholder="请确认密码"
            prefix-icon="Lock"
            show-password
            clearable />
        </el-form-item>

        <el-form-item prop="inviteCode">
          <el-input
            v-model="registerForm.inviteCode"
            placeholder="邀请码（选填）"
            prefix-icon="UserFilled"
            clearable />
        </el-form-item>

        <el-form-item>
          <div class="form-options">
            <el-checkbox v-model="agreeTerms">
              我已阅读并同意
              <el-button type="text" @click="showTerms = true">《用户协议》</el-button>
              和
              <el-button type="text" @click="showPrivacy = true">《隐私政策》</el-button>
            </el-checkbox>
          </div>
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            :loading="loading"
            @click="handleRegister"
            class="register-btn">
            {{ loading ? '注册中...' : '立即注册' }}
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 登录链接 -->
    <div class="login-link">
      <span>已有账号？</span>
      <el-button type="text" @click="goToLogin">立即登录</el-button>
    </div>

    <!-- 用户协议弹窗 -->
    <el-dialog
      v-model="showTerms"
      title="用户协议"
      width="90%"
      class="mobile-dialog">
      <div class="terms-content">
        <h3>用户协议</h3>
        <p>欢迎使用彩票投注系统！在使用本服务前，请仔细阅读以下条款：</p>
        
        <h4>1. 服务说明</h4>
        <p>本平台提供彩票投注服务，用户需遵守相关法律法规。</p>
        
        <h4>2. 用户责任</h4>
        <p>用户应确保提供的信息真实有效，不得进行违法违规行为。</p>
        
        <h4>3. 平台责任</h4>
        <p>平台将保护用户隐私，提供安全可靠的服务。</p>
        
        <h4>4. 免责声明</h4>
        <p>用户投注风险自负，平台不承担任何投资损失。</p>
      </div>
    </el-dialog>

    <!-- 隐私政策弹窗 -->
    <el-dialog
      v-model="showPrivacy"
      title="隐私政策"
      width="90%"
      class="mobile-dialog">
      <div class="privacy-content">
        <h3>隐私政策</h3>
        <p>我们重视您的隐私保护，以下是我们的隐私政策：</p>
        
        <h4>1. 信息收集</h4>
        <p>我们仅收集必要的用户信息，用于提供服务。</p>
        
        <h4>2. 信息使用</h4>
        <p>您的信息仅用于账户管理和服务提供，不会泄露给第三方。</p>
        
        <h4>3. 信息保护</h4>
        <p>我们采用先进的安全技术保护您的个人信息。</p>
        
        <h4>4. 信息共享</h4>
        <p>未经您同意，我们不会与第三方共享您的个人信息。</p>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Trophy } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const router = useRouter()

// 响应式数据
const loading = ref(false)
const smsCountdown = ref(0)
const agreeTerms = ref(false)
const showTerms = ref(false)
const showPrivacy = ref(false)

// 表单引用
const registerFormRef = ref()

// 注册表单
const registerForm = reactive({
  username: '',
  phone: '',
  smsCode: '',
  password: '',
  confirmPassword: '',
  inviteCode: ''
})

// 表单验证规则
const registerRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度为3-20个字符', trigger: 'blur' }
  ],
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: 'blur' }
  ],
  smsCode: [
    { required: true, message: '请输入短信验证码', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度为6-20个字符', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        if (value !== registerForm.password) {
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
const sendSmsCode = () => {
  if (!registerForm.phone) {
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

const handleRegister = async () => {
  try {
    await registerFormRef.value.validate()
    
    if (!agreeTerms.value) {
      ElMessage.error('请先同意用户协议和隐私政策')
      return
    }
    
    loading.value = true
    
    // 模拟注册请求
    await new Promise(resolve => setTimeout(resolve, 2000))
    
    ElMessage.success('注册成功！')
    
    // 跳转到登录页
    router.push('/mobile/login')
    
  } catch (error) {
    console.error('注册失败:', error)
    ElMessage.error('注册失败，请检查输入信息')
  } finally {
    loading.value = false
  }
}

const goToLogin = () => {
  router.push('/mobile/login')
}

// 生命周期
onMounted(() => {
  // 初始化
})
</script>

<style scoped>
.mobile-register {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  flex-direction: column;
  padding: 20px;
}

.register-header {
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

.register-form {
  background: white;
  border-radius: 16px;
  padding: 24px;
  margin-bottom: 24px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
}

.register-form .el-form-item {
  margin-bottom: 20px;
}

.register-form .el-form-item:last-child {
  margin-bottom: 0;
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

.form-options {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.form-options .el-checkbox {
  font-size: 14px;
  line-height: 1.4;
}

.register-btn {
  width: 100%;
  height: 48px;
  font-size: 16px;
  font-weight: 600;
}

.login-link {
  text-align: center;
  color: white;
  font-size: 14px;
}

.login-link .el-button {
  color: white;
  font-weight: 600;
}

/* 弹窗内容样式 */
.terms-content,
.privacy-content {
  padding: 16px 0;
  max-height: 60vh;
  overflow-y: auto;
}

.terms-content h3,
.privacy-content h3 {
  margin: 0 0 16px 0;
  font-size: 18px;
  color: #333;
}

.terms-content h4,
.privacy-content h4 {
  margin: 16px 0 8px 0;
  font-size: 16px;
  color: #333;
}

.terms-content p,
.privacy-content p {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #666;
  line-height: 1.5;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .mobile-register {
    padding: 16px;
  }
  
  .register-form {
    padding: 20px;
  }
  
  .logo h1 {
    font-size: 24px;
  }
  
  .sms-container {
    flex-direction: column;
    gap: 8px;
  }
  
  .sms-container .el-button {
    width: 100%;
  }
}
</style>
