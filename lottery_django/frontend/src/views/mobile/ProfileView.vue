<template>
  <div class="mobile-profile">
    <!-- 用户信息卡片 -->
    <div class="user-card">
      <div class="user-avatar">
        <el-avatar :size="80" :src="userStore.user?.avatar">
          {{ userStore.user?.username?.charAt(0) }}
        </el-avatar>
        <el-button type="text" @click="editProfile" class="edit-btn">
          <el-icon><Edit /></el-icon>
        </el-button>
      </div>
      <div class="user-info">
        <h2>{{ userStore.user?.username || '用户' }}</h2>
        <p class="user-level">{{ userStore.user?.level || 'VIP会员' }}</p>
        <div class="user-stats">
          <div class="stat-item">
            <span class="stat-value">¥{{ userStore.user?.balance || '0.00' }}</span>
            <span class="stat-label">账户余额</span>
          </div>
          <div class="stat-item">
            <span class="stat-value">{{ userStore.user?.points || '0' }}</span>
            <span class="stat-label">积分</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 功能菜单 -->
    <div class="menu-sections">
      <!-- 账户管理 -->
      <div class="menu-section">
        <h3>账户管理</h3>
        <div class="menu-list">
          <div class="menu-item" @click="navigateTo('/mobile/recharge')">
            <el-icon><Wallet /></el-icon>
            <span>账户充值</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
          <div class="menu-item" @click="navigateTo('/mobile/withdraw')">
            <el-icon><Money /></el-icon>
            <span>提现申请</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
          <div class="menu-item" @click="navigateTo('/mobile/transactions')">
            <el-icon><Document /></el-icon>
            <span>交易记录</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
        </div>
      </div>

      <!-- 投注管理 -->
      <div class="menu-section">
        <h3>投注管理</h3>
        <div class="menu-list">
          <div class="menu-item" @click="navigateTo('/mobile/bets')">
            <el-icon><Trophy /></el-icon>
            <span>我的投注</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
          <div class="menu-item" @click="navigateTo('/mobile/results')">
            <el-icon><Medal /></el-icon>
            <span>开奖结果</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
          <div class="menu-item" @click="navigateTo('/mobile/favorites')">
            <el-icon><Star /></el-icon>
            <span>收藏夹</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
        </div>
      </div>

      <!-- 系统设置 -->
      <div class="menu-section">
        <h3>系统设置</h3>
        <div class="menu-list">
          <div class="menu-item" @click="navigateTo('/mobile/settings')">
            <el-icon><Setting /></el-icon>
            <span>系统设置</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
          <div class="menu-item" @click="navigateTo('/mobile/notifications')">
            <el-icon><Bell /></el-icon>
            <span>消息通知</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
          <div class="menu-item" @click="navigateTo('/mobile/help')">
            <el-icon><QuestionFilled /></el-icon>
            <span>帮助中心</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
        </div>
      </div>

      <!-- 关于我们 -->
      <div class="menu-section">
        <h3>关于我们</h3>
        <div class="menu-list">
          <div class="menu-item" @click="navigateTo('/mobile/about')">
            <el-icon><InfoFilled /></el-icon>
            <span>关于我们</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
          <div class="menu-item" @click="navigateTo('/mobile/contact')">
            <el-icon><Phone /></el-icon>
            <span>联系我们</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
          <div class="menu-item" @click="navigateTo('/mobile/feedback')">
            <el-icon><ChatDotRound /></el-icon>
            <span>意见反馈</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
        </div>
      </div>
    </div>

    <!-- 退出登录 -->
    <div class="logout-section">
      <el-button type="danger" @click="logout" class="logout-btn">
        退出登录
      </el-button>
    </div>

    <!-- 编辑资料弹窗 -->
    <el-dialog
      v-model="showEditProfile"
      title="编辑资料"
      width="90%"
      class="mobile-dialog">
      <div class="edit-profile-content">
        <div class="form-item">
          <label>用户名</label>
          <el-input v-model="editForm.username" placeholder="请输入用户名" />
        </div>
        <div class="form-item">
          <label>手机号</label>
          <el-input v-model="editForm.phone" placeholder="请输入手机号" />
        </div>
        <div class="form-item">
          <label>邮箱</label>
          <el-input v-model="editForm.email" placeholder="请输入邮箱" />
        </div>
        <div class="form-item">
          <label>个人简介</label>
          <el-input
            v-model="editForm.bio"
            type="textarea"
            placeholder="请输入个人简介"
            :rows="3" />
        </div>
      </div>
      <template #footer>
        <el-button @click="showEditProfile = false">取消</el-button>
        <el-button type="primary" @click="saveProfile">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { 
  Edit, Wallet, Money, Document, Trophy, Medal, Star, 
  Setting, Bell, QuestionFilled, InfoFilled, Phone, 
  ChatDotRound, ArrowRight 
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const userStore = useUserStore()

// 响应式数据
const showEditProfile = ref(false)
const editForm = ref({
  username: '',
  phone: '',
  email: '',
  bio: ''
})

// 方法
const navigateTo = (path) => {
  router.push(path)
}

const editProfile = () => {
  // 填充当前用户信息
  editForm.value = {
    username: userStore.user?.username || '',
    phone: userStore.user?.phone || '',
    email: userStore.user?.email || '',
    bio: userStore.user?.bio || ''
  }
  showEditProfile.value = true
}

const saveProfile = () => {
  // 这里应该调用API保存用户信息
  ElMessage.success('资料保存成功')
  showEditProfile.value = false
  
  // 更新用户信息
  if (userStore.user) {
    userStore.user.username = editForm.value.username
    userStore.user.phone = editForm.value.phone
    userStore.user.email = editForm.value.email
    userStore.user.bio = editForm.value.bio
  }
}

const logout = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要退出登录吗？',
      '退出确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    // 清除用户信息
    userStore.logout()
    
    // 跳转到登录页
    router.push('/mobile/login')
    
    ElMessage.success('已退出登录')
  } catch (error) {
    // 用户取消退出
  }
}

