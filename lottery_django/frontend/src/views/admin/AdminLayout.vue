<template>
  <div class="admin-layout">
    <!-- 侧边栏 -->
    <el-aside :width="sidebarWidth" class="admin-sidebar">
      <div class="sidebar-header">
        <h2 class="logo">
          <el-icon><Setting /></el-icon>
          后台管理
        </h2>
        <el-button 
          type="text" 
          @click="toggleSidebar"
          class="collapse-btn"
        >
          <el-icon>
            <component :is="isCollapsed ? 'Expand' : 'Fold'" />
          </el-icon>
        </el-button>
      </div>
      
      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapsed"
        :unique-opened="true"
        router
        class="sidebar-menu"
      >
        <el-menu-item index="/admin/dashboard">
          <el-icon><DataBoard /></el-icon>
          <span>仪表板</span>
        </el-menu-item>
        
        <el-sub-menu index="user-management">
          <template #title>
            <el-icon><User /></el-icon>
            <span>用户管理</span>
          </template>
          <el-menu-item index="/admin/users">用户列表</el-menu-item>
          <el-menu-item index="/admin/admin-users">管理员</el-menu-item>
        </el-sub-menu>
        
        <el-sub-menu index="business-management">
          <template #title>
            <el-icon><Coin /></el-icon>
            <span>业务管理</span>
          </template>
          <el-menu-item index="/admin/bets">投注管理</el-menu-item>
          <el-menu-item index="/admin/payments">支付管理</el-menu-item>
        </el-sub-menu>
        
        <el-sub-menu index="group-buying">
          <template #title>
            <el-icon><ShoppingCart /></el-icon>
            <span>合买管理</span>
          </template>
          <el-menu-item index="/admin/group-buying">合买列表</el-menu-item>
          <el-menu-item index="/admin/group-buying-stats">合买统计</el-menu-item>
        </el-sub-menu>
        
        <el-sub-menu index="store-management">
          <template #title>
            <el-icon><Shop /></el-icon>
            <span>店铺管理</span>
          </template>
          <el-menu-item index="/admin/stores">店铺列表</el-menu-item>
          <el-menu-item index="/admin/store-staff">员工管理</el-menu-item>
        </el-sub-menu>
        
        <el-sub-menu index="user-management">
          <template #title>
            <el-icon><User /></el-icon>
            <span>用户管理</span>
          </template>
          <el-menu-item index="/admin/users">用户管理</el-menu-item>
          <el-menu-item index="/admin/user-groups">用户分组管理</el-menu-item>
          <el-menu-item index="/admin/user-balances">用户余额管理</el-menu-item>
          <el-menu-item index="/admin/user-points">用户积分管理</el-menu-item>
          <el-menu-item index="/admin/user-details">用户详情管理</el-menu-item>
          <el-menu-item index="/admin/user-logs">用户日志管理</el-menu-item>
          <el-menu-item index="/admin/user-withdraws">用户提现管理</el-menu-item>
        </el-sub-menu>
        
        <el-sub-menu index="system">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>系统管理</span>
          </template>
          <el-menu-item index="/admin/system-config">系统配置</el-menu-item>
          <el-menu-item index="/admin/logs">操作日志</el-menu-item>
          <el-menu-item index="/admin/permissions">权限管理</el-menu-item>
          <el-menu-item index="/admin/system-management">系统管理</el-menu-item>
          <el-menu-item index="/admin/sms-management">短信管理</el-menu-item>
        </el-sub-menu>
        
        <el-menu-item index="/admin/notifications">
          <el-icon><Bell /></el-icon>
          <span>通知管理</span>
          <el-badge 
            v-if="unreadCount > 0" 
            :value="unreadCount" 
            class="notification-badge"
          />
        </el-menu-item>
      </el-menu>
    </el-aside>
    
    <!-- 主内容区 -->
    <el-container class="admin-main">
      <!-- 顶部导航 -->
      <el-header class="admin-header">
        <div class="header-left">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item 
              v-for="item in breadcrumbs" 
              :key="item.path"
              :to="item.path"
            >
              {{ item.name }}
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        
        <div class="header-right">
          <!-- 搜索框 -->
          <el-input
            v-model="searchKeyword"
            placeholder="搜索..."
            class="search-input"
            @keyup.enter="handleSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          
          <!-- 通知 -->
          <el-dropdown @command="handleNotificationCommand">
            <el-button type="text" class="notification-btn">
              <el-icon><Bell /></el-icon>
              <el-badge 
                v-if="unreadCount > 0" 
                :value="unreadCount" 
                class="notification-badge"
              />
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item 
                  v-for="notification in recentNotifications" 
                  :key="notification.id"
                  :command="notification"
                >
                  <div class="notification-item">
                    <div class="notification-title">{{ notification.title }}</div>
                    <div class="notification-time">{{ formatTime(notification.created_at) }}</div>
                  </div>
                </el-dropdown-item>
                <el-dropdown-item divided command="view-all">
                  <el-icon><View /></el-icon>
                  查看所有通知
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
          
          <!-- 用户菜单 -->
          <el-dropdown @command="handleUserCommand">
            <div class="user-info">
              <el-avatar :src="userInfo.avatar" :size="32">
                {{ userInfo.nickname?.charAt(0) || userInfo.username?.charAt(0) }}
              </el-avatar>
              <span class="username">{{ userInfo.nickname || userInfo.username }}</span>
              <el-icon><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <el-icon><User /></el-icon>
                  个人资料
                </el-dropdown-item>
                <el-dropdown-item command="settings">
                  <el-icon><Setting /></el-icon>
                  系统设置
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon>
                  退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      
      <!-- 页面内容 -->
      <el-main class="admin-content">
        <router-view />
      </el-main>
    </el-container>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Setting, DataBoard, User, ShoppingCart, Bell, Search,
  ArrowDown, SwitchButton, View, Expand, Fold
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { useAdminStore } from '@/stores/admin'
import { formatTime } from '@/utils/date'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const adminStore = useAdminStore()

