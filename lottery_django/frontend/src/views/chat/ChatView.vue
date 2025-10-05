<template>
  <div class="chat-view">
    <div class="chat-container">
      <!-- 聊天室列表 -->
      <div class="chat-sidebar">
        <ChatRoomList 
          :current-room-id="selectedRoomId"
          @room-selected="handleRoomSelected"
        />
      </div>
      
      <!-- 聊天室内容 -->
      <div class="chat-main">
        <div v-if="selectedRoomId" class="chat-room-container">
          <ChatRoom :room-id="selectedRoomId" />
        </div>
        <div v-else class="chat-welcome">
          <div class="welcome-content">
            <el-icon size="64" color="#409eff">
              <ChatRound />
            </el-icon>
            <h2>欢迎使用聊天室</h2>
            <p>请从左侧选择一个聊天室开始聊天</p>
            <div class="welcome-features">
              <div class="feature-item">
                <el-icon><Message /></el-icon>
                <span>实时消息</span>
              </div>
              <div class="feature-item">
                <el-icon><User /></el-icon>
                <span>成员管理</span>
              </div>
              <div class="feature-item">
                <el-icon><Lock /></el-icon>
                <span>权限控制</span>
              </div>
              <div class="feature-item">
                <el-icon><Bell /></el-icon>
                <span>消息通知</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { ChatRound, Message, User, Lock, Bell } from '@element-plus/icons-vue'
import ChatRoomList from '@/components/chat/ChatRoomList.vue'
import ChatRoom from '@/components/chat/ChatRoom.vue'
import { useChatStore } from '@/stores/chat'
import { useUserStore } from '@/stores/user'

// Stores
const chatStore = useChatStore()
const userStore = useUserStore()

// Reactive data
const selectedRoomId = ref(null)

// Methods
const handleRoomSelected = (room) => {
  selectedRoomId.value = room.id
}

// Lifecycle
onMounted(async () => {
  try {
    // 初始化用户信息
    userStore.init()
    
    // 检查用户是否已登录
    if (!userStore.isLoggedIn) {
      ElMessage.warning('请先登录')
      // 这里可以跳转到登录页
      return
    }
    
    // 加载聊天室列表
    await chatStore.loadChatRooms()
    
    // 如果有聊天室，默认选择第一个
    if (chatStore.chatRooms.length > 0) {
      selectedRoomId.value = chatStore.chatRooms[0].id
    }
  } catch (error) {
    ElMessage.error('初始化聊天室失败: ' + error.message)
  }
})
</script>

<style scoped>
.chat-view {
  height: 100vh;
  background: #f5f7fa;
}

.chat-container {
  display: flex;
  height: 100%;
  max-width: 1400px;
  margin: 0 auto;
  background: #fff;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.chat-sidebar {
  width: 320px;
  border-right: 1px solid #e4e7ed;
  background: #fff;
}

.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.chat-room-container {
  height: 100%;
}

.chat-welcome {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.welcome-content {
  text-align: center;
  padding: 40px;
}

.welcome-content h2 {
  margin: 20px 0 10px;
  font-size: 28px;
  font-weight: 600;
}

.welcome-content p {
  margin: 0 0 40px;
  font-size: 16px;
  opacity: 0.9;
}

.welcome-features {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  max-width: 400px;
  margin: 0 auto;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  backdrop-filter: blur(10px);
}

.feature-item .el-icon {
  font-size: 20px;
}

.feature-item span {
  font-size: 14px;
  font-weight: 500;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .chat-container {
    flex-direction: column;
  }
  
  .chat-sidebar {
    width: 100%;
    height: 200px;
    border-right: none;
    border-bottom: 1px solid #e4e7ed;
  }
  
  .chat-main {
    height: calc(100vh - 200px);
  }
  
  .welcome-features {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 480px) {
  .welcome-content {
    padding: 20px;
  }
  
  .welcome-content h2 {
    font-size: 24px;
  }
  
  .welcome-content p {
    font-size: 14px;
  }
}
</style>