// 生命周期
onMounted(() => {
  // 初始化用户信息
  userStore.init()
})
</script>

<style scoped>
.mobile-profile {
  padding: 16px;
  background-color: #f5f5f5;
  min-height: 100vh;
}

.user-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 24px;
  color: white;
  position: relative;
}

.user-avatar {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}

.user-avatar .edit-btn {
  color: white;
  padding: 4px;
  border-radius: 4px;
  transition: background-color 0.3s;
}

.user-avatar .edit-btn:hover {
  background-color: rgba(255, 255, 255, 0.1);
}

.user-info h2 {
  margin: 0 0 4px 0;
  font-size: 24px;
  font-weight: 700;
}

.user-level {
  margin: 0 0 16px 0;
  font-size: 14px;
  opacity: 0.9;
}

.user-stats {
  display: flex;
  gap: 24px;
}

.stat-item {
  text-align: center;
}

.stat-value {
  display: block;
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  opacity: 0.8;
}

.menu-sections {
  margin-bottom: 24px;
}

.menu-section {
  background: white;
  border-radius: 12px;
  margin-bottom: 16px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.menu-section h3 {
  margin: 0;
  padding: 16px 20px 12px;
  font-size: 16px;
  color: #333;
  background: #f8f9fa;
  border-bottom: 1px solid #e0e0e0;
}

.menu-list {
  padding: 0;
}

.menu-item {
  display: flex;
  align-items: center;
  padding: 16px 20px;
  cursor: pointer;
  transition: background-color 0.3s;
  border-bottom: 1px solid #f0f0f0;
}

.menu-item:last-child {
  border-bottom: none;
}

.menu-item:hover {
  background-color: #f8f9fa;
}

.menu-item .el-icon:first-child {
  font-size: 20px;
  color: #667eea;
  margin-right: 12px;
  width: 20px;
}

.menu-item span {
  flex: 1;
  font-size: 16px;
  color: #333;
}

.menu-item .el-icon:last-child {
  font-size: 16px;
  color: #999;
}

.logout-section {
  padding: 20px 0;
}

.logout-btn {
  width: 100%;
  height: 48px;
  font-size: 16px;
  font-weight: 600;
}

/* 编辑资料弹窗样式 */
.edit-profile-content {
  padding: 16px 0;
}

.form-item {
  margin-bottom: 20px;
}

.form-item:last-child {
  margin-bottom: 0;
}

.form-item label {
  display: block;
  margin-bottom: 8px;
  font-weight: 500;
  color: #333;
}

.form-item .el-input,
.form-item .el-textarea {
  width: 100%;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .mobile-profile {
    padding: 12px;
  }
  
  .user-card {
    padding: 16px;
  }
  
  .user-info h2 {
    font-size: 20px;
  }
  
  .user-stats {
    gap: 16px;
  }
  
  .stat-value {
    font-size: 18px;
  }
  
  .menu-item {
    padding: 14px 16px;
  }
  
  .menu-item span {
    font-size: 15px;
  }
}
</style>
