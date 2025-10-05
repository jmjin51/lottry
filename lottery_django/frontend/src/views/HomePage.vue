<template>
  <div class="home-page">
    <div class="hero-section">
      <div class="logo">
        <el-icon size="64" color="#667eea"><Trophy /></el-icon>
        <h1>彩票投注系统</h1>
        <p class="subtitle">安全、便捷、专业的彩票投注平台</p>
      </div>
    </div>

    <div class="access-options">
      <div class="option-card" @click="goToMobile">
        <div class="card-icon">
          <el-icon size="48" color="#667eea"><Phone /></el-icon>
        </div>
        <h3>手机App</h3>
        <p>用户端应用，提供完整的彩票投注功能</p>
        <div class="features">
          <span class="feature-tag">彩票投注</span>
          <span class="feature-tag">实时开奖</span>
          <span class="feature-tag">聊天交流</span>
        </div>
        <el-button type="primary" size="large" class="access-btn">
          进入手机App
        </el-button>
      </div>

      <div class="option-card" @click="goToAdmin">
        <div class="card-icon">
          <el-icon size="48" color="#764ba2"><Setting /></el-icon>
        </div>
        <h3>管理后台</h3>
        <p>管理员专用，系统管理和数据监控</p>
        <div class="features">
          <span class="feature-tag">用户管理</span>
          <span class="feature-tag">数据统计</span>
          <span class="feature-tag">系统配置</span>
        </div>
        <el-button type="primary" size="large" class="access-btn">
          进入管理后台
        </el-button>
      </div>

      <div class="option-card" @click="goToChat">
        <div class="card-icon">
          <el-icon size="48" color="#2ed573"><ChatDotRound /></el-icon>
        </div>
        <h3>聊天室</h3>
        <p>用户交流平台，讨论彩票心得</p>
        <div class="features">
          <span class="feature-tag">实时聊天</span>
          <span class="feature-tag">群组讨论</span>
          <span class="feature-tag">经验分享</span>
        </div>
        <el-button type="primary" size="large" class="access-btn">
          进入聊天室
        </el-button>
      </div>
    </div>

    <div class="footer-info">
      <p>选择您要访问的功能模块</p>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { Trophy, Phone, Setting, ChatDotRound } from '@element-plus/icons-vue'

const router = useRouter()

const goToMobile = () => {
  router.push('/mobile')
}

const goToAdmin = () => {
  router.push('/admin/dashboard')
}

const goToChat = () => {
  router.push('/chat')
}
</script>

<style scoped>
.home-page {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 40px 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.hero-section {
  text-align: center;
  margin-bottom: 60px;
  color: white;
}

.logo h1 {
  margin: 20px 0 10px 0;
  font-size: 36px;
  font-weight: 700;
}

.subtitle {
  margin: 0;
  font-size: 16px;
  opacity: 0.9;
}

.access-options {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 30px;
  max-width: 1200px;
  width: 100%;
}

.option-card {
  background: white;
  border-radius: 16px;
  padding: 30px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
}

.option-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 16px 48px rgba(0, 0, 0, 0.15);
}

.card-icon {
  margin-bottom: 20px;
}

.option-card h3 {
  margin: 0 0 12px 0;
  font-size: 24px;
  color: #333;
}

.option-card p {
  margin: 0 0 20px 0;
  color: #666;
  line-height: 1.5;
}

.features {
  display: flex;
  justify-content: center;
  gap: 8px;
  margin-bottom: 24px;
  flex-wrap: wrap;
}

.feature-tag {
  background: #f0f4ff;
  color: #667eea;
  padding: 4px 12px;
  border-radius: 16px;
  font-size: 12px;
  font-weight: 500;
}

.access-btn {
  width: 100%;
  height: 48px;
  font-size: 16px;
  font-weight: 600;
}

.footer-info {
  margin-top: 40px;
  text-align: center;
  color: white;
  opacity: 0.8;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .home-page {
    padding: 20px 16px;
  }
  
  .logo h1 {
    font-size: 28px;
  }
  
  .access-options {
    grid-template-columns: 1fr;
    gap: 20px;
  }
  
  .option-card {
    padding: 24px;
  }
  
  .option-card h3 {
    font-size: 20px;
  }
}
</style>
