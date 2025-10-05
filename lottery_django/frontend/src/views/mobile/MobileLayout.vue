<template>
  <div class="mobile-layout">
    <!-- 顶部导航栏 -->
    <div class="mobile-header">
      <div class="header-content">
        <div class="header-left">
          <el-icon v-if="showBack" @click="goBack" class="back-btn">
            <ArrowLeft />
          </el-icon>
          <h1 class="page-title">{{ currentPageTitle }}</h1>
        </div>
        <div class="header-right">
          <el-icon @click="showNotifications = true" class="notification-btn">
            <Bell />
          </el-icon>
        </div>
      </div>
    </div>

    <!-- 主要内容区域 -->
    <div class="mobile-content">
      <router-view />
    </div>

    <!-- 底部导航栏 -->
    <div class="mobile-footer">
      <div class="nav-item" 
           v-for="item in navItems" 
           :key="item.name"
           :class="{ active: $route.name === item.name }"
           @click="navigateTo(item.name)">
        <el-icon>
          <component :is="item.icon" />
        </el-icon>
        <span>{{ item.title }}</span>
      </div>
    </div>

    <!-- 通知弹窗 -->
    <el-dialog
      v-model="showNotifications"
      title="通知"
      width="90%"
      :show-close="true"
      class="mobile-dialog">
      <div class="notifications">
        <div v-for="notification in notifications" :key="notification.id" class="notification-item">
          <div class="notification-content">
            <h4>{{ notification.title }}</h4>
            <p>{{ notification.content }}</p>
            <span class="notification-time">{{ formatTime(notification.created_at) }}</span>
          </div>
        </div>
        <div v-if="notifications.length === 0" class="no-notifications">
          暂无通知
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Bell, HomeFilled, Trophy, Money, ChatDotRound, User } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

// 响应式数据
const showNotifications = ref(false)
const notifications = ref([])

// 导航项配置
const navItems = [
  { name: 'MobileHome', title: '首页', icon: 'HomeFilled' },
  { name: 'MobileLottery', title: '彩票', icon: 'Trophy' },
  { name: 'MobileBetting', title: '投注', icon: 'Money' },
  { name: 'MobileChat', title: '聊天', icon: 'ChatDotRound' },
  { name: 'MobileProfile', title: '我的', icon: 'User' }
]

// 计算属性
const currentPageTitle = computed(() => {
  return route.meta.title || '彩票投注系统'
})

const showBack = computed(() => {
  return route.path !== '/mobile/home'
})

// 方法
const navigateTo = (routeName) => {
  router.push({ name: routeName })
}

const goBack = () => {
  router.go(-1)
}

const formatTime = (time) => {
  const date = new Date(time)
  const now = new Date()
  const diff = now - date
  
  if (diff < 60000) { // 1分钟内
    return '刚刚'
  } else if (diff < 3600000) { // 1小时内
    return `${Math.floor(diff / 60000)}分钟前`
  } else if (diff < 86400000) { // 24小时内
    return `${Math.floor(diff / 3600000)}小时前`
  } else {
    return date.toLocaleDateString()
  }
}

// 生命周期
onMounted(() => {
  // 加载通知数据
  loadNotifications()
})

const loadNotifications = async () => {
  try {
    // 这里应该调用API获取通知数据
    // 暂时使用模拟数据
    notifications.value = [
      {
        id: 1,
        title: '系统通知',
        content: '欢迎使用彩票投注系统！',
        created_at: new Date().toISOString()
      }
    ]
  } catch (error) {
    console.error('加载通知失败:', error)
  }
}
</script>

<style scoped>
.mobile-layout {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: #f5f5f5;
}

.mobile-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  position: relative;
  z-index: 100;
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  min-height: 44px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.back-btn {
  font-size: 20px;
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
  transition: background-color 0.3s;
}

.back-btn:hover {
  background-color: rgba(255, 255, 255, 0.1);
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  margin: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.notification-btn {
  font-size: 20px;
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
  transition: background-color 0.3s;
}

.notification-btn:hover {
  background-color: rgba(255, 255, 255, 0.1);
}

.mobile-content {
  flex: 1;
  overflow-y: auto;
  padding-bottom: 60px; /* 为底部导航栏留出空间 */
}

.mobile-footer {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  background: white;
  border-top: 1px solid #e0e0e0;
  display: flex;
  z-index: 100;
  box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.1);
}

.nav-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 8px 4px;
  cursor: pointer;
  transition: all 0.3s;
  color: #666;
}

.nav-item.active {
  color: #667eea;
}

.nav-item .el-icon {
  font-size: 20px;
  margin-bottom: 2px;
}

.nav-item span {
  font-size: 12px;
  font-weight: 500;
}

.nav-item:hover {
  background-color: #f5f5f5;
}

/* 通知弹窗样式 */
.mobile-dialog {
  margin: 0;
}

.mobile-dialog :deep(.el-dialog) {
  margin: 0;
  border-radius: 12px 12px 0 0;
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  max-height: 70vh;
}

.mobile-dialog :deep(.el-dialog__header) {
  padding: 16px 20px 12px;
  border-bottom: 1px solid #e0e0e0;
}

.mobile-dialog :deep(.el-dialog__body) {
  padding: 0;
  max-height: 50vh;
  overflow-y: auto;
}

.notifications {
  padding: 16px;
}

.notification-item {
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.notification-item:last-child {
  border-bottom: none;
}

.notification-content h4 {
  margin: 0 0 8px 0;
  font-size: 16px;
  font-weight: 600;
  color: #333;
}

.notification-content p {
  margin: 0 0 8px 0;
  font-size: 14px;
  color: #666;
  line-height: 1.4;
}

.notification-time {
  font-size: 12px;
  color: #999;
}

.no-notifications {
  text-align: center;
  color: #999;
  padding: 40px 0;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .header-content {
    padding: 10px 12px;
  }
  
  .page-title {
    font-size: 16px;
  }
  
  .nav-item span {
    font-size: 11px;
  }
}

/* 安全区域适配 */
@supports (padding: max(0px)) {
  .mobile-footer {
    padding-bottom: max(8px, env(safe-area-inset-bottom));
  }
}
</style>