// 响应式数据
const isCollapsed = ref(false)
const searchKeyword = ref('')
const unreadCount = ref(0)
const recentNotifications = ref([])

// 计算属性
const sidebarWidth = computed(() => isCollapsed.value ? '64px' : '200px')
const activeMenu = computed(() => route.path)
const userInfo = computed(() => userStore.userInfo)

const breadcrumbs = computed(() => {
  const pathArray = route.path.split('/').filter(Boolean)
  const breadcrumbItems = []
  
  let currentPath = ''
  pathArray.forEach((segment, index) => {
    currentPath += `/${segment}`
    const name = getBreadcrumbName(segment, index)
    if (name) {
      breadcrumbItems.push({
        path: currentPath,
        name: name
      })
    }
  })
  
  return breadcrumbItems
})

// 方法
const toggleSidebar = () => {
  isCollapsed.value = !isCollapsed.value
}

const getBreadcrumbName = (segment: string, index: number) => {
  const nameMap: Record<string, string> = {
    'admin': '后台管理',
    'dashboard': '仪表板',
    'users': '用户管理',
    'admin-users': '管理员',
    'group-buying': '合买管理',
    'group-buying-stats': '合买统计',
    'stores': '店铺管理',
    'store-staff': '员工管理',
    'user-groups': '用户分组管理',
    'user-balances': '用户余额管理',
    'user-points': '用户积分管理',
    'user-details': '用户详情管理',
    'user-logs': '用户日志管理',
    'user-withdraws': '用户提现管理',
    'system-config': '系统配置',
    'logs': '操作日志',
    'permissions': '权限管理',
    'notifications': '通知管理'
  }
  
  return nameMap[segment] || segment
}

const handleSearch = () => {
  if (searchKeyword.value.trim()) {
    // 实现搜索功能
    ElMessage.info(`搜索: ${searchKeyword.value}`)
  }
}

const handleNotificationCommand = (command: any) => {
  if (command === 'view-all') {
    router.push('/admin/notifications')
  } else if (command && command.id) {
    // 标记通知为已读
    markNotificationRead(command.id)
  }
}

const handleUserCommand = (command: string) => {
  switch (command) {
    case 'profile':
      ElMessage.info('个人资料功能开发中')
      break
    case 'settings':
      ElMessage.info('系统设置功能开发中')
      break
    case 'logout':
      handleLogout()
      break
  }
}

const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await userStore.logout()
    router.push('/login')
    ElMessage.success('退出登录成功')
  } catch (error) {
    // 用户取消
  }
}

const markNotificationRead = async (notificationId: number) => {
  try {
    await adminStore.markNotificationRead(notificationId)
    await loadNotifications()
    ElMessage.success('通知已标记为已读')
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const loadNotifications = async () => {
  try {
    const response = await adminStore.getNotifications()
    recentNotifications.value = response.data.notifications.slice(0, 5)
    unreadCount.value = response.data.unread_count
  } catch (error) {
    console.error('加载通知失败:', error)
  }
}

// 生命周期
onMounted(() => {
  loadNotifications()
})

// 监听路由变化
watch(() => route.path, () => {
  // 路由变化时可以执行一些操作
})
</script>

<style scoped>
.admin-layout {
  height: 100vh;
  display: flex;
}

.admin-sidebar {
  background: #001529;
  color: white;
  transition: width 0.3s;
}

.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  border-bottom: 1px solid #002140;
}

.logo {
  margin: 0;
  font-size: 18px;
  font-weight: bold;
  display: flex;
  align-items: center;
  gap: 8px;
}

.collapse-btn {
  color: white;
  font-size: 16px;
}

.sidebar-menu {
  border: none;
  background: #001529;
}

.sidebar-menu .el-menu-item,
.sidebar-menu .el-sub-menu__title {
  color: rgba(255, 255, 255, 0.65);
}

.sidebar-menu .el-menu-item:hover,
.sidebar-menu .el-sub-menu__title:hover {
  background: #1890ff;
  color: white;
}

.sidebar-menu .el-menu-item.is-active {
  background: #1890ff;
  color: white;
}

.notification-badge {
  margin-left: 8px;
}

.admin-main {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.admin-header {
  background: white;
  border-bottom: 1px solid #e8e8e8;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}

.header-left {
  flex: 1;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.search-input {
  width: 200px;
}

.notification-btn {
  position: relative;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 8px 12px;
  border-radius: 4px;
  transition: background-color 0.3s;
}

.user-info:hover {
  background: #f5f5f5;
}

.username {
  font-size: 14px;
  color: #333;
}

.admin-content {
  background: #f0f2f5;
  padding: 24px;
  overflow-y: auto;
}

.notification-item {
  padding: 8px 0;
}

.notification-title {
  font-size: 14px;
  color: #333;
  margin-bottom: 4px;
}

.notification-time {
  font-size: 12px;
  color: #999;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .admin-layout {
    flex-direction: column;
  }
  
  .admin-sidebar {
    width: 100% !important;
    height: auto;
  }
  
  .admin-main {
    height: calc(100vh - 60px);
  }
  
  .header-right {
    gap: 8px;
  }
  
  .search-input {
    width: 120px;
  }
  
  .username {
    display: none;
  }
}
</style>
